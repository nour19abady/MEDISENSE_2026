"""Monte Carlo simulation of demand during each supplier's lead time.

Follows the five lecture steps:
 1. probability of each daily-demand value (from the sales history)
 2. cumulative probability (top to bottom)
 3. random-number intervals (1-100)
 4. draw random numbers -> daily demand
 5. simulate and compute the result (shortage during the lead time)
"""
import numpy as np
import pandas as pd


def demand_table(daily_demand) -> pd.DataFrame:
    """Frequency table with probabilities rounded to 2 decimals, as done by hand."""
    vc = pd.Series(np.asarray(daily_demand).astype(int)).value_counts().sort_index()
    t = pd.DataFrame({"Demand": vc.index.astype(int), "Days": vc.values})
    t["Probability"] = (t["Days"] / t["Days"].sum()).round(2)
    t["Cumulative"] = t["Probability"].cumsum().round(2)
    t.loc[t.index[-1], "Cumulative"] = 1.00
    upper = (t["Cumulative"] * 100).round().astype(int)
    lower = upper.shift(1, fill_value=0) + 1
    t["Lower"], t["Upper"] = lower, upper
    t["Interval"] = [f"{l}-{u}" if l < u else (str(u) if l == u else "-") for l, u in zip(lower, upper)]
    return t


def demand_from_random_number(table: pd.DataFrame, rn: int) -> int:
    row = table[(table["Lower"] <= rn) & (rn <= table["Upper"])]
    return int(row["Demand"].iloc[0])


def manual_run(table: pd.DataFrame, random_numbers, lead_times: dict, stock: float, margin: float):
    """One simulation run with given random numbers (exam style)."""
    days = pd.DataFrame({"Day": range(1, len(random_numbers) + 1), "Random_No": random_numbers})
    days["Demand"] = [demand_from_random_number(table, r) for r in random_numbers]
    days["Cumulative_Demand"] = days["Demand"].cumsum()
    rows = []
    for name, lead in lead_times.items():
        lead = int(lead)
        if lead > len(days):
            rows.append({"Supplier": name, "Lead_Time": lead, "Demand_in_LT": np.nan,
                         "Shortage": np.nan, "Lost_Margin": np.nan})
            continue
        d = int(days["Cumulative_Demand"].iloc[lead - 1])
        sh = max(0, d - stock)
        rows.append({"Supplier": name, "Lead_Time": lead, "Demand_in_LT": d,
                     "Shortage": sh, "Lost_Margin": sh * margin})
    return days, pd.DataFrame(rows)


def monte_carlo(daily_demand, lead_times: dict, stock: float, n: int = 10000,
                seed: int = 42, demand_mult: float = 1.0) -> pd.DataFrame:
    """Same random demand paths are reused for every supplier (fair comparison)."""
    values, counts = np.unique(np.asarray(daily_demand).astype(int), return_counts=True)
    probs = counts / counts.sum()
    rng = np.random.default_rng(seed)
    horizon = int(max(max(1, int(np.ceil(l))) for l in lead_times.values()))
    draws = rng.choice(values, size=(n, horizon), p=probs).astype(float)
    if demand_mult != 1.0:
        draws = np.rint(draws * demand_mult)
    cum = draws.cumsum(axis=1)
    rows = []
    for name, lead in lead_times.items():
        L = max(1, int(np.ceil(lead)))
        d = cum[:, L - 1]
        shortage = np.maximum(0.0, d - stock)
        rows.append({"Supplier": name, "Expected_Demand_in_LT": d.mean(),
                     "P_Stockout": float((d > stock).mean()),
                     "Expected_Shortage": float(shortage.mean())})
    return pd.DataFrame(rows)
