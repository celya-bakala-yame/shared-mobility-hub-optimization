"""Exact reference solver for hub location optimization."""

from itertools import combinations
from time import perf_counter

from src.evaluation import cost_from_indices


def solve_exact(data, n_hubs=3):
    """Find the optimal hub combination by exhaustive enumeration."""

    if n_hubs != 3:
        raise ValueError("Exactly three hubs are required.")

    start_time = perf_counter()

    best_cost = float("inf")
    best_indices = None
    n_combinations = 0

    # Enumerate all possible combinations of three hubs.
    for indices in combinations(
        range(len(data.hub_ids)), n_hubs
    ):

        cost = cost_from_indices(indices, data)
        n_combinations += 1

        # Keep the best solution found so far.
        if cost < best_cost:
            best_cost = cost
            best_indices = indices

    selected_hubs = [
        data.hub_ids[i]
        for i in best_indices
    ]

    runtime = perf_counter() - start_time

    return {
        "selected_hubs": selected_hubs,
        "cost": best_cost,
        "n_combinations": n_combinations,
        "runtime_s": runtime
    }
