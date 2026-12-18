"""TOPSIS with vector normalization (sqrt of sum of squares)."""
import numpy as np


def topsis(matrix: np.ndarray, weights: np.ndarray, is_benefit: list) -> dict:
    M = np.asarray(matrix, dtype=float)
    w = np.asarray(weights, dtype=float)
    w = w / w.sum()
    benefit = np.asarray(is_benefit, dtype=bool)
    denom = np.sqrt((M ** 2).sum(axis=0))
    denom[denom == 0] = 1.0
    R = M / denom                                   # step 2: normalize
    V = R * w                                       # step 3: weight
    best = np.where(benefit, V.max(axis=0), V.min(axis=0))     # step 4: ideal best
    worst = np.where(benefit, V.min(axis=0), V.max(axis=0))    # step 4: ideal worst
    d_plus = np.sqrt(((V - best) ** 2).sum(axis=1))            # step 5: distances
    d_minus = np.sqrt(((V - worst) ** 2).sum(axis=1))
    total = d_plus + d_minus
    closeness = np.divide(d_minus, total, out=np.full_like(total, 0.5), where=total != 0)  # step 6
    order = (-closeness).argsort(kind="stable")
    rank = np.empty(len(closeness), dtype=int)
    rank[order] = np.arange(1, len(closeness) + 1)
    return {"denominator": denom, "normalized": R, "weighted": V, "ideal_best": best,
            "ideal_worst": worst, "d_plus": d_plus, "d_minus": d_minus,
            "closeness": closeness, "rank": rank}
