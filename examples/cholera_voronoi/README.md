# Cholera on a Voronoi Grid

This example implements John Snow's 1854 Broad Street cholera outbreak using
Mesa's `VoronoiGrid` discrete space.

Each cell of the Voronoi grid is the catchment area of one water pump, built
from the pump locations in John Snow's Soho map. Every cell contains one pump
and a population of people. Contaminated pumps can infect the people in their
cell and contaminate neighbouring pumps, people can move between neighbouring
cells, and pumps can be closed or fixed. The model lets you explore how
interventions such as closing or fixing pumps affect the spread of the
outbreak.

## Features

-   **VoronoiGrid**: Demonstrates `mesa.discrete_space.VoronoiGrid`. The grid
    builds its cells from the pump centroids and connects each cell to its
    Voronoi neighbours.
-   **Discrete space agents**: One `Pump` per cell and a `Person` agent for
    each inhabitant. People move between cells through the grid connections.
-   **Interventions**: A pump can be closed or fixed manually, and a
    contaminated pump is fixed automatically when the ratio of cases in its
    cell exceeds `cases_ratio_to_fix_pump`.
-   **SIR-like dynamics**: People are susceptible, infectious, or removed
    (deceased), with configurable contamination, recovery, and mortality
    probabilities.
-   **Solara visualization**: Interactive visualization using `SolaraViz` and
    `SpaceRenderer`.

## Installation

To install the dependencies for this example, run:

```bash
pip install -r requirements.txt
```

## How to Run

To run the visualization:

```bash
solara run examples/cholera_voronoi/app.py
```

## Files

-   `cholera_voronoi/model.py`: Defines the `Cholera` model, the pump
    locations, and initial populations.
-   `cholera_voronoi/agents.py`: Defines the `Pump` and `Person` agents.
-   `app.py`: Defines the interactive Solara visualization.
-   `requirements.txt`: Dependencies needed to run the example.

## Further reading

-   [R package for analyzing John Snow's 1854 cholera map](https://github.com/lindbrook/cholera)
-   [Why this pattern shows up everywhere in nature | Voronoi cell pattern](https://www.youtube.com/watch?v=GafRRl5XRPM&t=183s)
-   [John Snow and the Broad Street pump](https://en.wikipedia.org/wiki/John_Snow#Cholera)
