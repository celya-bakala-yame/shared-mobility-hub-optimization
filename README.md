# Shared Mobility Hub Optimization

Choosing 3 shared-mobility pickup hubs among 10 candidate sites with a
genetic algorithm.

ESIEE Paris - E4 - Optimization for Intelligent Systems - Team 2

## Problem

Select exactly 3 hubs among 10 candidate locations in order to minimize the
total walking time of commuters, weighted by the number of commuters at each
demand point. Each demand point is assigned to its nearest selected hub, and
hubs have no capacity limit (uncapacitated p-median problem, p = 3).

- Main method: genetic algorithm.
- Validation: exact enumeration of the 120 possible combinations.
- Data: 10 real BNLC pickup sites (Gif-sur-Yvette) and 60 synthetic demand points (see `data/README.md`).

## Installation

Python 3.13 is the reference version.

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

On Windows PowerShell, activate the environment with:

    .venv\Scripts\Activate.ps1

## Reproduce the results

    python main.py

This single command runs the genetic algorithm and the exact method, then
writes all metrics and figures to `results/`. Random seeds are fixed in
`configs/config.json`, so the solutions are identical from one run to the
next. Only the execution time changes.

| Option | Default | Meaning |
|---|---|---|
| `--data` | `data/processed` | folder containing the three input CSV files |
| `--config` | `configs/config.json` | genetic algorithm parameters and seeds |
| `--out` | `results` | output folder |

The dataset is already included. To generate it again:

    python -m src.prepare_data --mode bnlc --seed 42

## Outputs

| File in `results/metrics/` | Content |
|---|---|
| `metrics.json` | selected hubs, total and average cost, gap to the optimum |
| `selected_hubs.csv` | the 3 selected hubs |
| `assignments.csv` | hub assigned to each demand point |
| `convergence.csv` | best and mean fitness at each generation |
| `seed_stability.csv` | results for 5 other random seeds |
| `ga_configuration_comparison.csv` | comparison of 4 parameter settings (see below) |

| File in `results/figures/` | Content |
|---|---|
| `candidate_sites.png` | candidate hubs and demand points |
| `optimized_hubs.png` | selected hubs |
| `demand_assignments.png` | demand points assigned to each hub |
| `convergence.png` | convergence of the genetic algorithm |
| `algorithm_comparison.png` | genetic algorithm compared with the exact optimum |

The comparison of parameter settings is produced separately:

    python -m src.ga_experiments

## Tests

    python -m pytest

## Project structure

    main.py                    single entry point
    configs/config.json        parameters and seeds
    data/processed/            final dataset
    src/prepare_data.py        data generation and validation
    src/evaluation.py          data loading, objective function, metrics
    src/genetic_algorithm.py   genetic algorithm
    src/ga_experiments.py      comparison of parameter settings
    src/exact_baseline.py      exact enumeration
    src/visualization.py       figures
    tests/                     automated tests and test fixtures
    docs/interfaces.md         technical conventions
    results/                   metrics and figures
    report/                    final report (PDF)

## Team

| Member | Responsibility |
|---|---|
| Célya Bakala-Yame | Mathematical modeling, setup and exact method |
| Zelal Sahin | Data preparation |
| Ayan Sarkar | Genetic algorithm |
| Lilou Parrin | Results, figures, integration and delivery |
