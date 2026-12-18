"""Demand, stock coverage, reorder point and expiry risk (transparent formulas)."""
import numpy as np
import pandas as pd

OVERSTOCK_DAYS = 90


def medicine_status(data: dict) -> pd.DataFrame:
    """One row per medicine with demand, coverage, reorder point and a status flag.

    Avg Daily Demand = total units sold / number of days in the history
    Coverage (days)  = current stock / avg daily demand
    Reorder Point    = avg daily demand x lead time + safety stock
    Status: Critical  if coverage < lead time (stock runs out before delivery)
            Reorder   if stock < reorder point
            Overstock if coverage > 90 days, else OK
    """
    sales, inv, med = data["Sales"], data["Inventory"], data["Medicines"]
    n_days = (
    sales["Sale_Date"].max() - sales["Sale_Date"].min()
    ).days + 1
    demand = (sales.groupby("Medicine_ID")["Quantity_Sold"].sum() / n_days).rename("Avg_Daily_Demand")
    stock = inv.groupby("Medicine_ID")["Current_Stock"].sum().rename("Current_Stock")
    t = med.set_index("Medicine_ID").join(demand).join(stock)
    t["Current_Stock"] = t["Current_Stock"].fillna(0)
    t["Avg_Daily_Demand"] = t["Avg_Daily_Demand"].fillna(0)
    t["Coverage_Days"] = np.where(t["Avg_Daily_Demand"] > 0,
                                  t["Current_Stock"] / t["Avg_Daily_Demand"], np.inf)
    t["Reorder_Point"] = t["Avg_Daily_Demand"] * t["Lead_Time"] + t["Safety_Stock"]
    t["Unit_Margin"] = t["Selling_Price"] - t["Unit_Cost"]

    def flag(r):
        if r["Avg_Daily_Demand"] <= 0:
            return "No sales"
        if r["Coverage_Days"] < r["Lead_Time"]:
            return "Critical"
        if r["Current_Stock"] < r["Reorder_Point"]:
            return "Reorder"
        if r["Coverage_Days"] > OVERSTOCK_DAYS:
            return "Overstock"
        return "OK"

    t["Status"] = t.apply(flag, axis=1)
    return t.reset_index()


def suggested_order_qty(avg_daily_demand: float, current_stock: float,
                        safety_stock: float, target_days: int) -> int:
    """Target Stock = demand x target days + safety; Order = max(0, target - stock)."""
    target = avg_daily_demand * target_days + safety_stock
    return int(max(0, np.ceil(target - current_stock)))



def expiring_batches(data: dict, as_of: pd.Timestamp, days: int) -> pd.DataFrame:
    """Return batches expiring within the next specified number of days."""
    inv = data["Inventory"].copy()

    inv["Days_To_Expiry"] = (
        inv["Expiry_Date"] - as_of
    ).dt.days

    return (
        inv[inv["Days_To_Expiry"].between(0, days)]
        .sort_values("Days_To_Expiry")
    )
