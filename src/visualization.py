"""Figures for the hub location results (saved as 200 dpi PNG files)."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator

DPI = 200
INK = "#191919"
GREY = "#666666"
LIGHT = "#b5b5b5"
BLUE = "#257de0"
ORANGE = "#f47230"
ZONE_COLORS = [BLUE, ORANGE, "#00b894"]  # one color per selected hub


def _save(fig, out):
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return out


def _clean(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(LIGHT)
    ax.tick_params(colors=GREY)
    ax.grid(color="#e8e8e8", linewidth=0.7)
    ax.set_axisbelow(True)


def _new_map(data, title):
    fig, ax = plt.subplots(figsize=(8.5, 6.5))
    _clean(ax)
    # Keep realistic proportions between latitude and longitude.
    latitude = np.radians(data.hubs["latitude"].mean())
    ax.set_aspect(1 / np.cos(latitude), adjustable="datalim")
    ax.ticklabel_format(useOffset=False)
    ax.xaxis.set_major_locator(MaxNLocator(6))
    ax.set_xlabel("Longitude (°)", color=GREY)
    ax.set_ylabel("Latitude (°)", color=GREY)
    ax.set_title(title, loc="left", color=INK, fontweight="bold")
    return fig, ax


def _sizes(weights, data):
    """Marker area proportional to the weight."""
    return 170 * np.asarray(weights, dtype=float) / data.weights.max()


def _draw_hubs(ax, hubs, color, size, label, bold=False):
    ax.scatter(
        hubs["longitude"], hubs["latitude"], marker="s", s=size,
        color=color, edgecolor="white", linewidth=1.5, zorder=4, label=label
    )
    for hub in hubs.itertuples():
        ax.annotate(
            hub.hub_id, (hub.longitude, hub.latitude), xytext=(0, 10),
            textcoords="offset points", ha="center", zorder=5, color=INK,
            fontsize=11 if bold else 9,
            fontweight="bold" if bold else "normal",
            bbox=dict(facecolor="white", edgecolor="none", alpha=0.75, pad=1)
        )


def _legend(ax, columns):
    legend = ax.legend(
        loc="upper center", bbox_to_anchor=(0.5, -0.11),
        ncol=columns, frameon=False, labelcolor=INK
    )
    for handle in legend.legend_handles:
        if hasattr(handle, "set_sizes"):
            handle.set_sizes([60])


def plot_candidate_sites(data, out):
    """Map of the 10 candidate hubs and the demand points."""
    fig, ax = _new_map(data, "Candidate hubs and demand points")
    ax.scatter(
        data.demands["longitude"], data.demands["latitude"],
        s=_sizes(data.demands["weight"], data), color=BLUE, alpha=0.6,
        edgecolor="white", zorder=3,
        label="Demand point (area proportional to commuters)"
    )
    _draw_hubs(ax, data.hubs, INK, 80, "Candidate hub")
    _legend(ax, 2)
    return _save(fig, out)


def plot_solution(data, hubs, assignments, out, show_assignments=False):
    """Map of the selected hubs, optionally with the assignments."""
    hubs = sorted(hubs)
    if len(set(hubs)) != 3 or not set(hubs) <= set(data.hub_ids):
        raise ValueError("Exactly three known hubs are required.")
    if set(assignments["demand_id"]) != set(data.demand_ids):
        raise ValueError("Assignments do not match the demand points.")
    if not set(assignments["hub_id"]) <= set(hubs):
        raise ValueError("A demand point is assigned to an unselected hub.")

    chosen = data.hubs["hub_id"].isin(hubs)

    if not show_assignments:
        fig, ax = _new_map(data, "Hubs selected by the genetic algorithm")
        ax.scatter(
            data.demands["longitude"], data.demands["latitude"],
            s=_sizes(data.demands["weight"], data), color=BLUE, alpha=0.45,
            edgecolor="white", zorder=3, label="Demand point"
        )
        _draw_hubs(ax, data.hubs[~chosen], LIGHT, 60, "Non-selected hub")
        _draw_hubs(ax, data.hubs[chosen], ORANGE, 190, "Selected hub", True)
        _legend(ax, 3)
        return _save(fig, out)

    fig, ax = _new_map(data, "Assignment of demand points to the nearest hub")
    _draw_hubs(ax, data.hubs[~chosen], LIGHT, 50, "Non-selected hub")
    points = assignments[["demand_id", "hub_id"]].merge(
        data.demands, on="demand_id"
    )
    for hub_id, color in zip(hubs, ZONE_COLORS):
        hub = data.hubs[data.hubs["hub_id"] == hub_id]
        zone = points[points["hub_id"] == hub_id]
        for point in zone.itertuples():
            ax.plot(
                [point.longitude, hub["longitude"].iloc[0]],
                [point.latitude, hub["latitude"].iloc[0]],
                color=color, linewidth=1, alpha=0.5, zorder=2
            )
        ax.scatter(
            zone["longitude"], zone["latitude"],
            s=_sizes(zone["weight"], data), color=color, alpha=0.8,
            edgecolor="white", zorder=3
        )
        _draw_hubs(
            ax, hub, color, 190,
            f"{hub_id}: {int(zone['weight'].sum())} commuters", True
        )
    _legend(ax, 4)
    return _save(fig, out)


def plot_convergence(history, out, exact_cost=None):
    """Best and mean fitness at each generation."""
    history = pd.DataFrame(history)
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    _clean(ax)
    ax.plot(
        history["generation"], history["mean_fitness"],
        color=ORANGE, linewidth=2, label="Population mean"
    )
    ax.plot(
        history["generation"], history["best_fitness"],
        color=BLUE, linewidth=2.5, label="Best solution so far"
    )
    if exact_cost is not None:
        ax.axhline(
            exact_cost, color=INK, linestyle="--", linewidth=1.2,
            label="Exact optimum"
        )
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.set_xlabel("Generation", color=GREY)
    ax.set_ylabel("Total weighted walking time (person-minutes)", color=GREY)
    ax.set_title(
        "Convergence of the genetic algorithm",
        loc="left", color=INK, fontweight="bold"
    )
    ax.legend(frameon=False, labelcolor=INK)
    return _save(fig, out)


def plot_algorithm_comparison(ga_cost, exact_cost, stability, out, seed=None):
    """Cost of the exact method and of the GA for every seed."""
    stability = pd.DataFrame(stability)
    main_label = "GA\n(main run)" if seed is None else f"GA\nseed {seed}"
    labels = ["Exact", main_label]
    labels += [f"GA\nseed {int(s)}" for s in stability["seed"]]
    costs = [exact_cost, ga_cost, *stability["best_fitness"]]

    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    _clean(ax)
    ax.grid(axis="x", visible=False)
    bars = ax.bar(
        labels, costs, width=0.6, color=[INK] + [BLUE] * (len(costs) - 1)
    )
    ax.bar_label(bars, fmt="{:,.0f}", padding=3, color=INK)
    ax.axhline(exact_cost, color=INK, linestyle="--", linewidth=1)
    ax.margins(y=0.12)
    ax.set_ylabel("Total weighted walking time (person-minutes)", color=GREY)
    ax.set_title(
        "Genetic algorithm compared with the exact optimum",
        loc="left", color=INK, fontweight="bold"
    )
    return _save(fig, out)
