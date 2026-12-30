## Conway's Game of Life (Fast)
This example demonstrates a fast and efficient implementation of Conway's Game of Life using a [`PropertyLayer`](https://github.com/mesa/mesa/pull/1898) on Mesa's `OrthogonalMooreGrid`.

![GoL_fast_screenshot.png](GoL_fast_screenshot.png)

### Overview
Conway's [Game of Life](https://en.wikipedia.org/wiki/Conway%27s_Game_of_Life) is a classic cellular automaton where each cell on a grid can either be alive or dead. The state of each cell changes over time based on a set of simple rules that depend on the number of alive neighbors.

#### Key features:
- **No agents:** This implementation uses a `PropertyLayer` on an `OrthogonalMooreGrid` to manage cell states without creating per-cell `Agent` instances.
- **Fast:** By using 2D convolution to count neighbors, the model efficiently applies the rules of the Game of Life across the entire grid.
- **Toroidal:** The grid wraps around at the edges, creating a seamless, continuous surface.

#### Performance
The model is benchmarked in [https://github.com/mesa/mesa/pull/1898#issuecomment-1849000346](https://github.com/mesa/mesa/pull/1898#issuecomment-1849000346) to be about 100x faster over a traditional implementation.

![runtime_comparison](https://github.com/mesa/mesa/assets/15776622/d30232c6-e23b-499b-8698-14695a95e627)

- Benchmark code: [benchmark_gol.zip](https://github.com/mesa/mesa/files/13628343/benchmark_gol.zip)

### Getting Started
#### Prerequisites
- Python 3.12 or higher
- Mesa 3.4 or higher (below 4.0)
- NumPy and SciPy

Install the dependencies with:

```bash
pip install "mesa[rec]>=3.4,<4" scipy
```

#### Running the Model
To run the model, open a new file or notebook and add:

```Python
from model import GameOfLifeModel
model = GameOfLifeModel(width=10, height=10, alive_fraction=0.2)
for i in range(10):
    model.step()
```
Or to run visualized with Solara, run in your terminal:

```bash
solara run app.py
```

### Understanding the Code
- **Model initialization:** Creates a toroidal `OrthogonalMooreGrid` with a boolean `PropertyLayer` (`cell_layer`) where each cell is randomly initialized as alive (`True`) or dead (`False`) based on a given probability.
- **Step function:** Each simulation step calculates the number of alive neighbors for each cell using `scipy.signal.convolve2d` and applies the Game of Life rules in-place.
- **Data collection:** The model tracks and reports the number of alive cells and the fraction of the grid that is alive.
- **Visualization:** Uses `SpaceRenderer` with `setup_propertylayer` and `PropertyLayerStyle` in `SolaraViz`, alongside a live plot of the number of alive cells.

### Customization
You can easily modify the model parameters such as grid size and initial alive fraction to explore different scenarios. You can also add more metrics or visualisations.

### Summary
This example provides a fast approach to modeling cellular automata using Mesa's `PropertyLayer`.
