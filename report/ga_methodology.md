# 4. Genetic Algorithm Methodology

## 4.1. Solution Representation and Fitness Function

Each chromosome represents a set of three selected hubs,
encoded as a sorted tuple of distinct integer indices
between 0 and 9.

The fitness function is the total weighted walking time
defined in Section 2. Each demand point is assigned to its
nearest selected hub. Lower fitness values indicate better
solutions.

A cache stores previously evaluated chromosomes to avoid
redundant objective function computations.

## 4.2. Genetic Operators

The initial population is generated randomly by selecting
three distinct hubs for each chromosome.

Tournament selection is used to select parents: three
individuals are randomly sampled, and the individual with
the lowest fitness is retained.

Union-based crossover preserves the hubs shared by both
parents and randomly selects the remaining hubs from their
union.

Mutation replaces one selected hub with a randomly chosen
unselected hub.

Both operators preserve chromosome feasibility, ensuring
that every solution contains exactly three distinct hubs.

Elitism preserves the two best individuals from each
generation, preventing the loss of the best solution found.

## 4.3. Hyperparameter Selection

Four configurations were evaluated on the final synthetic
dataset. Their robustness was assessed using five random
seeds.

| Configuration | Optimal solutions found | Mean optimality gap |
|---|---:|---:|
| Default | 2/5 | 3.49% |
| Smaller population | 1/5 | 6.05% |
| Fewer generations | 2/5 | 3.49% |
| Higher mutation probability | 4/5 | 1.77% |

Increasing the mutation probability from 0.2 to 0.4
improved solution diversity and reduced premature
convergence on the tested instance.

The following configuration was therefore retained:

| Hyperparameter | Value |
|---|---:|
| Population size | 20 |
| Number of generations | 40 |
| Tournament size | 3 |
| Crossover probability | 0.9 |
| Mutation probability | 0.4 |
| Elite size | 2 |
| Main random seed | 42 |

# 5.4. Experimental Comparison on the Final Dataset

The genetic algorithm was compared against the exact
enumeration method using the final synthetic dataset.

| Indicator | Genetic algorithm | Exact enumeration |
|---|---:|---:|
| Selected hubs | H03, H04, H10 | H03, H04, H10 |
| Total weighted walking time (person-minutes) | 12,088.36 | 12,088.36 |
| Distinct solutions evaluated | 75 | 120 |
| Optimality gap | 0% | 0% |

With seed 42, the genetic algorithm recovered the exact
optimal solution, which was already present in the initial
population.

Across five additional random seeds, the algorithm found
the global optimum four times, with a mean optimality gap
of 1.77%.

These results illustrate the ability of genetic algorithms
to obtain high-quality solutions without exhaustively
enumerating all possible combinations. However, unlike
exact enumeration, the method does not guarantee global
optimality.

For this small instance, exact enumeration remains
computationally inexpensive.