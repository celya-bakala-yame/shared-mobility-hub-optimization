"""Shared evaluation functions for hub location optimization."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass
class ProblemData:
    hub_ids: list
    demand_ids: list
    weights: np.ndarray
    times: np.ndarray
    hubs: pd.DataFrame
    demands: pd.DataFrame


def load_data(data_dir):
    """Load and validate the three input CSV files."""

    data_dir = Path(data_dir)

    try:
        hubs = pd.read_csv(
            data_dir / "candidate_hubs.csv"
        )
        demands = pd.read_csv(
            data_dir / "demand_points.csv"
        )
        walking = pd.read_csv(
            data_dir / "walking_time_matrix.csv"
        )
    except (OSError, ValueError) as error:
        raise ValueError(f"Cannot load dataset: {error}") from error

    required_columns = [
        (hubs, ["hub_id", "latitude", "longitude"]),
        (demands, [
            "demand_id", "latitude", "longitude", "weight"
        ]),
        (walking, [
            "demand_id", "hub_id", "walking_time_min"
        ])
    ]

    for frame, columns in required_columns:
        if not set(columns).issubset(frame.columns):
            raise ValueError("Missing required columns.")

        if frame[columns].isna().any().any():
            raise ValueError("Missing values detected.")

    if len(hubs) != 10 or demands.empty:
        raise ValueError("Invalid dataset dimensions.")

    if not hubs["hub_id"].is_unique:
        raise ValueError("Duplicate hub IDs.")

    if not demands["demand_id"].is_unique:
        raise ValueError("Duplicate demand IDs.")

    if walking.duplicated(["demand_id", "hub_id"]).any():
        raise ValueError("Duplicate demand-hub pairs.")

    for frame in (hubs, demands):
        for column, limit in [
            ("latitude", 90), ("longitude", 180)
        ]:
            frame[column] = pd.to_numeric(
                frame[column], errors="raise"
            )

            values = frame[column].to_numpy(dtype=float)

            if (
                not np.isfinite(values).all()
                or (np.abs(values) > limit).any()
            ):
                raise ValueError("Invalid coordinates.")

    demands["weight"] = pd.to_numeric(
        demands["weight"], errors="raise"
    )

    walking["walking_time_min"] = pd.to_numeric(
        walking["walking_time_min"], errors="raise"
    )

    hubs = hubs.sort_values(
        "hub_id"
    ).reset_index(drop=True)

    demands = demands.sort_values(
        "demand_id"
    ).reset_index(drop=True)

    hub_ids = hubs["hub_id"].tolist()
    demand_ids = demands["demand_id"].tolist()

    expected_hubs = [f"H{i:02d}" for i in range(1, 11)]

    if hub_ids != expected_hubs:
        raise ValueError("Expected hub IDs H01 to H10.")

    weights = demands["weight"].to_numpy(dtype=float)

    if (
        not np.isfinite(weights).all()
        or (weights <= 0).any()
        or (weights != np.floor(weights)).any()
    ):
        raise ValueError("Weights must be positive integers.")

    expected_pairs = {
        (d, h)
        for d in demand_ids
        for h in hub_ids
    }

    actual_pairs = set(zip(
        walking["demand_id"],
        walking["hub_id"]
    ))

    if actual_pairs != expected_pairs:
        raise ValueError("Invalid walking-time matrix.")

    times = walking.pivot(
        index="demand_id",
        columns="hub_id",
        values="walking_time_min"
    ).reindex(
        index=demand_ids,
        columns=hub_ids
    ).to_numpy(dtype=float)

    if not np.isfinite(times).all() or (times < 0).any():
        raise ValueError("Invalid walking times.")

    return ProblemData(
        hub_ids=hub_ids,
        demand_ids=demand_ids,
        weights=weights,
        times=times,
        hubs=hubs,
        demands=demands
    )


def cost_from_indices(indices, data):
    """Compute total weighted walking time."""

    indices = list(indices)

    if len(indices) != 3:
        raise ValueError("Exactly three hubs are required.")

    if not all(
        isinstance(i, (int, np.integer))
        and not isinstance(i, (bool, np.bool_))
        for i in indices
    ):
        raise ValueError("Hub indices must be integers.")

    if len(set(indices)) != 3:
        raise ValueError("Selected hubs must be distinct.")

    if any(i < 0 or i >= len(data.hub_ids) for i in indices):
        raise ValueError("Invalid hub index.")

    nearest_times = data.times[:, indices].min(axis=1)

    return float(np.sum(data.weights * nearest_times))


def evaluate_fitness(hubs, data):
    """Evaluate a solution expressed using hub IDs."""

    hubs = list(hubs)

    if any(hub not in data.hub_ids for hub in hubs):
        raise ValueError("Unknown hub ID.")

    indices = [
        data.hub_ids.index(hub)
        for hub in hubs
    ]

    return cost_from_indices(indices, data)


def compute_assignments(hubs, data):
    """Assign each demand point to its nearest selected hub."""

    hubs = sorted(hubs)

    # Validate selected hubs.
    evaluate_fitness(hubs, data)

    indices = [
        data.hub_ids.index(hub)
        for hub in hubs
    ]

    selected_times = data.times[:, indices]

    nearest_positions = selected_times.argmin(axis=1)

    nearest_times = selected_times.min(axis=1)

    assigned_hubs = [
        hubs[position]
        for position in nearest_positions
    ]

    return pd.DataFrame({
        "demand_id": data.demand_ids,
        "hub_id": assigned_hubs,
        "weight": data.weights,
        "walking_time_min": nearest_times,
        "weighted_walking_time": (
            data.weights * nearest_times
        )
    })


def compute_metrics(ga, exact, data, seed, t):
    """Build the content of metrics.json from the GA and exact results."""

    total = float(ga["cost"])
    optimum = float(exact["cost"])

    # The exact method is optimal: a cheaper GA solution reveals a bug.
    if total < optimum - 1e-6:
        raise ValueError("GA cost is lower than the exact optimal cost.")

    if not np.isclose(total, evaluate_fitness(ga["selected_hubs"], data)):
        raise ValueError("GA cost does not match its selected hubs.")

    if optimum == 0:
        gap = None
    else:
        gap = max(0.0, 100 * (total - optimum) / optimum)

    return {
        "selected_hubs": sorted(ga["selected_hubs"]),
        "total_weighted_walking_time": total,
        "average_weighted_walking_time": total / float(data.weights.sum()),
        "exact_optimal_cost": optimum,
        "relative_optimality_gap_percent": gap,
        "random_seed": int(seed),
        "execution_time_seconds": float(t)
    }
