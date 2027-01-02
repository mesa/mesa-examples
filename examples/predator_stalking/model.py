"""An event-driven hunt with bold and shy prey."""

from mesa import DataCollector, Model
from mesa.experimental.continuous_space import ContinuousSpace
from mesa.time import Priority

if __package__:
    from .agents import Flee, Predator, Prey
else:
    from agents import Flee, Predator, Prey


class PredatorStalking(Model):
    """One predator hunts until it runs out of prey."""

    def __init__(self, n_prey=16, shy_fraction=0.5, max_sprints=4, rng=None):
        super().__init__(rng=rng)
        self.space = ContinuousSpace([[0, 40], [0, 40]], random=self.random)
        self.max_sprints = max_sprints
        self.catches = 0
        self.give_ups = 0
        self.predator = Predator(self)
        for _ in range(n_prey):
            position = self.rng.uniform(0, self.space.size)
            Prey(self, position, shy=self.rng.random() < shy_fraction)

        self.datacollector = DataCollector(
            model_reporters={
                "Predator": lambda m: m.predator.action_name,
                "Prey": lambda m: len(m.prey),
                "Fleeing": lambda m: sum(
                    isinstance(p.current_action, Flee) for p in m.prey
                ),
                "Catches": "catches",
                "Give-ups": "give_ups",
            }
        )
        self.datacollector.collect(self)

    @property
    def prey(self):
        return self.agents_by_type.get(Prey, ())

    def step(self):
        """Sample the hunt for the plot, once everything due now has happened."""
        # step() runs before the actions that end at the same time. The first hop
        # waits for those, the second for the decisions they trigger.
        self.schedule_event(self._queue_sample, after=0, priority=Priority.LOW)

    def _queue_sample(self):
        self.schedule_event(self._sample, after=0, priority=Priority.LOW)

    def _sample(self):
        self.datacollector.collect(self)
        if not self.prey:
            self.stop()


if __name__ == "__main__":
    model = PredatorStalking(rng=42)
    model.run_until(15)
    trace = model.datacollector.get_model_vars_dataframe()
    print(trace.rename_axis("Time").to_string())
