# Technical Interface Specification

ESIEE Paris - E4 DSIA
Optimization for Intelligent Systems - Team 2

## 1. Problem Definition

Select exactly 3 hubs among 10 candidate locations.

Minimize the total weighted walking time of commuters.

Each demand point is assigned to its nearest selected
hub in terms of walking time.

Hub capacities are unlimited.

The genetic algorithm is the main optimization method.
Exact enumeration is used as a validation baseline.

## 2. General Data Conventions

- File format: CSV
- Encoding: UTF-8
- Separator: comma
- Decimal separator: dot
- Column headers: mandatory
- Coordinates: WGS84 (latitude, longitude)
- Walking time unit: minutes
- Objective unit: person-minutes
- Hub IDs: H01 to H10
- Demand IDs: D001, D002, etc.
- Missing values: not allowed
- Duplicate identifiers: not allowed

Final datasets are stored in data/processed/.

Development fixtures are stored in tests/fixtures/.
Fixtures must never be reported as final project data.

## 3. Input Files

### candidate_hubs.csv

Required columns:

| Column | Type |
|---|---|
| hub_id | string |
| latitude | float |
| longitude | float |

Exactly 10 unique candidate hubs.

### demand_points.csv

Required columns:

| Column | Type |
|---|---|
| demand_id | string |
| latitude | float |
| longitude | float |
| weight | positive integer |

The final dataset must contain 30 to 100 demand points.

Test fixtures may contain fewer demand points.

The weight represents the number of commuters.

### walking_time_matrix.csv

Required columns:

| Column | Type |
|---|---|
| demand_id | string |
| hub_id | string |
| walking_time_min | non-negative float |

Long format: one row per demand-hub pair.

For n demand points and 10 hubs, exactly n * 10 rows.

All walking times must be finite and non-negative.

Every possible demand-hub pair must be present
exactly once.

## 4. Shared Python Data Structure

ProblemData contains:

- hub_ids: list of hub IDs, sorted alphabetically
- demand_ids: list of demand IDs, sorted alphabetically
- weights: NumPy array of shape (n,)
- times: NumPy array of shape (n, m)
- hubs: pandas DataFrame with hub coordinates
- demands: pandas DataFrame with demand coordinates

n = number of demand points.
m = number of candidate hubs.

Rows of times correspond to demand_ids.
Columns of times correspond to hub_ids.

All arrays must follow the same ordering.

## 5. Shared Evaluation Module

File: src/evaluation.py

Owner: P1

### load_data(data_dir)

Input:
- data_dir: str or Path

Output:
- ProblemData

Loads and validates the three input CSV files.

Raises ValueError for invalid data.

### cost_from_indices(indices, data)

Input:
- indices: iterable of 3 distinct integer hub indices
- data: ProblemData

Output:
- float

Hub indices use zero-based indexing.

Computes the total weighted walking time.

This is the single reference implementation
of the objective function.

### evaluate_fitness(hubs, data)

Input:
- hubs: iterable of 3 distinct hub IDs
- data: ProblemData

Output:
- float

Converts hub IDs to indices and calls
cost_from_indices.

Lower fitness is better.

### compute_assignments(hubs, data)

Input:
- hubs: iterable of 3 distinct hub IDs
- data: ProblemData

Output:
- pandas DataFrame

Required output columns:

- demand_id
- hub_id
- weight
- walking_time_min
- weighted_walking_time

Each demand point must be assigned exactly once.

In case of equal walking times, select the hub
with the smallest hub ID.

The sum of weighted_walking_time must equal
the fitness, within floating-point tolerance.

## 6. Exact Reference Solution

File: src/exact_baseline.py

Owner: P1

### solve_exact(data, n_hubs=3)

Output: dictionary containing:

- selected_hubs: list of hub IDs
- cost: float
- n_combinations: integer
- runtime_s: float

The function evaluates all possible combinations.

For 10 candidate hubs and 3 selected hubs,
120 combinations must be evaluated.

Uses the shared objective function.

## 7. Genetic Algorithm

File: src/genetic_algorithm.py

Owner: P3

### run_genetic_algorithm(data, config, seed)

Input:
- data: ProblemData
- config: dictionary
- seed: integer

Output: dictionary containing:

- selected_hubs: list of hub IDs
- cost: float
- history: list of dictionaries
- n_evaluations: integer
- n_unique_solutions: integer
- runtime_s: float

Chromosomes contain exactly 3 distinct hub indices.

All chromosomes must remain feasible after
initialization, crossover and mutation.

The GA must use cost_from_indices from evaluation.py.

The final selected_hubs field must contain hub IDs,
not numerical indices.

History records contain:

- generation
- best_fitness
- mean_fitness

Generation 0 must be included.

Best fitness records the best solution found so far.

Configuration is stored in configs/config.json.

## 8. Data Preparation

File: src/prepare_data.py

Owner: P2

### validate_dataset(data_dir, strict=True)

Output: None

Raises ValueError if validation fails.

When strict=True:
- Exactly 10 candidate hubs
- Between 30 and 100 demand points
- Valid weights and walking times
- Complete walking-time matrix

The pipeline must export the three input CSV files
to data/processed/.

Sources and assumptions must be documented
in data/README.md.

## 9. Metrics and Visualization

Owner: P4

### compute_metrics(ga, exact, data, seed, t)

File: src/evaluation.py

Output: dictionary compatible with metrics.json.

The existing P1 evaluation functions must remain
unchanged unless an interface update is agreed.

Raise an error if the GA cost is lower than the
exact cost beyond numerical tolerance.

Use null for the relative gap when the exact cost
is zero.

### plot_solution(data, hubs, assignments, out,
                  show_assignments)

File: src/visualization.py

Output: Path to the generated figure.

### plot_convergence(history, out, exact_cost=None)

File: src/visualization.py

Output: Path to the generated figure.

Additional visualization functions may be created
by P4.

## 10. Output Files

All generated metrics are stored in results/metrics/.

### selected_hubs.csv

- hub_id

Exactly 3 unique hub IDs.

### assignments.csv

- demand_id
- hub_id
- weight
- walking_time_min
- weighted_walking_time

### convergence.csv

- generation
- best_fitness
- mean_fitness

### seed_stability.csv

- seed
- best_fitness
- gap_percent
- generation_of_best

### metrics.json

Required keys:

- selected_hubs
- total_weighted_walking_time
- average_weighted_walking_time
- exact_optimal_cost
- relative_optimality_gap_percent
- random_seed
- execution_time_seconds

Average weighted walking time equals total weighted
walking time divided by total demand weight.

All generated figures are stored in results/figures/.

## 11. Main Program

File: main.py

Owner: P4

Responsibilities:

1. Load configuration and data.
2. Run the genetic algorithm.
3. Compute the exact reference solution.
4. Compute assignments and metrics.
5. Export results.
6. Generate figures.

Planned command-line options:

- --data
- --config
- --out

## 12. Collaboration Rules

P1: modeling, setup, shared evaluation and exact baseline.
P2: data preparation and validation.
P3: genetic algorithm and optimization.
P4: metrics, visualization, integration and delivery.

Each member works on their assigned feature branch.

Changes to shared interfaces must be communicated
to the team before implementation.

All contributions are integrated through pull requests.

