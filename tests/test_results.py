"""Tests for the metrics and the figures (P4)."""

from pathlib import Path

import pytest

from src.evaluation import compute_assignments, compute_metrics, load_data
from src.exact_baseline import solve_exact
from src.visualization import plot_solution

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def data():
    return load_data(FIXTURES)


def test_metrics_on_known_optimum(data):
    exact = solve_exact(data)
    metrics = compute_metrics(exact, exact, data, 42, 0.1)

    assert len(metrics) == 7
    assert metrics["selected_hubs"] == ["H01", "H02", "H03"]
    assert metrics["total_weighted_walking_time"] == pytest.approx(90)
    assert metrics["average_weighted_walking_time"] == pytest.approx(3)
    assert metrics["relative_optimality_gap_percent"] == pytest.approx(0)


def test_metrics_reject_cost_below_optimum(data):
    exact = solve_exact(data)
    with pytest.raises(ValueError):
        compute_metrics({**exact, "cost": 80}, exact, data, 42, 0.1)


def test_gap_is_null_when_optimum_is_zero(data):
    data.times = data.times * 0
    exact = solve_exact(data)
    metrics = compute_metrics(exact, exact, data, 42, 0.1)
    assert metrics["relative_optimality_gap_percent"] is None


def test_solution_figure_is_created(data, tmp_path):
    hubs = ["H01", "H02", "H03"]
    path = plot_solution(
        data, hubs, compute_assignments(hubs, data), tmp_path / "a.png", True
    )
    assert path.stat().st_size > 0
