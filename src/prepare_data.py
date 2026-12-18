"""Data preparation pipeline for the hub location project (P2).

Generates the three input files required by docs/interfaces.md:

    data/processed/candidate_hubs.csv
    data/processed/demand_points.csv
    data/processed/walking_time_matrix.csv

Data decision (D02): option C, fully synthetic data. The proposed real
sources (BNLC pickup locations, INSEE residence-to-study flows) could not
be prepared in time; the synthetic instance is placed on an illustrative
3 km x 3 km area around Cite Descartes (Champs-sur-Marne / Noisy-le-Grand)
so that coordinates are realistic WGS84 values. No point corresponds to a
real address, car-pool site or survey respondent.

Usage:
    python -m src.prepare_data --mode synthetic --seed 42
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.evaluation import load_data


# ---------------------------------------------------------------------------
# Assumptions (documented in data/README.md and in report section 3)
# ---------------------------------------------------------------------------

CENTER_LAT = 48.8396          # Cite Descartes area (illustrative centre)
CENTER_LON = 2.5876
HALF_SIDE_M = 1500.0          # study area = 3 km x 3 km

N_HUBS = 10
N_CLUSTERS = 4                # residential clusters
POINTS_PER_CLUSTER = 12
N_SCATTERED = 12              # isolated demand points
N_DEMAND = N_CLUSTERS * POINTS_PER_CLUSTER + N_SCATTERED   # = 60

CLUSTER_SPREAD_M = 300.0      # std. dev. of points around a cluster centre
CLUSTER_WEIGHT = (10, 40)     # commuters per clustered point (inclusive)
SCATTERED_WEIGHT = (3, 15)    # commuters per isolated point (inclusive)
HUB_JITTER_M = 200.0          # random shift of candidate sites

WALK_SPEED_KMH = 5.0          # average walking speed
DETOUR_FACTOR = 1.3           # street distance / straight-line distance
EARTH_RADIUS_M = 6_371_000.0

MIN_DEMAND, MAX_DEMAND = 30, 100

DEFAULT_OUT = Path(__file__).resolve().parents[1] / "data" / "processed"


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def metres_to_latlon(x_m, y_m):
    """Convert local east/north offsets (m) around the centre to WGS84."""

    lat = CENTER_LAT + np.degrees(np.asarray(y_m) / EARTH_RADIUS_M)
    lon = CENTER_LON + np.degrees(
        np.asarray(x_m) / (EARTH_RADIUS_M * np.cos(np.radians(CENTER_LAT)))
    )
    return lat, lon


def haversine_m(lat1, lon1, lat2, lon2):
    """Great-circle distance in metres (vectorised, broadcasting)."""

    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_M * np.arcsin(np.sqrt(a))


# ---------------------------------------------------------------------------
# Generation steps (D03, D04, D05)
# ---------------------------------------------------------------------------

def generate_candidate_hubs(rng):
    """D03 - 10 candidate sites spread over the area (3-4-3 layout)."""

    rows = [(-900, 900), (0, 1000), (900, 900),
            (-1100, 0), (-350, 100), (350, -100), (1100, 0),
            (-900, -900), (0, -1000), (900, -900)]
    base = np.array(rows, dtype=float)
    xy = base + rng.uniform(-HUB_JITTER_M, HUB_JITTER_M, size=base.shape)
    xy = np.clip(xy, -HALF_SIDE_M, HALF_SIDE_M)
    lat, lon = metres_to_latlon(xy[:, 0], xy[:, 1])

    return pd.DataFrame({
        "hub_id": [f"H{j:02d}" for j in range(1, N_HUBS + 1)],
        "latitude": np.round(lat, 6),
        "longitude": np.round(lon, 6),
    })


def generate_demand_points(rng):
    """D04 - 60 weighted demand points: 4 clusters + scattered points."""

    centres = np.array([[-800, 700], [800, 800], [-700, -800], [900, -600]],
                       dtype=float)
    xy, weights = [], []

    for centre in centres:
        xy.append(rng.normal(centre, CLUSTER_SPREAD_M,
                             size=(POINTS_PER_CLUSTER, 2)))
        weights.append(rng.integers(CLUSTER_WEIGHT[0], CLUSTER_WEIGHT[1] + 1,
                                    size=POINTS_PER_CLUSTER))

    xy.append(rng.uniform(-HALF_SIDE_M, HALF_SIDE_M, size=(N_SCATTERED, 2)))
    weights.append(rng.integers(SCATTERED_WEIGHT[0], SCATTERED_WEIGHT[1] + 1,
                                size=N_SCATTERED))

    xy = np.clip(np.vstack(xy), -HALF_SIDE_M, HALF_SIDE_M)
    lat, lon = metres_to_latlon(xy[:, 0], xy[:, 1])

    return pd.DataFrame({
        "demand_id": [f"D{i:03d}" for i in range(1, len(xy) + 1)],
        "latitude": np.round(lat, 6),
        "longitude": np.round(lon, 6),
        "weight": np.concatenate(weights).astype(int),
    })


def compute_walking_times(hubs, demands):
    """D05 - long-format walking-time matrix (minutes).

    time = haversine distance x detour factor / walking speed
    """

    dist = haversine_m(
        demands["latitude"].to_numpy()[:, None],
        demands["longitude"].to_numpy()[:, None],
        hubs["latitude"].to_numpy()[None, :],
        hubs["longitude"].to_numpy()[None, :],
    )
    minutes = dist * DETOUR_FACTOR / (WALK_SPEED_KMH * 1000 / 60)

    return pd.DataFrame({
        "demand_id": np.repeat(demands["demand_id"].to_numpy(), len(hubs)),
        "hub_id": np.tile(hubs["hub_id"].to_numpy(), len(demands)),
        "walking_time_min": np.round(minutes.ravel(), 3),
    })


# ---------------------------------------------------------------------------
# Validation (D07)
# ---------------------------------------------------------------------------

def validate_dataset(data_dir, strict=True):
    """Validate the three input files; raise ValueError on any problem.

    load_data (P1) already checks columns, missing values, duplicate IDs,
    coordinates, positive integer weights, H01-H10 and a complete,
    finite, non-negative walking-time matrix. With strict=True the final
    project scope is also enforced (10 hubs, 30 to 100 demand points).
    """

    data = load_data(data_dir)

    if strict:
        n_hubs, n_demand = len(data.hub_ids), len(data.demand_ids)
        if n_hubs != N_HUBS:
            raise ValueError(f"Expected {N_HUBS} hubs, found {n_hubs}.")
        if not MIN_DEMAND <= n_demand <= MAX_DEMAND:
            raise ValueError(
                f"Expected {MIN_DEMAND}-{MAX_DEMAND} demand points, "
                f"found {n_demand}."
            )
        expected = [f"D{i:03d}" for i in range(1, n_demand + 1)]
        if data.demand_ids != expected:
            raise ValueError("Demand IDs must be D001, D002, ... without gaps.")

    return None


# ---------------------------------------------------------------------------
# Pipeline (D06)
# ---------------------------------------------------------------------------

def prepare_synthetic(seed=42, out_dir=DEFAULT_OUT):
    """Generate, export and validate the synthetic dataset."""

    rng = np.random.default_rng(seed)
    hubs = generate_candidate_hubs(rng)
    demands = generate_demand_points(rng)
    walking = compute_walking_times(hubs, demands)

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    hubs.to_csv(out_dir / "candidate_hubs.csv", index=False)
    demands.to_csv(out_dir / "demand_points.csv", index=False)
    walking.to_csv(out_dir / "walking_time_matrix.csv", index=False)

    validate_dataset(out_dir, strict=True)
    return hubs, demands, walking


def summarize(hubs, demands, walking):
    """Print the statistics reported in report section 3."""

    t = walking["walking_time_min"]
    w = demands["weight"]
    print("Dataset OK")
    print(f"  candidate hubs      : {len(hubs)}")
    print(f"  demand points       : {len(demands)}")
    print(f"  commuters (sum w)   : {int(w.sum())}")
    print(f"  weight min/mean/max : {w.min()} / {w.mean():.1f} / {w.max()}")
    print(f"  matrix rows         : {len(walking)}")
    print(f"  walking time (min)  : min {t.min():.1f}, mean {t.mean():.1f}, "
          f"max {t.max():.1f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mode", choices=["synthetic"], default="synthetic",
                        help="data source (only 'synthetic' is implemented)")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    summarize(*prepare_synthetic(seed=args.seed, out_dir=args.out))


if __name__ == "__main__":
    main()