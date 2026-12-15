# Shared Mobility Hub Optimization

## Academic Context

- Institution: ESIEE Paris
- Program: E4 - Data Science and Artificial Intelligence
- Course: Optimization for Intelligent Systems
- Team: 2
- Project: Choosing shared-mobility pickup hubs
- Submission deadline: December 18, 2026

## Project Overview

This project aims to select three shared-mobility
pickup hubs among ten candidate locations.

The objective is to minimize the total walking time
weighted by the number of commuters at each demand point.

A genetic algorithm is used as the main optimization
method. An exact enumeration method will be implemented
as a reference to evaluate solution quality.

## Problem Constraints

- Exactly 10 candidate hubs.
- Exactly 3 selected hubs.
- Between 30 and 100 demand points.
- Each demand point is assigned to exactly one selected hub.
- No hub capacity constraints.

## Team Responsibilities

| Member | Responsibility |
|---|---|
| P1 - Celya | Mathematical modeling, setup and exact baseline |
| P2 | Data engineering and dataset preparation |
| P3 | Genetic algorithm and optimization |
| P4 | Results, visualization, integration and delivery |

## Project Structure

    data/
        raw/
        processed/
    src/
    tests/
        fixtures/
    configs/
    docs/
    report/
    results/
        figures/
        metrics/

## Installation

Python 3.13 is the reference environment for this project.

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt

For Windows PowerShell, activate the environment using:

    .venv\Scripts\Activate.ps1

## Testing

Once the test files are available, run:

    python -m pytest -v

## Collaboration

Each team member works on a dedicated feature branch.

- feature/modeling-setup
- feature/data-preparation
- feature/genetic-algorithm
- feature/results-integration

Contributions are integrated into main through pull requests.

Technical conventions will be documented in
docs/interfaces.md.

## Project Status

Project initialization completed.
Development in progress.

