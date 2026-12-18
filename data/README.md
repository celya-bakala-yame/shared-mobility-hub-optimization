# Data — Team 2 (Choosing shared-mobility pickup hubs)

Owner: P2 (Data engineering and dataset preparation)

## 1. Final dataset

Files in `data/processed/` (generated, never edited by hand):

| File | Content | Size |
|---|---|---|
| `candidate_hubs.csv` | `hub_id, latitude, longitude` + `id_lieu, nom_lieu, type` (BNLC traceability) | 10 rows (H01–H10) |
| `demand_points.csv` | `demand_id, latitude, longitude, weight` | 60 rows (D001–D060) |
| `walking_time_matrix.csv` | `demand_id, hub_id, walking_time_min` (long format) | 600 rows (60 × 10) |

Raw input kept in `data/raw/bnlc_gif_sur_yvette.csv`: the 32 BNLC records of
Gif-sur-Yvette (INSEE 91272), copied unchanged from the national file.

Regenerate and validate with:

    python -m src.prepare_data --mode bnlc --seed 42

To rebuild from the full national BNLC file:

    python -m src.prepare_data --mode bnlc --seed 42 --bnlc path/to/bnlc.csv

Both commands give byte-identical files. The fully synthetic fallback
(option C) is still available with `--mode synthetic`.

## 2. Sources and decision (D01, D02)

| Source | Use in the brief | Verdict |
|---|---|---|
| **BNLC – Base nationale des lieux de covoiturage** (data.gouv.fr / transport.data.gouv.fr), consolidated CSV, 14,348 records, downloaded 18/12/2026 | Candidate pickup sites | **Used** for the 10 candidate hubs |
| INSEE – mobilités scolaires (residence → place of study) | Demand pattern | Not used: flows are given per municipality, too coarse to compute walking times inside one town |
| Campus survey | Demand origins | Not available to the team |

**Decision: option B — real candidate sites (BNLC) + synthetic demand.**

**Choice of the area.** Near ESIEE (Cité Descartes) the BNLC contains only one
site within 10 km, so ten candidate hubs reachable on foot cannot be found
there. We therefore looked for the Île-de-France area with the densest set of
BNLC pickup points: **Gif-sur-Yvette (91)**, next to the Paris-Saclay campus,
with 32 records (mostly "Auto-stop" stops of the local network plus one park
and ride).

## 3. Processing

### Candidate hubs (real, D03)

1. Keep the records with `insee == "91272"` (32 records).
2. Parse coordinates (`Ylat` = latitude, `Xlong` = longitude, WGS84); drop
   missing or invalid values and exact duplicates.
3. Merge stops closer than 50 m: the BNLC lists the two sides of the same
   street as separate stops ("RER Gif 1" / "RER Gif 2"). 23 distinct sites
   remain.
4. Select 10 well-spread sites with a deterministic farthest-point rule:
   start from the RER Gif station, then repeatedly add the site farthest from
   those already chosen.

| hub_id | BNLC id | Name | Type |
|---|---|---|---|
| H01 | 91272-6738 | Joliot Curie 2 | Auto-stop |
| H02 | 91272-6744 | Feuillarde | Auto-stop |
| H03 | 91272-6748 | Prés mouchards 2 | Auto-stop |
| H04 | 91272-6751 | Pommeraie | Auto-stop |
| H05 | 91272-6752 | Belleville 2 | Auto-stop |
| H06 | 91272-6753 | Quinconces | Auto-stop |
| H07 | 91272-6754 | Pré-Lambesc 2 | Auto-stop |
| H08 | 91272-6758 | Gruerie | Auto-stop |
| H09 | 91272-6759 | Fernand Léger | Auto-stop |
| H10 | 91272-6764 | RER Gif 2 | Auto-stop |

### Demand points (synthetic, D04)

All random draws use `numpy.random.default_rng(42)`.

- Study area: bounding box of the 23 BNLC sites + 300 m margin (≈ 5.6 km ×
  4.0 km).
- 48 points in 4 residential clusters (12 each), normally distributed
  (standard deviation 300 m) around 4 BNLC stops that were **not** selected as
  candidates (these stops are located in residential streets); weight drawn
  uniformly in {10, …, 40} commuters.
- 12 isolated points uniformly spread over the area; weight in {3, …, 15}.
- **These points are fictional**: they do not represent real residents.

### Walking times (D05)

    t_ij = haversine(i, j) × 1.3 / (5 km/h)      [minutes]

## 4. Assumptions

| Parameter | Value | Justification |
|---|---|---|
| Walking speed | 5 km/h (83.3 m/min) | Usual average pedestrian speed used in transport planning |
| Detour factor | 1.3 | Street paths are longer than straight lines; values of 1.2–1.4 are commonly used for urban areas |
| Distance | Haversine (great-circle) | Exact for WGS84 coordinates |
| Weight | Integer number of commuters represented by a point | Required by the brief |
| Capacity | None | Required by the brief |

## 5. Summary statistics (seed 42)

| Indicator | Value |
|---|---|
| Candidate hubs | 10 real BNLC sites |
| Demand points | 60 (48 clustered, 12 isolated) |
| Total commuters (Σ w) | 1,319 (1,221 clustered, 98 isolated) |
| Weight min / mean / max | 3 / 22.0 / 39 |
| Walking time min / median / mean / max | 1.8 / 27.0 / 30.4 / 89.5 min |
| Walking time to the closest of the 10 sites | mean 8.7 min, max 30.8 min |

## 6. Validation (D07)

`validate_dataset(data_dir, strict=True)` calls `load_data` (P1), which checks
columns, missing values, duplicates, coordinates, positive integer weights,
IDs H01–H10 and a complete finite non-negative matrix, and then checks the
project scope: exactly 10 hubs, 30–100 demand points, IDs D001… without gaps.
Tests in `tests/test_prepare_data.py`: validity (BNLC and synthetic modes),
hubs are real BNLC records, reproducibility, strict-mode rejection.

## 7. Limitations

- Only the hubs are real; demand is synthetic, so results illustrate the
  method rather than an actual deployment in Gif-sur-Yvette.
- The study area is Gif-sur-Yvette, not the ESIEE campus, because of BNLC
  coverage.
- BNLC records of this area were last updated in 2019; some stops may have
  changed.
- Straight-line distance × constant detour ignores the actual street network,
  the Yvette valley slope and barriers (railway, RN118).