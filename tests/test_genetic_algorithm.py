"""Tests for the genetic algorithm."""

import numpy as np
import pytest

from src.genetic_algorithm import is_feasible, initialize_population


@pytest.mark.parametrize("chromosome", [
    (0, 1, 2),
    (3, 5, 9)
])
def test_feasible_chromosome(chromosome):
    assert is_feasible(chromosome)


@pytest.mark.parametrize("chromosome", [
    (0, 1),
    (0, 1, 2, 3),
    (0, 0, 2),
    (-1, 1, 2),
    (0, 1, 10),
    (0.5, 1, 2)
])
def test_infeasible_chromosome(chromosome):
    assert not is_feasible(chromosome)


def test_initialize_population():
    rng = np.random.default_rng(42)
    population = initialize_population(20, 10, rng)

    assert len(population) == 20
    assert all(is_feasible(c) for c in population)
    assert all(c == tuple(sorted(c)) for c in population)


def test_population_reproducibility():
    rng1 = np.random.default_rng(42)
    rng2 = np.random.default_rng(42)

    assert (initialize_population(20, 20, rng1) == initialize_population(20, 20, rng2))
