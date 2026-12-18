"""Tests: the code must reproduce the hand-solved Cefixime problem."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import ahp as A, data as D, evaluation as E, inventory as I, offers as O, simulation as S
from core.topsis import topsis

JUDG = [0.5, 2, 2, 4, 4, 3, 7, 1, 2, 2]  # Cost,Lead,Credit,Shelf,MOQ (10 pairs)


def matrix():
    return A.build_matrix(5, dict(zip(A.pair_indices(5), JUDG)))


def test_ahp_weights_and_cr():
    r = A.ahp(matrix())
    assert np.allclose(r["weights"], [0.242, 0.446, 0.121, 0.129, 0.062], atol=0.001)
    assert abs(r["weights"].sum() - 1) < 1e-9
    assert r["CR"] < 0.01 and r["consistent"]
    assert abs(r["lambda_max"] - 5.009) < 0.002


def test_ahp_rejects_inconsistent():
    s = dict(zip(A.pair_indices(5), [1] * 10))
    s[(0, 1)], s[(1, 2)], s[(0, 2)] = 5, 5, 1 / 5   # Cost>Lead>Credit>Cost  (circular)
    assert not A.ahp(A.build_matrix(5, s))["consistent"]


def test_slider_conversion():
    assert A.slider_to_ratio(0) == 1 and A.slider_to_ratio(1) == 2
    assert abs(A.slider_to_ratio(-1) - 0.5) < 1e-12 and A.slider_to_ratio(6) == 7


M = np.array([[87.00, 2, 15, 12, 20], [84.00, 5, 45, 18, 10],
              [87.40, 4, 30, 15, 20], [72.54, 7, 60, 24, 20]])
W = np.array([0.242, 0.446, 0.121, 0.129, 0.062])


def test_topsis_cefixime():
    t = topsis(M, W, E.IS_BENEFIT)
    assert t["rank"].tolist() == [1, 3, 2, 4]          # SUP001 > SUP003 > SUP002 > SUP004
    assert np.allclose(t["closeness"], [0.733, 0.426, 0.559, 0.263], atol=0.002), t["closeness"]


def test_equal_weights_change_ranking():
    t = topsis(M, np.ones(5) / 5, E.IS_BENEFIT)
    assert t["rank"].argmin() != 0                     # SUP001 no longer first


def test_demand_table_and_manual_run():
    freq = [1] * 2 + [2] * 11 + [3] * 27 + [4] * 24 + [5] * 14 + [6] * 8 + [7] * 3 + [9] * 1
    t = S.demand_table(freq)
    assert t["Upper"].tolist() == [2, 14, 44, 71, 87, 96, 99, 100]
    days, res = S.manual_run(t, [52, 37, 82, 69, 98, 96, 33], {"SUP001": 2, "SUP002": 5,
                             "SUP003": 4, "SUP004": 7}, stock=11, margin=14)
    assert days["Demand"].tolist() == [4, 3, 5, 4, 7, 6, 3]
    assert res["Shortage"].tolist() == [0, 12, 5, 21]


def test_monte_carlo_monotone_in_lead_time():
    freq = [1] * 2 + [2] * 11 + [3] * 27 + [4] * 24 + [5] * 14 + [6] * 8 + [7] * 3 + [9] * 1
    r = S.monte_carlo(freq, {"a": 2, "b": 5, "c": 7}, stock=11, n=20000, seed=1)
    assert r["Expected_Shortage"].is_monotonic_increasing and r["P_Stockout"].is_monotonic_increasing


def test_effective_cost_matches_dataset():
    d = D.load_workbook()
    sup = d["Suppliers"]
    for _, o in sup.iterrows():
        big = 10 ** 6
        c, _ = O.effective_unit_cost(o, big, pd.Timestamp("2026-12-10"))
        assert abs(c - o["Effective_Unit_Cost"]) < 1e-6


def test_cefixime_pipeline_from_data():
    d = D.load_workbook()
    st = I.medicine_status(d).set_index("Medicine_ID").loc["MED005"]
    assert st["Current_Stock"] == 11 and st["Status"] == "Critical"
    qty = I.suggested_order_qty(st["Avg_Daily_Demand"], st["Current_Stock"], st["Safety_Stock"], 30)
    assert qty == 116
    off = O.offers_table(d, "MED005", qty, D.DECISION_DATE)
    assert off["Effective_Cost"].round(2).tolist() == [87.0, 84.0, 87.4, 72.54]
    daily = d["Sales"].query("Medicine_ID == 'MED005'")["Quantity_Sold"].to_numpy()
    res = E.evaluate(off, W, qty, 11, daily, st["Unit_Margin"], n_sims=20000)
    assert res["topsis_winner"].startswith("SUP001")
    assert res["risk_winner"].startswith("SUP004")
    assert res["break_even_per_unit"] > st["Unit_Margin"]


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q"]))


def test_quick_matrix_is_perfectly_consistent():
    r = A.ahp(A.quick_matrix([3, 5, 2, 2, 1]))
    assert r["CR"] < 1e-9 and np.allclose(r["weights"], np.array([3, 5, 2, 2, 1]) / 13)


def test_weight_sweep_and_switch_points():
    from core import criteria as C
    crit = C.default_criteria()
    df = pd.DataFrame(M, columns=E.CRITERIA_COLS)
    df.insert(0, "Supplier", ["SUP001", "SUP002", "SUP003", "SUP004"])
    sw = E.weight_sweep(df, crit, W, 1)               # sweep the Lead Time weight
    assert E.switch_points(sw)                          # the winner changes somewhere between 0% and 100%
    at_own = sw[(sw["Weight"] - 0.45).abs() < 0.03]     # near the manager's 44.6%: SUP001 leads
    assert at_own.loc[at_own["Score"].idxmax(), "Supplier"] == "SUP001"


def test_performance_scores_respect_direction():
    from core import criteria as C
    df = pd.DataFrame(M, columns=E.CRITERIA_COLS)
    df.insert(0, "Supplier", ["SUP001", "SUP002", "SUP003", "SUP004"])
    p = E.performance_scores(df, C.default_criteria()).set_index("Supplier")
    assert p.loc["SUP004", "Price"] == 100 and p.loc["SUP004", "Delivery time"] == 0   # cheapest but slowest
    assert p.loc["SUP001", "Delivery time"] == 100 and p.loc["SUP004", "Shelf life"] == 100


def test_workbook_without_credit_and_shelf_columns_gets_defaults():
    import tempfile, io
    book = pd.ExcelFile(D.DATA_FILE)
    sheets = {n: book.parse(n) for n in D.REQUIRED}
    sheets["Suppliers"] = sheets["Suppliers"].drop(columns=["Credit_Days", "Shelf_Life_Months"])
    buf = io.BytesIO()
    with pd.ExcelWriter(buf) as w:
        for n, s in sheets.items():
            s.to_excel(w, sheet_name=n, index=False)
    d = D.load_workbook(io.BytesIO(buf.getvalue()))
    assert d["_filled_defaults"] == ["Credit_Days", "Shelf_Life_Months"]
