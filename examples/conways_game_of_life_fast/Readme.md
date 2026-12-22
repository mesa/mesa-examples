## Conway's Game of Life (Fast)
This example demonstrates a fast, vectorized implementation of Conway's Game of Life using a grid property layer on Mesa's `OrthogonalMooreGrid` and `scipy.signal.convolve2d` versus the traditional [Mesa implementation](https://mesa.readthedocs.io/latest/examples/basic/conways_game_of_life.html).

![GoL_fast_screenshot.png](GoL_fast_screenshot.png)

### Overview
Conway's [Game of Life](https://en.wikipedia.org/wiki/Conway%27s_Game_of_Life) is a classic cellular automaton where each cell on a grid is either alive or dead. The state of each cell changes over time based on a set of simple rules that depend on the number of live Moore neighbors.

#### Key features:
- **No agents (vectorized property layer):** Cell states are stored in a boolean grid property layer (`cell_layer`) on an `OrthogonalMooreGrid` with zero `Agent` instances, avoiding per-agent stepping overhead while staying compatible with Mesa's `SpaceRenderer`.
- **Fast:** By using 2D convolution (`scipy.signal.convolve2d`) and NumPy logical operations, the model updates the entire grid in a single vectorized step.
- **Toroidal:** The grid wraps around at the edges (`torus=True`, `boundary="wrap"`), creating a continuous surface.

#### Performance
The vectorized property-layer approach was benchmarked in https://github.com/mesa/mesa/pull/1898#issuecomment-1849000346 to be about 100x faster than a traditional per-agent implementation.

![runtime_comparison](https://github.com/mesa/mesa/assets/15776622/d30232c6-e23b-499b-8698-14695a95e627)

- Benchmark code: [benchmark_gol.zip](https://github.com/mesa/mesa/files/13628343/benchmark_gol.zip)

### Getting Started
#### Prerequisites
- Python 3.11 or higher 
- Mesa 4.0 
- NumPy and SciPy

Install dependencies with either Mesa 4.0 (pre-release) or Mesa 3.4+:

```bash
# Mesa 4.0 (development / pre-release)
pip install -U --pre "mesa[rec]>=4.0.0a0" scipy

```

#### Running the Model
To run the model programmatically in Python or a notebook:

```python
from model import GameOfLifeModel

model = GameOfLifeModel(width=50, height=50, alive_fraction=0.2, rng=42)
for _ in range(10):
    model.step()
```

To run the interactive Solara visualization, run from inside `examples/conways_game_of_life_fast`:

```bash
solara run app.py
```

### Understanding the Code
- **Model initialization (`model.py`):** Creates a toroidal `OrthogonalMooreGrid` and attaches a boolean property layer named `cell_layer`, randomly initialized via `self.rng.choice(...)` using `alive_fraction` and an optional `rng` seed.
- **Property layer compatibility:** `self.cell_layer_data` binds directly to the underlying NumPy array of `self.grid.cell_layer` (`layer` on Mesa 4.0 or `layer.data` on Mesa 3.4), allowing in-place updates (`self.cell_layer_data[:] = ...`) without copying on every step.
- **Step function:** Counts live Moore neighbors with `scipy.signal.convolve2d(..., mode="same", boundary="wrap")` and applies Conway's survival/birth rules using vectorized NumPy logical operations.
- **Data collection:** Tracks `"Cells alive"` and `"Fraction alive"` via `DataCollector` starting from step 0 and at every subsequent step.
- **Visualization (`app.py`):** Uses Mesa's standard `SpaceRenderer` (`backend="matplotlib"`) with `PropertyLayerStyle` and `SolaraViz` (consistent with Mesa's core `conways_game_of_life` example), alongside a `"Cells alive"` line plot via `make_plot_component`.

### Customization
You can adjust `width`, `height`, `alive_fraction`, and `rng` (random seed) either when instantiating `GameOfLifeModel` or interactively via the Solara sidebar controls.

### Summary
This example provides a fast vectorized approach to modeling cellular automata in Mesa using grid property layers and NumPy/SciPy vectorization.
