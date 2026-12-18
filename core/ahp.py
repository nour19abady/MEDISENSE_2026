
"""AHP: pairwise comparison matrix -> criteria weights -> consistency ratio (CR)."""
import numpy as np

# Saaty's Random Index by matrix size n
RI = {
    1: 0.0, 2: 0.0, 3: 0.58, 4: 0.90, 5: 1.12,
    6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49
}

CR_LIMIT = 0.10


def pair_indices(n: int):
    """Return all unique criterion pairs (i, j), where i < j."""
    return [(i, j) for i in range(n) for j in range(i + 1, n)]


def judgment_ratio(direction: str, strength: int) -> float:
    """
    Convert a pairwise answer into an AHP ratio.

    direction:
        'equal' -> both criteria are equally important
        'first' -> first criterion is more important
        'second' -> second criterion is more important

    strength: Saaty scale from 2 to 9.
    """
    if direction == "equal":
        return 1.0

    if strength not in range(2, 10):
        raise ValueError("Strength must be between 2 and 9.")

    if direction == "first":
        return float(strength)

    if direction == "second":
        return 1.0 / float(strength)

    raise ValueError("Invalid comparison direction.")


def build_matrix(n: int, judgments: dict) -> np.ndarray:
    """
    Build a reciprocal pairwise comparison matrix.

    judgments[(i, j)] = a_ij for i < j.
    The lower triangle is automatically filled with reciprocals.
    """
    matrix = np.ones((n, n), dtype=float)

    for (i, j), value in judgments.items():
        if not (0 <= i < j < n):
            raise ValueError("Invalid criterion pair.")

        if value <= 0:
            raise ValueError("AHP judgments must be positive.")

        matrix[i, j] = float(value)
        matrix[j, i] = 1.0 / float(value)

    return matrix


def ahp(matrix: np.ndarray) -> dict:
    """Calculate criteria weights and consistency ratio."""
    n = matrix.shape[0]

    if n == 0:
        raise ValueError("At least one criterion is required.")

    col_sum = matrix.sum(axis=0)
    normalized = matrix / col_sum
    weights = normalized.mean(axis=1)

    if n == 1:
        lam = 1.0
        ci = 0.0
    else:
        Aw = matrix @ weights
        ratios = Aw / weights
        lam = ratios.mean()
        ci = (lam - n) / (n - 1)

    ri = RI.get(n, 1.49)
    cr = ci / ri if ri > 0 else 0.0

    return {
        "col_sum": col_sum,
        "normalized": normalized,
        "weights": weights,
        "Aw": matrix @ weights,
        "ratios": (matrix @ weights) / weights,
        "lambda_max": lam,
        "CI": ci,
        "RI": ri,
        "CR": cr,
        "consistent": cr < CR_LIMIT
    }


def most_inconsistent_pair(matrix: np.ndarray, weights: np.ndarray):
    """Find the pair whose judgment deviates most from the implied weight ratio."""
    n = matrix.shape[0]
    worst = None
    worst_dev = -1.0

    for i, j in pair_indices(n):
        dev = abs(
            np.log(matrix[i, j]) -
            np.log(weights[i] / weights[j])
        )

        if dev > worst_dev:
            worst = (i, j)
            worst_dev = dev

    return worst


# Example judgments for the five default criteria:
# Price, Delivery time, Payment credit, Shelf life, Minimum order.
# Values are direct AHP ratios, not slider positions.
PRESETS = {
    "Critical medicine (Lead Time first)": [
        0.5, 2, 2, 4, 4, 3, 7, 1, 2, 2
    ],
    "Cost-driven": [
        3, 5, 5, 7, 2, 2, 3, 1, 2, 2
    ],
    "Balanced (all equal)": [1] * 10,
    "Inconsistent (demo - will be rejected)": [
        5, 0.2, 1, 1, 5, 1, 1, 1, 1, 1
    ],
}
