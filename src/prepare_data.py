"""Data preparation pipeline for the hub location project (P2).

Generates the three input files required by docs/interfaces.md:

    data/processed/candidate_hubs.csv
    data/processed/demand_points.csv
    data/processed/walking_time_matrix.csv

Data decision (D02): option B.
    - Candidate hubs: REAL pickup locations from the national carpool-location
      database (BNLC, data.gouv.fr), municipality of Gif-sur-Yvette (INSEE
      91272), the BNLC area with the densest set of pickup points in
      Ile-de-France (campus Paris-Saclay area).
    - Demand points: SYNTHETIC (INSEE flows are only given per municipality,
      too coarse for walking times inside one town).

Usage:
    python -m src.prepare_data --mode bnlc --seed 42        (final dataset)
    python -m src.prepare_data --mode synthetic --seed 42   (fallback, option C)

The BNLC extract used is stored in data/raw/bnlc_gif_sur_yvette.csv. To rebuild
it from the full national file, pass --bnlc path/to/bnlc.csv.
"""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.evaluation import load_data


# ---------------------------------------------------------------------------
# Assumptions (documented in data/README.md and in report section 3)
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "data" / "processed"
DEFAULT_BNLC = ROOT / "data" / "raw" / "bnlc_gif_sur_yvette.csv"

BNLC_INSEE = "91272"          # Gif-sur-Yvette
BNLC_START_SITE = "RER Gif"    # first selected site (central RER station)
DEDUP_RADIUS_M = 50.0         # BNLC "1"/"2" stops face each other: merge them
DEMAND_MARGIN_M = 300.0       # demand area = sites' bounding box + margin

N_HUBS = 10
N_CLUSTERS = 4                # residential clusters
POINTS_PER_CLUSTER = 12
N_SCATTERED = 12              # isolated demand points
CLUSTER_SPREAD_M = 300.0      # std. dev. of points around a cluster centre
CLUSTER_WEIGHT = (10, 40)     # commuters per clustered point (inclusive)
SCATTERED_WEIGHT = (3, 15)    # commuters per isolated point (inclusive)

WALK_SPEED_KMH = 5.0          # average walking speed
DETOUR_FACTOR = 1.3           # street distance / straight-line distance
EARTH_RADIUS_M = 6_371_000.0

MIN_DEMAND, MAX_DEMAND = 30, 100

# Synthetic fallback (option C): 3 km x 3 km around Cite Descartes
SYNTH_CENTER = (48.8396, 2.5876)
SYNTH_HALF_SIDE_M = 1500.0
SYNTH_HUB_JITTER_M = 200.0


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def to_metres(lat, lon, center):
    """WGS84 -> local east/north coordinates (m) around center."""

    lat0, lon0 = center
    x = np.radians(np.asarray(lon) - lon0) * EARTH_RADIUS_M * np.cos(np.radians(lat0))
    y = np.radians(np.asarray(lat) - lat0) * EARTH_RADIUS_M
    return x, y


def to_latlon(x_m, y_m, center):
    """Local east/north coordinates (m) around center -> WGS84."""

    lat0, lon0 = center
    lat = lat0 + np.degrees(np.asarray(y_m) / EARTH_RADIUS_M)
    lon = lon0 + np.degrees(
        np.asarray(x_m) / (EARTH_RADIUS_M * np.cos(np.radians(lat0)))
    )
    return lat, lon


def haversine_m(lat1, lon1, lat2, lon2):
    """Great-circle distance in metres (vectorised, broadcasting)."""

    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (np.sin((lat2 - lat1) / 2) ** 2
         + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2)
    return 2 * EARTH_RADIUS_M * np.arcsin(np.sqrt(a))


# ---------------------------------------------------------------------------
# Candidate hubs from the BNLC (real data)
# ---------------------------------------------------------------------------

def load_bnlc_sites(path, insee=BNLC_INSEE):
    """Read the BNLC file and return the cleaned sites of one municipality.

    Cleaning: keep the municipality, parse coordinates (Xlong = longitude,
    Ylat = latitude), drop missing/invalid coordinates and exact duplicates,
    then merge stops closer than DEDUP_RADIUS_M (the BNLC lists the two
    sides of the same street as "... 1" and "... 2").
    """

    raw = pd.read_csv(path, dtype=str)
    sites = raw[raw["insee"] == insee].copy()
    sites["latitude"] = pd.to_numeric(sites["Ylat"], errors="coerce")
    sites["longitude"] = pd.to_numeric(sites["Xlong"], errors="coerce")
    sites = sites.dropna(subset=["latitude", "longitude"])
    sites = sites[sites["latitude"].between(-90, 90)
                  & sites["longitude"].between(-180, 180)]
    sites = sites.drop_duplicates(subset=["latitude", "longitude"])
    sites = sites.sort_values("id_lieu").reset_index(drop=True)

    kept = []
    for i, row in sites.iterrows():
        if all(haversine_m(row["latitude"], row["longitude"],
                           sites.at[k, "latitude"], sites.at[k, "longitude"])
               > DEDUP_RADIUS_M for k in kept):
            kept.append(i)

    return sites.loc[kept, ["id_lieu", "nom_lieu", "type", "latitude",
                            "longitude"]].reset_index(drop=True)


def select_spread_sites(sites, k=N_HUBS, start=BNLC_START_SITE):
    """Pick k well-spread candidate sites (deterministic farthest-point rule).

    Start from the central RER station, then repeatedly add the site whose
    distance to the already selected sites is the largest.
    """

    if len(sites) < k:
        raise ValueError(f"Only {len(sites)} BNLC sites, {k} needed.")

    lat, lon = sites["latitude"].to_numpy(), sites["longitude"].to_numpy()
    dist = haversine_m(lat[:, None], lon[:, None], lat[None, :], lon[None, :])

    matches = sites.index[sites["nom_lieu"].str.startswith(start)].tolist()
    chosen = [matches[0] if matches else 0]
    while len(chosen) < k:
        nearest = dist[:, chosen].min(axis=1)
        nearest[chosen] = -1
        chosen.append(int(nearest.argmax()))

    selected = sites.loc[sorted(chosen)].reset_index(drop=True)
    selected.insert(0, "hub_id", [f"H{j:02d}" for j in range(1, k + 1)])
    return selected


# ---------------------------------------------------------------------------
# Synthetic demand points
# ---------------------------------------------------------------------------

def generate_demand_points(rng, center, x_range, y_range, cluster_centres):
    """60 weighted demand points: 4 clusters + 12 scattered points.

    Coordinates are generated in metres around `center`, clipped to the
    rectangle x_range x y_range, then converted to WGS84.
    """

    xy, weights = [], []
    for c in cluster_centres:
        xy.append(rng.normal(c, CLUSTER_SPREAD_M, size=(POINTS_PER_CLUSTER, 2)))
        weights.append(rng.integers(CLUSTER_WEIGHT[0], CLUSTER_WEIGHT[1] + 1,
                                    size=POINTS_PER_CLUSTER))

    xy.append(np.column_stack([rng.uniform(*x_range, N_SCATTERED),
                               rng.uniform(*y_range, N_SCATTERED)]))
    weights.append(rng.integers(SCATTERED_WEIGHT[0], SCATTERED_WEIGHT[1] + 1,
                                size=N_SCATTERED))

    xy = np.vstack(xy)
    xy[:, 0] = np.clip(xy[:, 0], *x_range)
    xy[:, 1] = np.clip(xy[:, 1], *y_range)
    lat, lon = to_latlon(xy[:, 0], xy[:, 1], center)

    return pd.DataFrame({
        "demand_id": [f"D{i:03d}" for i in range(1, len(xy) + 1)],
        "latitude": np.round(lat, 6),
        "longitude": np.round(lon, 6),
        "weight": np.concatenate(weights).astype(int),
    })


def compute_walking_times(hubs, demands):
    """Long-format walking-time matrix (minutes).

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
# Datasets
# ---------------------------------------------------------------------------

def build_bnlc_dataset(rng, bnlc_path=DEFAULT_BNLC):
    """Option B: real BNLC hubs + synthetic demand around them."""

    all_sites = load_bnlc_sites(bnlc_path)
    selected = select_spread_sites(all_sites)

    center = (all_sites["latitude"].mean(), all_sites["longitude"].mean())
    x, y = to_metres(all_sites["latitude"], all_sites["longitude"], center)
    x_range = (x.min() - DEMAND_MARGIN_M, x.max() + DEMAND_MARGIN_M)
    y_range = (y.min() - DEMAND_MARGIN_M, y.max() + DEMAND_MARGIN_M)

    # Residential clusters are centred on 4 BNLC stops that were NOT
    # selected as candidates (stops are located in residential streets).
    others = np.flatnonzero(~all_sites["id_lieu"].isin(selected["id_lieu"]))
    centre_idx = rng.choice(others, size=N_CLUSTERS, replace=False)
    centres = np.column_stack([x[centre_idx], y[centre_idx]])

    demands = generate_demand_points(rng, center, x_range, y_range, centres)
    hubs = selected[["hub_id", "latitude", "longitude", "id_lieu",
                     "nom_lieu", "type"]].copy()
    hubs["latitude"] = hubs["latitude"].round(6)
    hubs["longitude"] = hubs["longitude"].round(6)
    return hubs, demands


def build_synthetic_dataset(rng):
    """Option C (fallback): fully synthetic hubs and demand."""

    layout = np.array([(-900, 900), (0, 1000), (900, 900),
                       (-1100, 0), (-350, 100), (350, -100), (1100, 0),
                       (-900, -900), (0, -1000), (900, -900)], dtype=float)
    xy = layout + rng.uniform(-SYNTH_HUB_JITTER_M, SYNTH_HUB_JITTER_M,
                              size=layout.shape)
    lat, lon = to_latlon(xy[:, 0], xy[:, 1], SYNTH_CENTER)
    hubs = pd.DataFrame({
        "hub_id": [f"H{j:02d}" for j in range(1, N_HUBS + 1)],
        "latitude": np.round(lat, 6),
        "longitude": np.round(lon, 6),
    })
    side = (-SYNTH_HALF_SIDE_M, SYNTH_HALF_SIDE_M)
    centres = np.array([[-800, 700], [800, 800], [-700, -800], [900, -600]],
                       dtype=float)
    demands = generate_demand_points(rng, SYNTH_CENTER, side, side, centres)
    return hubs, demands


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

def prepare(mode="bnlc", seed=42, out_dir=DEFAULT_OUT, bnlc_path=DEFAULT_BNLC):
    """Build, export and validate the dataset."""

    rng = np.random.default_rng(seed)
    if mode == "bnlc":
        hubs, demands = build_bnlc_dataset(rng, bnlc_path)
    elif mode == "synthetic":
        hubs, demands = build_synthetic_dataset(rng)
    else:
        raise ValueError(f"Unknown mode: {mode}")

    walking = compute_walking_times(hubs, demands)

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    hubs.to_csv(out_dir / "candidate_hubs.csv", index=False)
    demands.to_csv(out_dir / "demand_points.csv", index=False)
    walking.to_csv(out_dir / "walking_time_matrix.csv", index=False)

    validate_dataset(out_dir, strict=True)
    return hubs, demands, walking


def prepare_synthetic(seed=42, out_dir=DEFAULT_OUT):
    """Kept for backward compatibility (option C)."""
    return prepare("synthetic", seed, out_dir)


def summarize(hubs, demands, walking):
    """Print the statistics reported in report section 3."""

    t = walking["walking_time_min"]
    w = demands["weight"]
    nearest = walking.groupby("demand_id")["walking_time_min"].min()
    print("Dataset OK")
    print(f"  candidate hubs      : {len(hubs)}")
    print(f"  demand points       : {len(demands)}")
    print(f"  commuters (sum w)   : {int(w.sum())}")
    print(f"  weight min/mean/max : {w.min()} / {w.mean():.1f} / {w.max()}")
    print(f"  matrix rows         : {len(walking)}")
    print(f"  walking time (min)  : min {t.min():.1f}, mean {t.mean():.1f}, "
          f"max {t.max():.1f}")
    print(f"  to closest site     : mean {nearest.mean():.1f}, "
          f"max {nearest.max():.1f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mode", choices=["bnlc", "synthetic"], default="bnlc")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--bnlc", type=Path, default=DEFAULT_BNLC,
                        help="BNLC CSV (national file or local extract)")
    args = parser.parse_args()

    summarize(*prepare(args.mode, args.seed, args.out, args.bnlc))


if __name__ == "__main__":
    main()