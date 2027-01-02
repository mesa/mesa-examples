from mesa import Agent


class Household(Agent):
    """A household near the river that can protect its house against floods."""

    def __init__(self, model):
        super().__init__(model)
        self.height = self.random.uniform(0.0, 1.5)
        self.friends = []
        self.worry = 0.0
        self.protected = False

    def flood(self, level):
        """Return the damage, and start to worry."""
        depth = level - self.height
        if depth <= 0:
            return 0.0
        self.worry = 1.0
        return depth * (2 if self.protected else 6)

    def step(self):
        """Protect the house if worried or subsidised, sooner if friends did."""
        self.worry *= 0.85
        if self.protected:
            return
        example = sum(friend.protected for friend in self.friends) / len(self.friends)
        chance = 0.25 * self.worry * (0.3 + 0.7 * example)
        if self.model.subsidy:
            chance += 0.03 + 0.25 * example
        if self.random.random() < chance:
            self.protected = True
            self.model.cost += 1.0 if self.model.subsidy else 0.3
