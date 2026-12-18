# Presentation guide (10 slides required by the project description)

| # | Slide | What to say / show |
|---|---|---|
| 1 | Company introduction | Pharmacy purchasing department; manager buys medicines under budget and stock-out risk. Data is **synthetic** (say it). 40 medicines, 4 suppliers, 90 days of sales. |
| 2 | Business problem | Cefixime (high criticality) has 11 units = 2.8 days of stock; delivery takes 2–7 days depending on supplier. Which supplier? |
| 3 | Alternatives | SUP001 Al-Shorouk, SUP002 Nile, SUP003 Delta, SUP004 Cairo (+ the manager can add a new one). |
| 4 | Criteria | Effective cost (cost), Lead time (cost), Credit days (benefit), Shelf life (benefit), MOQ (cost). All come from a quotation, so a **new supplier with no history** can still be evaluated. |
| 5 | Selected techniques | AHP for weights, TOPSIS for ranking, Monte Carlo simulation for risk. Why: AHP+TOPSIS taught as a pair (Type 2 DSS: supplier selection); simulation measures what TOPSIS cannot — uncertainty in demand. |
| 6 | Calculations & results | Show the hand-solved case: AHP matrix → weights 0.242/0.446/0.121/0.129/0.062, CR = 0.002; TOPSIS closeness SUP001 0.733, SUP003 0.559, SUP002 0.426, SUP004 0.263; simulation table. |
| 7 | **Live demo** | See script below. |
| 8 | Comparison of techniques | TOPSIS = deterministic, multi-criteria, subjective weights. Simulation = probabilistic, money only. They disagree here → that is the insight (break-even). |
| 9 | Final recommendation | Order from SUP001 unless a lost unit costs less than ~EGP 104 (≈7× margin); then SUP004. Manager decides. |
| 10 | Limitations & conclusion | Synthetic data; credit/shelf life are assumptions; 90-day history, no seasonality; fixed lead times; lost-sale cost is an assumption. |

## Live demo script (5 minutes)
1. **Dashboard**: 9 critical medicines; point at Cefixime (coverage 2.8 days vs lead time 7).
2. **Supplier Evaluation** → Cefixime (default). Quantity 116 is suggested; show that SUP004's 7% discount applies only because 116 ≥ 100.
3. **Add a new supplier** in the last row of the table (name, price, lead, credit, shelf, MOQ) — no history needed.
4. **AHP**: press *Inconsistent (demo)* → system rejects (CR 0.475). Press *Critical medicine* → CR 0.002, weights appear. Open "calculation steps".
5. **TOPSIS** steps expander → SUP001 wins.
6. **Simulation**: show P(stock-out): SUP001 4.5 % vs SUP004 100 %. Open the "by hand" expander (same algorithm as the lecture).
7. **Comparison**: techniques disagree; read the break-even sentence. Move the "cost of a lost sale" slider to 8 → recommendation flips.
8. **What-if**: demand +20 %, delay SUP004 by 2 days, or mark SUP001 unavailable.

## Questions the doctor may ask
- *Why is CR < 0.10?* Saaty's rule: above that, judgments are too contradictory to trust the weights. The system blocks the ranking.
- *Why vector normalization?* Standard TOPSIS; confirm it is the method used in class.
- *Why not ask the manager to compare suppliers in AHP?* AHP is used for criteria weights; supplier performance is measured numbers from the quotation, and TOPSIS ranks them. New suppliers have no history to judge.
- *Where does credit/shelf life come from?* Added by us as synthetic quotation terms (disclosed).
- *Is simulation's single run reliable?* The by-hand run is one replication (as in class); the system repeats it 10,000 times with the same random demand for every supplier.
- *Is this AI?* No. Transparent formulas only.
