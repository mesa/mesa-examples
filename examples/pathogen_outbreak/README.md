# Pathogen Outbreak & Quarantine Compliance Model

How does compliance with quarantine affect the peak number of infections, the duration of an outbreak and the final death toll? This example models a fast-spreading pathogen with no latency period, loosely inspired by Plague Inc.

## How It Works

1. **Initialization** — each citizen starts in a distinct, randomly chosen cell. Movement is limited to empty cells. Choose `0 <= infn <= n <= width * height` so that every citizen fits and the initial infections fit the population.
2. **Activation** — citizens take turns in a new random order each step. An infection takes effect immediately, so it can spread to another citizen later in the same step. A citizen who recovers can only infect neighbours who act before that recovery.
3. **Disease spread** — after moving, a healthy citizen with at least one infected neighbour (including diagonals) has one chance to become infected that turn. The default is 60%, regardless of the number of infected neighbours.
4. **Quarantine** — at the start of each step, quarantine starts if the infected count exceeds the upper threshold and lifts if it falls below the lower threshold. Between those thresholds, the current policy stays in effect.
5. **Movement** — during quarantine, compliant citizens (circles) stay put if infected. Other living compliant citizens choose an empty neighbouring cell that maximizes the Manhattan distance to the nearest infected citizen. If no infection remains, they stay put. Non-compliant citizens (squares) continue to move randomly.
6. **Outcomes** — ten steps after infection, a citizen dies with probability `death_chance` (10% by default) or becomes permanently immune. Dead citizens remain visible in red and occupy their cells.
7. **End of the outbreak** — when the last infection resolves, the model finishes that step, lifts quarantine and records the final state. A run with no initial infections has only the initial observation.

## Run to completion

From this example's directory, use `run_model()` to stop at the end of the outbreak. The first row contains the initial counts and each subsequent row contains the counts after a full step.

```python
from pathogen_outbreak.model import PathogenModel

model = PathogenModel(compliance=0.5, rng=42)
model.run_model()
counts = model.datacollector.get_model_vars_dataframe()
print(model.time, counts["infected"].max(), counts["dead"].iloc[-1])
```

A fixed-duration call such as `run_for(100)` can advance the clock past the end of the outbreak. Citizens stop moving and the model stops collecting data once there are no infections.

## Experiments to try

Use several seeds per setting and compare peak infections, outbreak duration and the number of citizens who never become infected.

| Question | Settings to compare |
|----------|---------------------|
| How does compliance affect the peak? | `compliance=0.0`, `0.5` and `1.0` |
| What changes if quarantine starts later? | `quarantine_threshold_strt=25` and `60` |
| How does crowding affect movement and spread? | `n=80` and `n=240` on a 25 by 25 grid |

| Compliance = 0.0 | Compliance = 1.0 |
|-----------------|-----------------|
| ![no compliance](images/no_compliance.png) | ![full compliance](images/full_compliance.png) |

| Dense Population (n=240, width=25) | Sparse Population (n=80, width=25) |
|-----------------------------------|-----------------------------------|
| ![dense](images/dense_population.png) | ![sparse](images/sparse_population.png) |

## Launch the visualization

```shell
pip install -r requirements.txt
solara run app.py
```

## Model defaults

The visualization starts with `compliance=0.7`. The table lists the Python model defaults.

| Parameter | Description | Default |
|-----------|-------------|---------|
| `n` | Number of citizens | 100 |
| `infn` | Initially infected | 5 |
| `width` / `height` | Grid dimensions | 20 x 20 |
| `spread_chance` | Transmission probability per exposed turn | 0.6 |
| `death_chance` | Probability of death when an infection resolves | 0.1 |
| `compliance` | Fraction of citizens who follow quarantine | 0.25 |
| `quarantine_threshold_strt` | Infected count that triggers quarantine | 25 |
| `quarantine_threshold_stp` | Infected count that lifts quarantine | 5 |