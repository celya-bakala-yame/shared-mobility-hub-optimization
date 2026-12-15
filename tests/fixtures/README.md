# Synthetic Test Dataset

## Purpose

This dataset is exclusively intended for development
and automated testing.

It must not be used as the final experimental dataset
in the scientific report.

## Characteristics

- 10 candidate hubs
- 12 demand points
- 3 demand clusters
- 120 walking-time records
- 30 commuters

Walking times are generated using Manhattan distance
on a synthetic grid, with one minute per grid unit.

Geographic coordinates are illustrative.

## Known Optimal Solution

- Selected hubs: H01, H02, H03
- Optimal cost: 90 person-minutes
- Average weighted walking time: 3 minutes

Each of the three demand clusters contributes
30 person-minutes to the objective function.

## Usage

This dataset allows the team to develop and validate
the shared evaluation module, exact reference solver,
genetic algorithm and visualization functions
independently of the final dataset.
