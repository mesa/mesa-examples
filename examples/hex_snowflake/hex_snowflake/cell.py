from mesa.discrete_space import FixedAgent
from mesa.time import Priority


class Cell(FixedAgent):
    """Represents a single ALIVE or DEAD cell in the simulation."""

    DEAD = 0
    ALIVE = 1

    def __init__(self, cell, model, init_state=DEAD):
        """Create a cell, in the given state, at the given x, y position."""
        super().__init__(model)
        self.cell = cell
        self.state = init_state
        self._considered = False

    @property
    def is_alive(self):
        return self.state == self.ALIVE

    def consider(self):
        """Schedule this dead cell to be evaluated on the next tick."""
        if self.is_alive or self._considered:
            return
        self._considered = True
        self.model.schedule_event(self.evaluate, after=1)

    def evaluate(self):
        """Schedule activation at the end of this tick if exactly one neighbor is alive."""
        live_neighbors = sum(
            neighbor.is_alive for neighbor in self.cell.neighborhood.agents
        )
        if live_neighbors == 1:
            self.model.schedule_event(self.activate, after=0, priority=Priority.LOW)

    def activate(self):
        """Become alive and schedule dead neighbors for evaluation on the next tick."""
        self.state = self.ALIVE
        for neighbor in self.cell.neighborhood.agents:
            neighbor.consider()
