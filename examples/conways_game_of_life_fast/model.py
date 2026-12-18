import numpy as np
from mesa import Model
from mesa.datacollection import DataCollector
from mesa.discrete_space import OrthogonalMooreGrid
from scipy.signal import convolve2d


# fmt: off
class GameOfLifeModel(Model):
    def __init__(self, width=10, height=10, alive_fraction=0.2, rng=None):
        super().__init__(rng=rng)
        # The grid is only used to hold (and visualize) the "alive" property layer.
        # The cells are never accessed one by one: the whole layer is updated at once.
        self.grid = OrthogonalMooreGrid((width, height), torus=True, random=self.random)
        self.grid.add_property_layer(
            "alive",
            self.rng.choice(
                [True, False],
                size=(width, height),
                p=[alive_fraction, 1 - alive_fraction],
            ),
        )
        # Metrics and datacollector
        self.total_cells = width * height
        self.update_metrics()
        self.datacollector = DataCollector(
            model_reporters={"Cells alive": "alive_count",
                             "Fraction alive": "alive_fraction"}
        )
        self.datacollector.collect(self)

    def update_metrics(self):
        self.alive_count = int(np.sum(self.grid.alive))
        self.alive_fraction = self.alive_count / self.total_cells

    def step(self):
        # Define a kernel for counting neighbors. The kernel has 1s around the center cell (which is 0).
        # This setup allows us to count the live neighbors of each cell when we apply convolution.
        kernel = np.array([[1, 1, 1],
                           [1, 0, 1],
                           [1, 1, 1]])

        # Count neighbors using convolution.
        # convolve2d applies the kernel to each cell of the grid, summing up the values of neighbors.
        # boundary="wrap" ensures that the grid wraps around, simulating a toroidal surface.
        alive = self.grid.alive
        neighbor_count = convolve2d(alive, kernel, mode="same", boundary="wrap")

        # Apply Game of Life rules:
        # 1. A live cell with 2 or 3 live neighbors survives, otherwise it dies.
        # 2. A dead cell with exactly 3 live neighbors becomes alive.
        # These rules are implemented using logical operations on the grid.
        alive[:] = np.logical_or(
            np.logical_and(alive, np.logical_or(neighbor_count == 2, neighbor_count == 3)),
            # Rule for live cells
            np.logical_and(~alive, neighbor_count == 3)  # Rule for dead cells
        )

        # Metrics
        self.update_metrics()
        self.datacollector.collect(self)
