# MEDISENSE — Pharmacy Supplier Decision Support System

Decision problem: a medicine will run out before the next delivery — **which supplier should we order from?**
Techniques: **AHP** (criteria weights + consistency check) → **TOPSIS** (supplier ranking) → **Monte Carlo Simulation** (stock-out risk). Compared at the end.

## Run
```
pip install -r requirements.txt
streamlit run app.py
```
Tests (they reproduce the hand-solved Cefixime problem): `python -m pytest tests -q`

## Structure
```
app.py                 Streamlit UI only (Dashboard, Supplier Evaluation, About)
core/criteria.py       editable criteria (switch optional ones off, add your own)
core/data.py           load + validate the workbook
core/inventory.py      demand, coverage, reorder point, suggested quantity, expiry
core/offers.py         effective unit cost at a given order quantity
core/ahp.py            AHP matrix, weights, lambda max, CI, CR, presets
core/topsis.py         TOPSIS (vector normalization)
core/simulation.py     demand table / random-number intervals / manual run / Monte Carlo
core/evaluation.py     TOPSIS + simulation + risk-adjusted cost + break-even
data/                  Pharmacy_DSS_Dataset_v2.xlsx (synthetic; + Credit_Days, Shelf_Life_Months)
tests/                 unit tests + app smoke tests
```
## Data
Synthetic. `Credit_Days` and `Shelf_Life_Months` were added by the team (supplier-level assumptions).

## What the manager can change
- Criteria: tick/untick Payment credit, Shelf life, Minimum order; add custom criteria (name + higher/lower is better).
- Priorities: Quick (rate 1-5) or Detailed (pairwise, with consistency check).
- Suppliers: choose registered ones, add new quotations, edit any value.
- Data: upload your own Excel (sheets Medicines, Inventory, Sales, Suppliers); sidebar switch shows all calculation steps.
