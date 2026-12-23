import numpy as np
from mesa import Model
from mesa.datacollection import DataCollector
from mesa.discrete_space import OrthogonalMooreGrid
from scipy.signal import convolve2d


# fmt: off
class GameOfLifeModel(Model):
    def __init__(self, width=50, height=50, alive_fraction=0.2, rng=None):
        super().__init__(rng=rng)
        self.grid = OrthogonalMooreGrid(
            (width, height), torus=True, random=self.random
        )
        self.grid.create_property_layer("cell_layer", default_value=False, dtype=bool)
        layer = self.grid.cell_layer
        # Support both Mesa 3.4 PropertyLayer (layer.data) and newer ndarray layers
        self.cell_layer_data = layer if isinstance(layer, np.ndarray) else layer.data
        self.cell_layer_data[:] = self.rng.choice(
            [True, False],
            size=(width, height),
            p=[alive_fraction, 1 - alive_fraction],
        )

        # Metrics and datacollector
        self.total_cells = width * height
        self.alive_count = int(np.sum(self.cell_layer_data))
        self.alive_fraction = self.alive_count / self.total_cells
        self.datacollector = DataCollector(
            model_reporters={"Cells alive": "alive_count",
                             "Fraction alive": "alive_fraction"}
        )
        self.datacollector.collect(self)

    def step(self):
        # Define a kernel for counting neighbors. The kernel has 1s around the center cell (which is 0).
        # This setup allows us to count the live neighbors of each cell when we apply convolution.
        kernel = np.array([[1, 1, 1],
                           [1, 0, 1],
                           [1, 1, 1]])

        # Count neighbors using convolution.
        # convolve2d applies the kernel to each cell of the grid, summing up the values of neighbors.
        # boundary="wrap" ensures that the grid wraps around, simulating a toroidal surface.
        neighbor_count = convolve2d(self.cell_layer_data, kernel, mode="same", boundary="wrap")

        # Apply Game of Life rules:
        # 1. A live cell with 2 or 3 live neighbors survives, otherwise it dies.
        # 2. A dead cell with exactly 3 live neighbors becomes alive.
        # These rules are implemented using logical operations on the grid.
        self.cell_layer_data[:] = np.logical_or(
            np.logical_and(self.cell_layer_data, np.logical_or(neighbor_count == 2, neighbor_count == 3)),
            # Rule for live cells
            np.logical_and(~self.cell_layer_data, neighbor_count == 3)  # Rule for dead cells
        )

        # Metrics
        self.alive_count = int(np.sum(self.cell_layer_data))
        self.alive_fraction = self.alive_count / self.total_cells
        self.datacollector.collect(self)
