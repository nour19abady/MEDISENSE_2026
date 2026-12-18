# MEDISENSE — Presentation Guide

## Slide 1 — Introduction
MEDISENSE is a Pharmacy Supplier Decision Support System.

It helps pharmacy managers make better supplier selection decisions when medicines need replenishment.

The project uses a synthetic pharmacy dataset for demonstration and evaluation.

## Slide 2 — Business Problem
Pharmacies must maintain medicine availability while considering supplier quotation conditions.

The manager needs to select a supplier based on multiple criteria, not price alone.

**Main question:** Which supplier is the most suitable for the medicine that needs replenishment?

## Slide 3 — Alternatives
The system compares available supplier quotations for the selected medicine.

The manager can:
- Select existing suppliers.
- Add a new supplier.
- Evaluate a new supplier even without historical transactions, using its quotation details.

## Slide 4 — Decision Criteria
The manager can evaluate suppliers using:

| Criterion | Direction |
|---|---|
| Unit Cost | Lower is better |
| Delivery Time | Lower is better |
| Payment Credit Days | Higher is better |
| Shelf Life (Months) | Higher is better |
| Minimum Order Quantity (MOQ) | Lower is better |
| Custom Criteria | Defined by the manager |

The manager can activate optional criteria and add custom criteria when needed.

## Slide 5 — Selected Techniques
MEDISENSE uses two techniques:

**AHP — Analytical Hierarchy Process**
- Collects the manager's pairwise comparisons.
- Calculates the relative importance of criteria.
- Checks consistency using the Consistency Ratio (CR).
- Accepts the judgments when CR is below 0.10.

**TOPSIS — Technique for Order Preference by Similarity to Ideal Solution**
- Evaluates supplier quotations using the selected criteria.
- Uses AHP weights.
- Calculates the relative closeness to the ideal solution.
- Ranks suppliers from best to worst.

## Slide 6 — Calculations and Results
Demonstrate the decision process:

1. Select a medicine and review its stock information.
2. Review supplier quotations and order quantities.
3. Compare the criteria using AHP.
4. Review the consistency ratio and calculated weights.
5. Run TOPSIS to rank the suppliers.
6. Review the recommended supplier and estimated purchase cost.

Use the live system results during the presentation. Do not use results from previous versions of the project.

## Slide 7 — Live System Demonstration
Suggested demonstration flow:

1. Open the Dashboard and explain stock status, demand, and expiry monitoring.
2. Open Supplier Evaluation and select a medicine.
3. Review the suggested order quantity.
4. Compare the available supplier quotations.
5. Add a new supplier quotation to demonstrate that historical transactions are not required.
6. Open AHP and demonstrate pairwise comparisons.
7. Show the consistency ratio and criteria weights.
8. Open TOPSIS results and explain the supplier ranking.
9. Show the What-if section and demonstrate how changing priorities or supplier availability can affect the recommendation.

## Slide 8 — What-if Analysis
The system provides deterministic scenario analysis.

The manager can explore:
- Equal importance for all criteria.
- Changing the importance of one criterion.
- Increasing a supplier's delivery time.
- Marking a supplier as unavailable.

TOPSIS recalculates the ranking under the changed scenario.

These scenarios help the manager understand how sensitive the recommendation is to different conditions.

## Slide 9 — Recommendation
MEDISENSE recommends the supplier with the highest TOPSIS closeness score.

The recommendation considers:
- The manager's priorities.
- Supplier quotation values.
- The selected criteria and their directions.

The system supports the purchasing decision; the manager remains responsible for the final choice.

## Slide 10 — Limitations and Conclusion

**Limitations**
- The demonstration dataset is synthetic.
- Some supplier attributes, such as payment credit and shelf life, are assumptions in the sample data.
- The ranking depends on the criteria and weights selected by the manager.
- TOPSIS evaluates the available quotations and does not guarantee future supplier performance.
- The system does not use AI or probabilistic simulation.

**Conclusion**

MEDISENSE combines AHP and TOPSIS in a practical decision support system to help pharmacy managers compare suppliers transparently and make more informed purchasing decisions.

---

## Questions the Doctor May Ask

**Why did you choose AHP?**

AHP helps the manager express the relative importance of decision criteria through pairwise comparisons and provides a consistency check.

**Why did you choose TOPSIS?**

TOPSIS ranks suppliers by comparing their performance with an ideal best and an ideal worst solution.

**Why use AHP and TOPSIS together?**

AHP calculates the criteria weights, while TOPSIS uses these weights to evaluate and rank the alternatives.

**Why is CR below 0.10?**

A CR below 0.10 indicates an acceptable level of consistency in the pairwise judgments.

**Why don't you compare suppliers using AHP directly?**

AHP is used to calculate criteria importance. TOPSIS evaluates supplier performance using the actual quotation values.

**How can you evaluate a new supplier without transaction history?**

The system evaluates the new supplier using its quotation details and the same selected criteria applied to other suppliers.

**Is MEDISENSE an AI system?**

No. It is a Decision Support System based on transparent AHP and TOPSIS mathematical methods.

**Does the system make the final purchasing decision?**

No. It provides a recommendation, while the pharmacy manager makes the final decision.
