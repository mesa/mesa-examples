from mesa import Model
from mesa.discrete_space import OrthogonalMooreGrid

from .agents import Termite


class TermiteModel(Model):
    """A simulation that shows behavior of termite agents gathering wood chips into piles."""

    def __init__(
        self, num_termites=100, width=100, height=100, wood_chip_density=0.1, rng=42
    ):
        """Initialize the model.

        Args:
            num_termites: Number of Termite Agents,
            width: Grid width.
            height: Grid heights.
            wood_chip_density: Density of wood chips in the grid.
            rng : Random number generator for reproducibility.
        """
        if not 0 <= num_termites <= width * height:
            raise ValueError(
                "num_termites must be between 0 and the number of grid cells"
            )

        super().__init__(rng=rng)
        self.num_termites = num_termites
        self.wood_chip_density = wood_chip_density

        # Create a grid with the specified width and height.
        # Uses Orthogonal Moore neighborhood and toroidal wrapping.
        self.grid = OrthogonalMooreGrid((width, height), torus=True, random=self.random)

        # Create a numpy array of the same shape as the grid.
        # Each cell is randomly assigned True (has wood chip) or False (no wood chip).
        # Probability of True is determined by wood_chip_density.
        wood_chips = self.rng.choice(
            [True, False],
            size=(width, height),
            p=[self.wood_chip_density, 1 - self.wood_chip_density],
        )

        # Attach the numpy array to the grid as a named property layer.
        self.grid.add_property_layer("woodcell", wood_chips)

        # Create agents and randomly distribute them over the grid
        Termite.create_agents(
            model=self,
            n=self.num_termites,
            cell=self.random.sample(self.grid.all_cells.cells, k=self.num_termites),
        )

    def step(self):
        self.agents.shuffle_do("step")
