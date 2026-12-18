# Data — Team 2 (Choosing shared-mobility pickup hubs)

Owner: P2 (Data engineering and dataset preparation)

## 1. Final dataset

Files in `data/processed/` (generated, never edited by hand):

| File | Content | Size |
|---|---|---|
| `candidate_hubs.csv` | `hub_id, latitude, longitude` | 10 rows (H01–H10) |
| `demand_points.csv` | `demand_id, latitude, longitude, weight` | 60 rows (D001–D060) |
| `walking_time_matrix.csv` | `demand_id, hub_id, walking_time_min` (long format) | 600 rows (60 × 10) |

Regenerate and validate with:

    python -m src.prepare_data --mode synthetic --seed 42

Running the command twice gives byte-identical files (fixed seed).

## 2. Sources considered (D01) and decision (D02)

| Source | Use in the brief | Verdict |
|---|---|---|
| BNLC – Base nationale des lieux de covoiturage (transport.data.gouv.fr) | Candidate pickup sites | Not used: not prepared before the D02 deadline (Tue. 12:00) |
| INSEE – mobilités scolaires (residence → place of study) | Demand pattern | Not used: municipality-level flows, too coarse for walking times on a 3 km area |
| Campus survey | Demand origins | Not available to the team |

**Decision: option C — fully synthetic dataset**, as allowed by the project brief
("you may generate a suitable synthetic dataset"). The project-brief bonus for
the proposed data is therefore not claimed.

The synthetic instance is placed on an illustrative 3 km × 3 km area centred on
Cité Descartes (48.8396 N, 2.5876 E) so that coordinates are plausible WGS84
values. **No point corresponds to a real address, carpool site or survey
respondent**; the data must not be presented as real.

## 3. Generation method

All random draws use `numpy.random.default_rng(seed)` with `seed = 42`.

- **Candidate hubs (D03)**: 10 sites on a 3-4-3 layout covering the area, each
  shifted by a uniform random offset of ±200 m (east and north).
- **Demand points (D04)**: 60 points.
  - 48 points in 4 residential clusters (12 per cluster), normally distributed
    around each cluster centre with a standard deviation of 300 m; weight
    drawn uniformly in {10, …, 40} commuters.
  - 12 isolated points uniformly spread over the area; weight in {3, …, 15}.
  - Points are clipped to the study area.
- **Walking times (D05)**:

      t_ij = haversine(i, j) × 1.3 / (5 km/h)      [minutes]

## 4. Assumptions

| Parameter | Value | Justification |
|---|---|---|
| Walking speed | 5 km/h (83.3 m/min) | Usual average pedestrian speed used in transport planning |
| Detour factor | 1.3 | Street paths are longer than straight lines; values of 1.2–1.4 are commonly used for urban areas |
| Distance | Haversine (great-circle) | Exact for WGS84 coordinates; at this scale it equals the Euclidean distance |
| Weight | Integer number of commuters represented by a point | Required by the brief |
| Capacity | None | Required by the brief |

## 5. Summary statistics (seed 42)

| Indicator | Value |
|---|---|
| Candidate hubs | 10 |
| Demand points | 60 (48 clustered, 12 isolated) |
| Total commuters (Σ w) | 1 296 (1 176 clustered, 120 isolated) |
| Weight min / mean / max | 5 / 21.6 / 40 |
| Walking time min / median / mean / max | 0.3 / 23.2 / 22.6 / 47.5 min |
| Walking time to the closest of the 10 sites | mean 5.1 min, max 9.1 min |

## 6. Validation (D07)

`validate_dataset(data_dir, strict=True)` calls `load_data` (P1), which checks
columns, missing values, duplicates, coordinates, positive integer weights,
IDs H01–H10 and a complete finite non-negative matrix, and then checks the
project scope: exactly 10 hubs, 30–100 demand points, IDs D001… without gaps.
Tests: `tests/test_prepare_data.py` (validity, reproducibility, strict-mode
rejection).

## 7. Limitations

- Synthetic data: results illustrate the method, not a real deployment.
- Straight-line distance × constant detour ignores the actual street network,
  barriers (railway, A4 motorway) and slopes.
- Demand is static (one representative period) and weights are uniform random
  draws, not survey-based.
- Candidate sites are chosen for good coverage, not from real availability.