from mesa.discrete_space import FixedAgent


class TreeCell(FixedAgent):
    """A tree cell.

    Attributes:
        condition: Can be "Fine", "On Fire", or "Burned Out"

    """

    def __init__(self, model, cell):
        """Create a new tree.

        Args:
            model: standard model reference for agent.
            cell: The cell in which the tree is located.
        """
        super().__init__(model)
        self.condition = "Fine"
        self.cell = cell

    def ignite(self):
        """Catch fire and schedule spreading and burning out one time unit later."""
        if self.condition != "Fine":
            return
        self.condition = "On Fire"
        self.model.schedule_event(self.burn, after=1)

    def burn(self):
        """Spread fire to fine neighbors and burn out."""
        for neighbor in self.cell.neighborhood.agents:
            neighbor.ignite()
        self.condition = "Burned Out"
