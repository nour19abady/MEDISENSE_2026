# MEDISENSE — Pharmacy Supplier Decision Support System

MEDISENSE helps pharmacy managers choose the most suitable medicine supplier when stock needs to be replenished.

**Decision problem:** Which supplier should the pharmacy order from?

## Decision-Making Techniques

MEDISENSE uses two decision-making techniques:

1. **AHP (Analytical Hierarchy Process):** Determines the importance weights of the selected criteria through pairwise comparisons and checks consistency using the Consistency Ratio (CR).
2. **TOPSIS (Technique for Order Preference by Similarity to Ideal Solution):** Ranks suppliers based on their quotation values and the weights calculated by AHP.

The system provides a recommendation while leaving the final purchasing decision to the pharmacy manager.

## Main Features

- Monitor medicine stock, demand, coverage days, and expiry.
- Compare registered suppliers and newly added suppliers.
- Evaluate suppliers using price, delivery time, payment credit, shelf life, minimum order quantity, and optional custom criteria.
- Customize criteria importance through AHP pairwise comparisons.
- Rank suppliers using TOPSIS.
- Explore deterministic What-if scenarios, including changes in priorities, supplier delays, and supplier availability.
- View detailed calculation steps.
- Export supplier comparison results as CSV.

## How to Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## How to Run Tests

```bash
python -m pytest tests -q
```

## Project Structure

```text
app.py
core/
    ahp.py
    criteria.py
    data.py
    inventory.py
    topsis.py
data/
tests/
docs/
```

## Data

The project uses a synthetic pharmacy dataset containing medicine, inventory, sales, and supplier quotation information.

Credit days and shelf life are additional supplier quotation attributes. Default values are provided when these columns are missing from the uploaded workbook.

## Supplier Evaluation

The manager can:

- Select the medicine requiring replenishment.
- Set the desired stock coverage period and order quantity.
- Compare at least two suppliers.
- Add a new supplier using its quotation details, without requiring historical transaction data.
- Select optional criteria and define custom criteria.
- Set priorities using AHP pairwise comparisons.
- Review the final TOPSIS ranking and recommendation.

**Important:** MEDISENSE is a Decision Support System, not an automated purchasing system. The pharmacy manager makes the final decision.
