"""Genetic algorithm for hub location optimization."""

from time import perf_counter

from matplotlib.colors import to_rgb
import numpy as np

from src.evaluation import cost_from_indices


def is_feasible(chromosome, n_candidates=10):
    """Check whether a chromosome represents a valid solution."""
    return (
        len(chromosome) == 3
        and all(
            isinstance(i, (int, np.integer))
            and not isinstance(i, (bool, np.bool_))
            and 0 <= i < n_candidates
            for i in chromosome
        )
        and len(set(chromosome)) == 3
    )


def initialize_population(population_size, n_candidates, rng):
    """Generate an initial population of feasible chromosomes."""
    population = []

    for _ in range(population_size):
        indices = rng.choice(n_candidates, size=3, replace=False)
        chromosome = tuple(sorted(indices.tolist()))
        population.append(chromosome)
    
    return population


def evaluate_chromosome(chromosome, data, cache):
    """Evaluate a chromosome usign cached fitness values."""
    if chromosome not in cache:
        cache[chromosome] = cost_from_indices(chromosome, data)
    
    return cache[chromosome]


def tournament_selection(population, fitness_values, tournament_size, rng):
    """Select a parent through tournament selection."""
    participants = rng.choice(
        len(population),
        size = tournament_size,
        replace = False
    )

    winner = min(participants, key=lambda i: fitness_values[i])

    return population[winner]


def crossover(parent1, parent2, rng):
    """Generate a feasible child using union-based crossover."""
    common= set(parent1) & set(parent2)
    remaining = set(parent1) | set(parent2)
    remaining -= common

    child = set(common)
    n_missing = 3 - len(child)

    if n_missing > 0:
        selected = rng.choice(
            sorted(remaining),
            size = n_missing,
            replace = False
        )
        child.update(selected.tolist())
    
    return tuple(sorted(child))


def mutate(chromosome, n_candidates, rng):
    """Replace one selected hub with an unselected hub."""
    child = list(chromosome)

    available = sorted(
        set(range(n_candidates)) - set(chromosome)
    )

    position = rng.integers(len(child))
    child[position] = int(rng.choice(available))

    return tuple(sorted(child))
