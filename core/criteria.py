"""Decision criteria: the manager can switch optional criteria off and add his own.

A criterion = one column in the supplier quotation table.
Price and Delivery time are required for supplier comparison.
"""
import copy
import re

MAX_ACTIVE = 8   # AHP gets hard to answer honestly beyond ~8 criteria


DEFAULT_CRITERIA = [
    dict(
        col="Unit_Cost", name="Price", unit="EGP / unit",
        benefit=False, required=True, active=True, custom=False,
        hint="Supplier's quoted price per unit"
    ),
    dict(
        col="Lead_Time", name="Delivery time", unit="days",
        benefit=False, required=True, active=True, custom=False,
        hint="Days until the order arrives"
    ),
    dict(
        col="Credit_Days", name="Payment credit", unit="days",
        benefit=True, required=False, active=True, custom=False,
        hint="How many days you can wait before paying"
    ),
    dict(
        col="Shelf_Life_Months", name="Shelf life", unit="months",
        benefit=True, required=False, active=True, custom=False,
        hint="Months before expiry when the goods arrive"
    ),
    dict(
        col="MOQ", name="Minimum order", unit="units",
        benefit=False, required=False, active=True, custom=False,
        hint="Smallest quantity the supplier accepts"
    ),
]


def default_criteria() -> list:
    return copy.deepcopy(DEFAULT_CRITERIA)


def make_custom(name: str, benefit: bool, unit: str = "") -> dict:
    slug = re.sub(r"[^0-9A-Za-z]+", "_", name).strip("_") or "Custom"
    return dict(col=f"X_{slug}", name=name.strip(), unit=unit.strip(), benefit=benefit, required=False,
                active=True, custom=True,
                hint=("Higher is better" if benefit else "Lower is better"))


def active(criteria: list) -> list:
    return [c for c in criteria if c["active"]]


def direction_text(c: dict) -> str:
    return "higher is better" if c["benefit"] else "lower is better"
