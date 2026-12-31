import math

import numpy as np
from mesa import Model

from examples.adaptive_pathways.agents import Household


class RiverTown(Model):
    """A town along a river that rises, with a dike and a subsidy as possible measures.

    One step is a year. The trend is the deep uncertainty: the town only sees the
    highest water level of each year.
    """

    def __init__(self, trend=0.01, n=150, rng=None):
        super().__init__(rng=rng)
        self.trend = trend  # metres per year
        self.dike = 1.6  # metres
        self.subsidy = False
        self.cost = 0.0  # of floods and measures together
        self.damage = 0.0  # of the floods in the last year
        self.levels = []

        households = list(Household.create_agents(self, n))
        for household in households:
            household.friends = self.random.sample(households, 5)

    def step(self):
        """Let the river rise to its highest level of the year, then let people react."""
        extreme = -0.28 * math.log(-math.log(self.random.random()))
        level = self.trend * self.time + extreme
        self.levels.append(level)
        self.damage = 0.0
        if level > self.dike:
            self.damage = sum(self.agents.map("flood", level))
        self.cost += self.damage
        self.agents.shuffle_do("step")

    def signposts(self):
        """Return what the town knows now: water levels, their trend and protection."""
        slope = np.polyfit(range(len(self.levels)), self.levels, 1)[0]
        protected = np.mean([household.protected for household in self.agents])
        return np.mean(self.levels[-15:]), 100 * slope, protected


def wait(model):
    """Do nothing for now."""


def subsidise(model):
    """Pay households to protect their house."""
    model.subsidy = True
    model.cost += 50


def raise_dike(model):
    """Raise the dike."""
    model.dike += 0.8
    model.cost += 900
