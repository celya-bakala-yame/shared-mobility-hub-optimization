"""Run the whole project: python main.py"""

import argparse
import json
from pathlib import Path
from time import perf_counter

import pandas as pd

from src.evaluation import compute_assignments, compute_metrics, load_data
from src.exact_baseline import solve_exact
from src.genetic_algorithm import run_genetic_algorithm
from src.visualization import (
    plot_algorithm_comparison,
    plot_candidate_sites,
    plot_convergence,
    plot_solution
)


def seed_stability(data, config, exact_cost):
    """Run the GA once per stability seed."""
    rows = []
    for seed in config["stability_seeds"]:
        ga = run_genetic_algorithm(data, config, seed)
        metrics = compute_metrics(
            ga, {"cost": exact_cost}, data, seed, ga["runtime_s"]
        )
        history = pd.DataFrame(ga["history"])
        rows.append({
            "seed": seed,
            "best_fitness": ga["cost"],
            "gap_percent": metrics["relative_optimality_gap_percent"],
            # idxmin returns the first generation reaching the best value.
            "generation_of_best": int(
                history.loc[history["best_fitness"].idxmin(), "generation"]
            )
        })
    return pd.DataFrame(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default="data/processed")
    parser.add_argument("--config", default="configs/config.json")
    parser.add_argument("--out", default="results")
    args = parser.parse_args(argv)

    # 1. Configuration and data
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    data = load_data(args.data)
    seed = config["seed"]

    # 2. Genetic algorithm (main method)
    start = perf_counter()
    ga = run_genetic_algorithm(data, config, seed)
    ga_time = perf_counter() - start

    # 3. Exact reference (validation only)
    exact = solve_exact(data)

    # 4. Assignments and metrics
    hubs = sorted(ga["selected_hubs"])
    assignments = compute_assignments(hubs, data)
    metrics = compute_metrics(ga, exact, data, seed, ga_time)
    stability = seed_stability(data, config, exact["cost"])
    convergence = pd.DataFrame(ga["history"])[
        ["generation", "best_fitness", "mean_fitness"]
    ]

    # 5. Export
    tables = Path(args.out) / "metrics"
    figures = Path(args.out) / "figures"
    tables.mkdir(parents=True, exist_ok=True)

    pd.DataFrame({"hub_id": hubs}).to_csv(
        tables / "selected_hubs.csv", index=False
    )
    assignments.to_csv(tables / "assignments.csv", index=False)
    convergence.to_csv(tables / "convergence.csv", index=False)
    stability.to_csv(tables / "seed_stability.csv", index=False)
    (tables / "metrics.json").write_text(
        json.dumps(metrics, indent=2) + "\n", encoding="utf-8"
    )

    # 6. Figures
    plot_candidate_sites(data, figures / "candidate_sites.png")
    plot_solution(
        data, hubs, assignments, figures / "optimized_hubs.png", False
    )
    plot_solution(
        data, hubs, assignments, figures / "demand_assignments.png", True
    )
    plot_convergence(
        convergence, figures / "convergence.png", exact["cost"]
    )
    plot_algorithm_comparison(
        ga["cost"], exact["cost"], stability,
        figures / "algorithm_comparison.png", seed
    )

    # 7. Summary (numbers needed in the report)
    per_hub = assignments.groupby("hub_id").agg(
        demand_points=("demand_id", "count"),
        commuters=("weight", "sum"),
        weighted_time=("weighted_walking_time", "sum")
    )
    per_hub["average_minutes"] = per_hub["weighted_time"] / per_hub["commuters"]
    print(json.dumps(metrics, indent=2))
    print(f"\nExact optimal hubs: {', '.join(exact['selected_hubs'])}")
    print(f"\nCommuters per hub:\n{per_hub.round(2).to_string()}")
    print(f"\nSeed stability:\n{stability.to_string(index=False)}")
    print(f"\nResults written to {args.out}/")


if __name__ == "__main__":
    main()
