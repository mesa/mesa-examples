# Hexagonal Ant Foraging

A simple agent-based model simulating ant foraging behavior on a hexagonal grid. Agents (ants) leave the nest to find food, following pheromone trails. When they find food, they return to the nest, depositing a different pheromone to recruit other ants.

## Features

-   **HexGrid**: Demonstrates `mesa.discrete_space.HexGrid` (toroidal).
-   **Property layers**: The pheromones, food, obstacles and nest are property layers of the grid. The grid exposes each one as a NumPy array, and each cell has its value as an attribute.
-   **Solara Visualization**: Interactive visualization using `SolaraViz` and `SpaceRenderer`.

## Installation

To install the dependencies for this example, run:

```bash
pip install "mesa[rec]>=4.0.0a3"
```

## How to Run

To run the visualization:

```bash
solara run examples/hex_ant/app.py
```
