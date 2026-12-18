"""Full supplier evaluation: TOPSIS ranking + Monte Carlo risk-adjusted cost + plain-language insights."""
import numpy as np
import pandas as pd

from . import criteria as C
from .simulation import monte_carlo
from .topsis import topsis

# Defaults kept as constants (tests, simple callers)
CRITERIA = [c["name"] for c in C.DEFAULT_CRITERIA]
CRITERIA_COLS = [c["col"] for c in C.DEFAULT_CRITERIA]
IS_BENEFIT = [c["benefit"] for c in C.DEFAULT_CRITERIA]   # cost, cost, benefit, benefit, cost


def evaluate(offers: pd.DataFrame, weights, order_qty: int, stock: float, daily_demand,
             unit_margin: float, penalty_mult: float = 1.0, n_sims: int = 10000, seed: int = 42,
             demand_mult: float = 1.0, delay: dict = None, exclude: list = None,
             criteria: list = None) -> dict:
    """offers: Supplier + one column per active criterion. delay: {supplier: extra lead-time days}."""
    crit = C.active(criteria) if criteria else C.default_criteria()
    cols = [c["col"] for c in crit]
    benefit = [c["benefit"] for c in crit]
    df = offers.copy().reset_index(drop=True)
    if exclude:
        df = df[~df["Supplier"].isin(exclude)].reset_index(drop=True)
    if df.empty:
        raise ValueError("No supplier left to evaluate.")
    for s, d in (delay or {}).items():
        df.loc[df["Supplier"] == s, "Lead_Time"] += d

    # Each supplier's real order quantity respects its minimum order (if that criterion is used)
    if "MOQ" in df.columns:
        df["Order_Qty"] = np.maximum(int(order_qty), df["MOQ"].astype(int))
    else:
        df["Order_Qty"] = int(order_qty)

    t = topsis(df[cols].to_numpy(float), weights, benefit)
    df["TOPSIS_Score"] = t["closeness"]
    df["TOPSIS_Rank"] = t["rank"]

    sim = monte_carlo(daily_demand, dict(zip(df["Supplier"], df["Lead_Time"])), stock,
                      n=n_sims, seed=seed, demand_mult=demand_mult)
    df = df.merge(sim, on="Supplier")
    penalty_per_unit = unit_margin * penalty_mult
    df["Purchase_Cost"] = df["Effective_Cost"] * df["Order_Qty"]
    df["Expected_Loss"] = df["Expected_Shortage"] * penalty_per_unit
    df["Total_Risk_Cost"] = df["Purchase_Cost"] + df["Expected_Loss"]
    df["Risk_Rank"] = df["Total_Risk_Cost"].rank(method="min").astype(int)

    top = df.loc[df["TOPSIS_Rank"] == 1].iloc[0]
    safe = df.loc[df["Risk_Rank"] == 1].iloc[0]
    break_even = None
    if top["Supplier"] != safe["Supplier"]:
        dc = top["Purchase_Cost"] - safe["Purchase_Cost"]         # extra money TOPSIS winner costs
        ds = safe["Expected_Shortage"] - top["Expected_Shortage"]  # extra shortage of risk winner
        if ds > 0 and dc > 0:
            break_even = dc / ds                                   # EGP per lost unit
    return {"table": df, "topsis": t, "topsis_winner": top["Supplier"],
            "risk_winner": safe["Supplier"], "break_even_per_unit": break_even,
            "penalty_per_unit": penalty_per_unit, "criteria": crit}


# ---------------------------------------------------------------- insights for non-technical users
def performance_scores(df: pd.DataFrame, crit: list) -> pd.DataFrame:
    """0-100 per supplier and criterion: 100 = best offer on that criterion, 0 = worst."""
    out = pd.DataFrame({"Supplier": df["Supplier"]})
    for c in crit:
        v = df[c["col"]].astype(float)
        lo, hi = v.min(), v.max()
        if hi == lo:
            out[c["name"]] = 100.0
        else:
            out[c["name"]] = ((v - lo) / (hi - lo) * 100) if c["benefit"] else ((hi - v) / (hi - lo) * 100)
    return out


def weight_sweep(df: pd.DataFrame, crit: list, weights, k: int, steps: int = 21) -> pd.DataFrame:
    """Closeness of each supplier when criterion k's weight goes 0..100% (others keep their proportions)."""
    w = np.asarray(weights, float)
    w = w / w.sum()
    M = df[[c["col"] for c in crit]].to_numpy(float)
    ben = [c["benefit"] for c in crit]
    rows = []
    for x in np.linspace(0, 1, steps):
        rest = np.delete(w, k)
        rest = rest / rest.sum() * (1 - x) if rest.sum() > 0 else rest
        nw = np.insert(rest, k, x)
        cl = topsis(M, nw, ben)["closeness"]
        for s, v in zip(df["Supplier"], cl):
            rows.append({"Weight": x, "Supplier": s, "Score": v})
    return pd.DataFrame(rows)


def switch_points(sweep: pd.DataFrame) -> list:
    """Weights (0-1) at which the best supplier changes along a sweep."""
    pts, prev = [], None
    for x, g in sweep.groupby("Weight"):
        win = g.loc[g["Score"].idxmax(), "Supplier"]
        if prev is not None and win != prev[1]:
            pts.append((round((prev[0] + x) / 2, 2), prev[1], win))
        prev = (x, win)
    return pts


def explain(df: pd.DataFrame, crit: list, weights) -> dict:
    """Plain-language reasons for the TOPSIS winner."""
    w = np.asarray(weights, float) / np.sum(weights)
    perf = performance_scores(df, crit).set_index("Supplier")
    order = df.sort_values("TOPSIS_Rank")["Supplier"].tolist()
    win = order[0]
    names = [c["name"] for c in crit]
    imp = sorted(zip(names, w), key=lambda x: -x[1])
    leads = [n for n, _ in imp if perf.loc[win, n] >= 99.9]
    weak = [n for n, _ in imp if perf.loc[win, n] <= 0.1]
    out = {"winner": win, "leads": leads, "weak": weak, "top_criteria": imp[:2]}
    if len(order) > 1:
        run = order[1]
        gap = float(df.set_index("Supplier").loc[win, "TOPSIS_Score"] - df.set_index("Supplier").loc[run, "TOPSIS_Score"])
        out["runner_up"], out["gap"] = run, gap
        out["close_call"] = gap < 0.05
    return out
