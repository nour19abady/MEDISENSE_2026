"""AHP: pairwise comparison matrix -> criteria weights -> consistency ratio (CR)."""
import numpy as np

# Saaty's Random Index by matrix size n
RI = {1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}
CR_LIMIT = 0.10


def slider_to_ratio(s: int) -> float:
    """UI slider -8..+8  ->  a_ij.  0 = equal, +k = row criterion is (k+1)x more important,
    -k = column criterion is (k+1)x more important."""
    return float(s + 1) if s >= 0 else 1.0 / float(-s + 1)


def pair_indices(n: int):
    return [(i, j) for i in range(n) for j in range(i + 1, n)]


def build_matrix(n: int, judgments: dict) -> np.ndarray:
    """judgments[(i, j)] = a_ij for i < j. Lower triangle = reciprocals."""
    A = np.ones((n, n))
    for (i, j), v in judgments.items():
        A[i, j] = v
        A[j, i] = 1.0 / v
    return A


def ahp(A: np.ndarray) -> dict:
    n = A.shape[0]
    col_sum = A.sum(axis=0)
    normalized = A / col_sum
    weights = normalized.mean(axis=1)
    Aw = A @ weights
    ratios = Aw / weights
    lam = ratios.mean()
    ci = (lam - n) / (n - 1) if n > 1 else 0.0
    ri = RI.get(n, 1.49)
    cr = ci / ri if ri > 0 else 0.0
    return {"col_sum": col_sum, "normalized": normalized, "weights": weights, "Aw": Aw,
            "ratios": ratios, "lambda_max": lam, "CI": ci, "RI": ri, "CR": cr,
            "consistent": cr < CR_LIMIT}


def most_inconsistent_pair(A: np.ndarray, weights: np.ndarray):
    """Pair (i, j) whose judgment deviates most from the implied ratio w_i / w_j."""
    n = A.shape[0]
    worst, worst_dev = None, -1.0
    for i, j in pair_indices(n):
        dev = abs(np.log(A[i, j]) - np.log(weights[i] / weights[j]))
        if dev > worst_dev:
            worst, worst_dev = (i, j), dev
    return worst


def quick_matrix(ratings) -> np.ndarray:
    """Quick mode: the manager rates each criterion 1-5. a_ij = r_i / r_j (always perfectly consistent)."""
    r = np.asarray(ratings, dtype=float)
    return r[:, None] / r[None, :]


def level_text(s: int) -> str:
    """Plain-language description of a slider value (no Saaty jargon)."""
    words = {0: "equally important", 1: "slightly more important", 2: "a little more important",
             3: "moderately more important", 4: "clearly more important", 5: "strongly more important",
             6: "much more important", 7: "very strongly more important", 8: "extremely more important"}
    return words[min(abs(int(s)), 8)]


# Slider presets for the 5 criteria (Cost, Lead Time, Credit Days, Shelf Life, MOQ).
# Order of pairs: (0,1) (0,2) (0,3) (0,4) (1,2) (1,3) (1,4) (2,3) (2,4) (3,4)
PRESETS = {
    "Critical medicine (Lead Time first)": [-1, 1, 1, 3, 3, 2, 6, 0, 1, 1],
    "Cost-driven": [2, 4, 4, 6, 1, 1, 2, 0, 1, 1],
    "Balanced (all equal)": [0] * 10,
    "Inconsistent (demo - will be rejected)": [4, -4, 0, 0, 4, 0, 0, 0, 0, 0],
}
