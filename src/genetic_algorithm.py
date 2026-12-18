"""Genetic algorithm for hub location optimization."""

from time import perf_counter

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


def run_genetic_algorithm(data, config, seed):
    """Run the genetic algorithm and return optimization results."""
    start_time = perf_counter()
    rng = np.random.default_rng(seed)

    n_candidates = len(data.hub_ids)
    population_size = config["population_size"]
    n_generations = config["n_generations"]
    crossover_probability = config["crossover_probability"]
    mutation_probability = config["mutation_probability"]
    tournament_size = config["tournament_size"]
    elite_size = config["elite_size"]

    # Validate the configuration
    if config["n_hubs"] != 3:
        raise ValueError("Exactly three hubs are required.")
    
    if population_size < 2 or n_generations < 0:
        raise ValueError("Invalid population size or generation count.")
    
    if not 1 <= elite_size < population_size:
        raise ValueError("Invalid elite size.")
    
    if not 1 <= tournament_size <= population_size:
        raise ValueError("Invalid tournament size.")
    
    if not 0 <= crossover_probability <= 1:
        raise ValueError("Invalid crossover probability.")
    
    if not 0 <= mutation_probability <= 1:
        raise ValueError("Invalid mutation probability.")
    
    # Initialize the algorithm
    population = initialize_population(population_size, n_candidates, rng)

    cache = {}
    history = []
    n_evaluations = 0

    best_chromosome = None
    best_cost = float('inf')

    for generation in range(n_generations + 1):

        # Evaluate the current population
        fitness_values = [
            evaluate_chromosome(c, data, cache)
            for c in population
        ]

        n_evaluations += len(population)

        # Rank individuals by fitness
        ranked_indices = sorted(
            range(len(population)),
            key = lambda i: fitness_values[i]
        )

        best_index = ranked_indices[0]

        if fitness_values[best_index] < best_cost:
            best_cost = fitness_values[best_index]
            best_chromosome = population[best_index]
        
        # Record convergence history
        history.append({
            "generation": generation,
            "best_fitness": best_cost,
            "mean_fitness": float(np.mean(fitness_values))
        })

        if generation == n_generations:
            break

        # Preserve the best individuals (elitism)
        new_population = [
            population[i]
            for i in ranked_indices[:elite_size]
        ]

        # Generate the remaining individuals
        while len(new_population) < population_size:
            parent1 = tournament_selection(
                population, fitness_values, tournament_size, rng
            )

            parent2 = tournament_selection(
                population, fitness_values, tournament_size, rng
            )

            child = parent1

            if rng.random() < crossover_probability:
                child = crossover(parent1, parent2, rng)
            
            if rng.random() < mutation_probability:
                child = mutate(child, n_candidates, rng)
            
            new_population.append(child)
        
        population = new_population

    return {
        "selected_hubs": [
            data.hub_ids[i] for i in best_chromosome
        ],
        "cost": best_cost,
        "history": history,
        "n_evaluations": n_evaluations,
        "n_unique_solutions": len(cache),
        "runtime_s": perf_counter() - start_time
    }
