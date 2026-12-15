"""Tests for the shared evaluation module and exact solver."""

from dataclasses import replace
from pathlib import Path
import shutil

import numpy as np
import pandas as pd
import pytest

from src.evaluation import (
    load_data,
    cost_from_indices,
    evaluate_fitness,
    compute_assignments
)

from src.exact_baseline import solve_exact


FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def data():
    """Load the synthetic test dataset."""
    return load_data(FIXTURES)


def test_load_data(data):
    """Check dataset dimensions and total demand."""

    assert len(data.hub_ids) == 10
    assert len(data.demand_ids) == 12
    assert data.weights.shape == (12,)
    assert data.times.shape == (12, 10)
    assert data.weights.sum() == 30


def test_fitness(data):
    """Check the known optimal objective value."""

    hubs = ["H01", "H02", "H03"]

    assert evaluate_fitness(hubs, data) == pytest.approx(90)
    assert cost_from_indices([0, 1, 2], data) == pytest.approx(90)


def test_exact_solution(data):
    """Check exhaustive enumeration against the known optimum."""

    result = solve_exact(data)

    assert result["selected_hubs"] == ["H01", "H02", "H03"]
    assert result["cost"] == pytest.approx(90)
    assert result["n_combinations"] == 120
    assert result["runtime_s"] >= 0


def test_assignments(data):
    """Check assignment feasibility and objective consistency."""

    hubs = ["H01", "H02", "H03"]

    assignments = compute_assignments(hubs, data)

    assert len(assignments) == 12
    assert assignments["demand_id"].is_unique

    assert set(assignments["demand_id"]) == set(data.demand_ids)
    assert set(assignments["hub_id"]).issubset(hubs)

    assert assignments["weighted_walking_time"].sum() == (
        pytest.approx(90)
    )

    assert assignments["weight"].sum() == pytest.approx(30)


def test_assignment_tie_breaking(data):
    """Equal walking times must favor the smallest hub ID."""

    times = data.times.copy()
    times[0, :3] = 5

    modified_data = replace(data, times=times)

    assignments = compute_assignments(
        ["H03", "H02", "H01"],
        modified_data
    )

    assert assignments.iloc[0]["hub_id"] == "H01"


@pytest.mark.parametrize("hubs", [
    ["H01", "H02"],
    ["H01", "H01", "H03"],
    ["H01", "H02", "H99"],
    ["H01", "H02", "H03", "H04"]
])
def test_invalid_hub_selection(data, hubs):
    """Reject infeasible hub selections."""

    with pytest.raises(ValueError):
        evaluate_fitness(hubs, data)


def test_incomplete_walking_matrix(tmp_path):
    """Reject a dataset with a missing demand-hub pair."""

    for filename in [
        "candidate_hubs.csv",
        "demand_points.csv",
        "walking_time_matrix.csv"
    ]:
        shutil.copy(FIXTURES / filename, tmp_path / filename)

    matrix_path = tmp_path / "walking_time_matrix.csv"

    matrix = pd.read_csv(matrix_path)

    matrix.iloc[:-1].to_csv(matrix_path, index=False)

    with pytest.raises(ValueError):
        load_data(tmp_path)
