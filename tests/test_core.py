
"""Tests for the current MEDISENSE decision methods: AHP and TOPSIS."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import ahp as A
from core.topsis import topsis


# -------------------------
# AHP tests
# -------------------------

def test_pair_indices():
    assert A.pair_indices(3) == [(0, 1), (0, 2), (1, 2)]


def test_judgment_ratio():
    assert A.judgment_ratio("equal", 5) == 1
    assert A.judgment_ratio("first", 4) == 4
    assert A.judgment_ratio("second", 4) == 0.25


def test_build_matrix_is_reciprocal():
    matrix = A.build_matrix(
        3,
        {
            (0, 1): 3,
            (0, 2): 5,
            (1, 2): 2,
        },
    )

    assert np.allclose(matrix, matrix.T ** -1)
    assert np.allclose(np.diag(matrix), 1)


def test_equal_judgments_produce_equal_weights():
    matrix = A.build_matrix(4, {})
    result = A.ahp(matrix)

    assert np.allclose(result["weights"], [0.25] * 4)
    assert abs(result["weights"].sum() - 1) < 1e-9
    assert result["CR"] == 0
    assert result["consistent"]


def test_inconsistent_judgments_are_detected():
    matrix = A.build_matrix(
        3,
        {
            (0, 1): 5,
            (0, 2): 0.2,
            (1, 2): 5,
        },
    )

    result = A.ahp(matrix)

    assert result["CR"] >= A.CR_LIMIT
    assert not result["consistent"]


# -------------------------
# TOPSIS tests
# -------------------------

def test_topsis_returns_valid_scores_and_ranks():
    matrix = np.array([
        [10, 2, 10],
        [12, 1, 5],
        [15, 4, 20],
    ])

    result = topsis(
        matrix,
        np.array([1, 1, 1]),
        [False, False, True],
    )

    assert len(result["closeness"]) == 3
    assert np.all(result["closeness"] >= 0)
    assert np.all(result["closeness"] <= 1)
    assert sorted(result["rank"].tolist()) == [1, 2, 3]


def test_topsis_respects_benefit_direction():
    matrix = np.array([
        [10],
        [20],
        [30],
    ])

    benefit_result = topsis(matrix, np.array([1]), [True])
    cost_result = topsis(matrix, np.array([1]), [False])

    # Higher value is better.
    assert benefit_result["rank"][2] == 1

    # Lower value is better.
    assert cost_result["rank"][0] == 1


def test_topsis_normalizes_weights():
    matrix = np.array([
        [10, 2],
        [20, 1],
        [15, 3],
    ])

    result_a = topsis(matrix, np.array([1, 1]), [False, False])
    result_b = topsis(matrix, np.array([5, 5]), [False, False])

    assert np.allclose(
        result_a["closeness"],
        result_b["closeness"],
    )


def test_topsis_handles_zero_columns():
    matrix = np.array([
        [10, 0],
        [20, 0],
        [15, 0],
    ])

    result = topsis(
        matrix,
        np.array([1, 1]),
        [False, True],
    )

    assert np.isfinite(result["closeness"]).all()
    assert sorted(result["rank"].tolist()) == [1, 2, 3]
