"""Tests for the data preparation pipeline (P2)."""

import filecmp

import pandas as pd
import pytest

from src.evaluation import load_data
from src.exact_baseline import solve_exact
from src.prepare_data import prepare_synthetic, validate_dataset

FILES = ["candidate_hubs.csv", "demand_points.csv", "walking_time_matrix.csv"]


def test_dataset_is_valid(tmp_path):
    prepare_synthetic(seed=42, out_dir=tmp_path)
    validate_dataset(tmp_path, strict=True)

    data = load_data(tmp_path)
    assert len(data.hub_ids) == 10
    assert 30 <= len(data.demand_ids) <= 100
    assert data.times.shape == (len(data.demand_ids), 10)
    assert solve_exact(data)["n_combinations"] == 120


def test_pipeline_is_reproducible(tmp_path):
    prepare_synthetic(seed=42, out_dir=tmp_path / "a")
    prepare_synthetic(seed=42, out_dir=tmp_path / "b")
    for name in FILES:
        assert filecmp.cmp(tmp_path / "a" / name, tmp_path / "b" / name,
                           shallow=False)


def test_strict_validation_rejects_too_few_points(tmp_path):
    prepare_synthetic(seed=42, out_dir=tmp_path)
    demands = pd.read_csv(tmp_path / "demand_points.csv").head(20)
    walking = pd.read_csv(tmp_path / "walking_time_matrix.csv")
    walking = walking[walking["demand_id"].isin(demands["demand_id"])]
    demands.to_csv(tmp_path / "demand_points.csv", index=False)
    walking.to_csv(tmp_path / "walking_time_matrix.csv", index=False)

    validate_dataset(tmp_path, strict=False)
    with pytest.raises(ValueError):
        validate_dataset(tmp_path, strict=True)
        