"""Students who wait until their patience runs out."""

from mesa import Agent
from mesa.experimental.continuous_values import ContinuousValue


class Student(Agent):
    """A student with a finite patience budget while waiting in line."""

    def __init__(self, model):
        super().__init__(model)
        self.arrival_time = model.time
        self.patience = ContinuousValue(self, model.initial_patience)
        self.deadline = self.patience.when_below(0, self.abandon)

    def update_patience(self, people_ahead):
        """Lose patience faster when further back in the queue."""
        rate = -(1 + self.model.impatience * people_ahead)
        if self.patience.rate != rate:
            self.patience.rate = rate

    def start_service(self):
        """Stop waiting: patience no longer changes or triggers abandonment."""
        self.deadline.cancel()
        self.patience.rate = 0

    def abandon(self):
        """Leave the queue when the patience budget reaches zero."""
        self.model.abandon(self)
