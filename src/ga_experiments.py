"""Experimental evaluation of the genetic algorithm."""

import json
from pathlib import Path

import pandas as pd

from src.evaluation import load_data
from src.exact_baseline import solve_exact
from src.genetic_algorithm import run_genetic_algorithm


def relative_gap(cost, exact_cost):
    if exact_cost > 0:
        return 100 * (cost - exact_cost) / exact_cost
    return None


def main():
    data = load_data("data/processed")
    config = json.loads(Path("configs/config.json").read_text())

    exact = solve_exact(data)
    exact_cost = exact["cost"]

    print("Exact solution:", exact["selected_hubs"])
    print("Exact cost:", exact_cost)

    # Reference configuration before optimization
    baseline = {**config, "mutation_probability": 0.2}

    configurations = {
        "default": baseline,
        "small_population": {
            **baseline,
            "population_size": 10
        },
        "fewer_generations": {
            **baseline,
            "n_generations": 20
        },
        "higher_mutation": {
            **baseline,
            "mutation_probability": 0.4
        }
    }

    # Compare hyperparameter configurations
    comparison = []

    for name, cfg in configurations.items():
        result = run_genetic_algorithm(data, cfg, config["seed"])

        trials = [
            run_genetic_algorithm(data, cfg, seed)
            for seed in config["stability_seeds"]
        ]

        comparison.append({
            "configuration": name,
            "cost": result["cost"],
            "gap_percent": relative_gap(result["cost"], exact_cost),
            "n_unique_solutions": result["n_unique_solutions"],
            "success_rate_percent": 100 * sum(
                abs(r["cost"] - exact_cost) < 1e-8
                for r in trials
            ) / len(trials),
            "mean_gap_percent": (
                sum(
                    relative_gap(r["cost"], exact_cost)
                    for r in trials
                ) / len(trials)
                if exact_cost > 0 else None
            )
        })

    comparison_df = pd.DataFrame(comparison)

    print("\nConfiguration comparison:")
    print(comparison_df.to_string(index=False))

    # Evaluate the retained configuration across five seeds
    stability = []

    for seed in config["stability_seeds"]:
        result = run_genetic_algorithm(data, config, seed)

        generation_of_best = next(
            row["generation"]
            for row in result["history"]
            if row["best_fitness"] == result["cost"]
        )

        stability.append({
            "seed": seed,
            "best_fitness": result["cost"],
            "gap_percent": relative_gap(result["cost"], exact_cost),
            "generation_of_best": generation_of_best
        })

    stability_df = pd.DataFrame(stability)

    print("\nSeed stability:")
    print(stability_df.to_string(index=False))

    # Export experimental results
    out = Path("results/metrics")
    out.mkdir(parents=True, exist_ok=True)

    comparison_df.to_csv(
        out / "ga_configuration_comparison.csv", index=False
    )

    stability_df.to_csv(
        out / "seed_stability.csv", index=False
    )


if __name__ == "__main__":
    main()