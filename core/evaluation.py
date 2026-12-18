"""Full supplier evaluation: TOPSIS ranking + Monte Carlo risk-adjusted cost + plain-language insights."""
import numpy as np
import pandas as pd

from . import criteria as C
from .topsis import topsis

# Defaults kept as constants (tests, simple callers)
CRITERIA = [c["name"] for c in C.DEFAULT_CRITERIA]
CRITERIA_COLS = [c["col"] for c in C.DEFAULT_CRITERIA]
IS_BENEFIT = [c["benefit"] for c in C.DEFAULT_CRITERIA]   # cost, cost, benefit, benefit, cost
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
