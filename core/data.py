"""Data loading and validation. The workbook is the initial data source (synthetic)."""
from pathlib import Path

import pandas as pd

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "Pharmacy_DSS_Dataset_v2.xlsx"
DECISION_DATE = pd.Timestamp("2026-12-10")  # decision date assumed by the dataset README

REQUIRED = {
    "Medicines": ["Medicine_ID", "Medicine_Name", "Category", "Unit_Cost", "Selling_Price",
                  "Criticality", "Lead_Time", "Safety_Stock"],
    "Inventory": ["Medicine_ID", "Current_Stock", "Expiry_Date"],
    "Sales": ["Medicine_ID", "Sale_Date", "Quantity_Sold"],
    "Suppliers": ["Supplier_ID", "Supplier_Name", "Medicine_ID", "Unit_Cost", "Lead_Time",
                  "Minimum_Order_Qty", "Offer_Type", "Offer_Min_Qty", "Discount_Pct",
                  "Bonus_Free_Units", "Offer_Valid_Until"],
}
# Not in every workbook: filled with neutral defaults (the manager can edit them in the quotation table)
OPTIONAL_DEFAULTS = {"Credit_Days": 30, "Shelf_Life_Months": 12}


def validate(data: dict) -> list:
    """Return a list of problems (empty list = data is usable)."""
    problems = []
    for sheet, cols in REQUIRED.items():
        missing = [c for c in cols if c not in data[sheet].columns]
        if missing:
            problems.append(f"Sheet '{sheet}' is missing columns: {missing}")
    if problems:
        return problems
    med_ids = set(data["Medicines"]["Medicine_ID"])
    for sheet in ("Inventory", "Sales", "Suppliers"):
        unknown = set(data[sheet]["Medicine_ID"]) - med_ids
        if unknown:
            problems.append(f"'{sheet}' references unknown medicines: {sorted(unknown)[:5]}")
    if data["Medicines"]["Medicine_ID"].duplicated().any():
        problems.append("Duplicate Medicine_ID in Medicines.")
    return problems


def load_workbook(path=DATA_FILE) -> dict:
    """path: file path or an uploaded file object."""
    book = pd.ExcelFile(path)
    missing_sheets = [n for n in REQUIRED if n not in book.sheet_names]
    if missing_sheets:
        raise ValueError(f"Missing sheets: {missing_sheets}")
    data = {name: book.parse(name) for name in REQUIRED}
    notes = []
    for col, default in OPTIONAL_DEFAULTS.items():
        if col not in data["Suppliers"].columns:
            data["Suppliers"][col] = default
            notes.append(col)
    data["_filled_defaults"] = notes
    data["Inventory"]["Expiry_Date"] = pd.to_datetime(data["Inventory"]["Expiry_Date"])
    data["Sales"]["Sale_Date"] = pd.to_datetime(data["Sales"]["Sale_Date"])
    data["Suppliers"]["Offer_Valid_Until"] = pd.to_datetime(data["Suppliers"]["Offer_Valid_Until"])
    problems = validate(data)
    if problems:
        raise ValueError("; ".join(problems))
    return data
