"""Tests for the genetic algorithm."""

import numpy as np
import pytest

from pathlib import Path

from src.evaluation import load_data, evaluate_fitness
from src.genetic_algorithm import (
    crossover,
    evaluate_chromosome,
    is_feasible,
    initialize_population,
    mutate,
    tournament_selection
)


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


def test_chromosome_fitness():
    data = load_data(Path(__file__).parent / "fixtures")
    cache = {}
    chromosome = (0, 1, 2)

    fitness = evaluate_chromosome(chromosome, data, cache)

    assert fitness == pytest.approx(
        evaluate_fitness(["H01", "H02", "H03"], data)
    )
    assert cache[chromosome] == fitness

    assert evaluate_chromosome(chromosome, data, cache) == fitness
    assert len(cache) == 1


def test_tournament_selection():
    rng = np.random.default_rng(42)

    population = [(0, 1, 2), (3, 4, 5), (6, 7, 8)]
    fitness_values = [90, 150, 120]

    winner = tournament_selection(population, fitness_values, 3, rng)

    assert winner == (0, 1, 2)


def test_crossover():
    rng = np.random.default_rng(42)

    parent1 = (0, 1, 2)
    parent2 = (1, 3, 4)

    for _ in range(1000):
        child = crossover(parent1, parent2, rng)

        assert is_feasible(child)
        assert 1 in child
        assert set(child).issubset(set(parent1) | set(parent2))


def test_crossover_identical_parents():
    rng = np.random.default_rng(42)
    parent = (0, 1, 2)

    assert crossover(parent, parent, rng) == parent


def test_mutation():
    rng = np.random.default_rng(42)
    chromosome = (0, 1, 2)

    for _ in range(1000):
        child = mutate(chromosome, 10, rng)

        assert is_feasible(child)
        assert len(set(chromosome) & set(child)) == 2
