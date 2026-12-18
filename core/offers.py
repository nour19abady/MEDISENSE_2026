"""Supplier offers: effective unit cost depends on the order quantity."""
import pandas as pd


def effective_unit_cost(offer, qty: float, as_of: pd.Timestamp):
    """Return (effective cost per unit, note) for an order of `qty` units."""
    price = float(offer["Unit_Cost"])
    otype = offer.get("Offer_Type")
    if otype is None or pd.isna(otype) or otype == "No Offer":
        return price, "No offer"
    valid = offer.get("Offer_Valid_Until")
    if pd.notna(valid) and valid < as_of:
        return price, "Offer expired"
    min_q = offer.get("Offer_Min_Qty")
    if pd.isna(min_q) or qty < min_q:
        return price, f"Offer needs >= {int(min_q)} units" if pd.notna(min_q) else "No offer"
    if otype == "Volume Discount":
        d = float(offer["Discount_Pct"])
        return price * (1 - d), f"{d:.0%} volume discount"
    if otype == "Buy X Get Y Free":
        free = float(offer["Bonus_Free_Units"])
        return price * min_q / (min_q + free), f"Buy {int(min_q)} get {int(free)} free"
    return price, "Unknown offer type"


def offers_table(data: dict, medicine_id: str, qty: int, as_of: pd.Timestamp) -> pd.DataFrame:
    """Quotations for one medicine. Order qty per supplier = max(qty, MOQ)."""
    rows = []
    sup = data["Suppliers"]
    for _, o in sup[sup["Medicine_ID"] == medicine_id].iterrows():
        order_qty = max(int(qty), int(o["Minimum_Order_Qty"]))
        cost, note = effective_unit_cost(o, order_qty, as_of)
        rows.append({
            "Supplier": f'{o["Supplier_ID"]} - {o["Supplier_Name"].split()[0]}',
            "Effective_Cost": round(cost, 2),
            "Lead_Time": int(o["Lead_Time"]),
            "Credit_Days": int(o["Credit_Days"]),
            "Shelf_Life_Months": int(o["Shelf_Life_Months"]),
            "MOQ": int(o["Minimum_Order_Qty"]),
            "Offer_Note": note,
        })
    return pd.DataFrame(rows)
