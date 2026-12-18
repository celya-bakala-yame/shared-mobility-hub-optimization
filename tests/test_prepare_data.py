"""Tests for the data preparation pipeline (P2)."""

import filecmp

import pandas as pd
import pytest

from src.evaluation import load_data
from src.exact_baseline import solve_exact
from src.prepare_data import (
    DEFAULT_BNLC,
    load_bnlc_sites,
    prepare,
    validate_dataset,
)

FILES = ["candidate_hubs.csv", "demand_points.csv", "walking_time_matrix.csv"]


@pytest.mark.parametrize("mode", ["bnlc", "synthetic"])
def test_dataset_is_valid(tmp_path, mode):
    prepare(mode, seed=42, out_dir=tmp_path)
    validate_dataset(tmp_path, strict=True)

    data = load_data(tmp_path)
    assert len(data.hub_ids) == 10
    assert 30 <= len(data.demand_ids) <= 100
    assert data.times.shape == (len(data.demand_ids), 10)
    assert solve_exact(data)["n_combinations"] == 120


def test_hubs_are_real_bnlc_sites(tmp_path):
    prepare("bnlc", seed=42, out_dir=tmp_path)
    hubs = pd.read_csv(tmp_path / "candidate_hubs.csv")
    raw = pd.read_csv(DEFAULT_BNLC, dtype=str)

    assert hubs["id_lieu"].is_unique
    assert set(hubs["id_lieu"]).issubset(set(raw["id_lieu"]))
    assert len(load_bnlc_sites(DEFAULT_BNLC)) >= 10


def test_pipeline_is_reproducible(tmp_path):
    prepare("bnlc", seed=42, out_dir=tmp_path / "a")
    prepare("bnlc", seed=42, out_dir=tmp_path / "b")
    for name in FILES:
        assert filecmp.cmp(tmp_path / "a" / name, tmp_path / "b" / name,
                           shallow=False)


def test_strict_validation_rejects_too_few_points(tmp_path):
    prepare("bnlc", seed=42, out_dir=tmp_path)
    demands = pd.read_csv(tmp_path / "demand_points.csv").head(20)
    walking = pd.read_csv(tmp_path / "walking_time_matrix.csv")
    walking = walking[walking["demand_id"].isin(demands["demand_id"])]
    demands.to_csv(tmp_path / "demand_points.csv", index=False)
    walking.to_csv(tmp_path / "walking_time_matrix.csv", index=False)

    validate_dataset(tmp_path, strict=False)
    with pytest.raises(ValueError):
        validate_dataset(tmp_path, strict=True)