"""Agents for the John Snow cholera model on a Voronoi grid."""

from mesa.discrete_space import CellAgent

SUSCEPTIBLE = 0
INFECTIOUS = 1
REMOVED = 2


class Person(CellAgent):
    """A person living in a Voronoi cell (the catchment area of a pump)."""

    def __init__(self, model, mortality_chance, recovery_chance, movement_chance):
        super().__init__(model)
        self.state = SUSCEPTIBLE
        self.mortality_chance = mortality_chance
        self.recovery_chance = recovery_chance
        self.movement_chance = movement_chance

    def step(self):
        if self.state == REMOVED or self.cell is None:
            return

        # People move between neighbouring cells with a certain probability.
        if self.model.random.random() < self.movement_chance:
            neighbors = list(self.cell.connections.values())
            if neighbors:
                self.cell = self.model.random.choice(neighbors)

        if self.state == INFECTIOUS:
            if self.model.random.random() < self.recovery_chance:
                self.state = SUSCEPTIBLE
                self.model.infectious -= 1
                self.model.susceptible += 1
            elif self.model.random.random() < self.mortality_chance:
                self.state = REMOVED
                self.model.infectious -= 1
                self.model.removed += 1


class Pump(CellAgent):
    """A water pump placed in a Voronoi cell.

    A contaminated pump can infect the people living in its cell as well as
    neighbouring pumps. Pumps can be closed or fixed, either manually or
    automatically when the ratio of cases in their cell becomes too high.
    """

    def __init__(
        self,
        model,
        contaminated,
        pumps_person_contamination_chance,
        pumps_neighbor_contamination_chance,
        cases_ratio_to_fix_pump,
    ):
        super().__init__(model)
        self.state = INFECTIOUS if contaminated else SUSCEPTIBLE
        self.pumps_person_contamination_chance = pumps_person_contamination_chance
        self.pumps_neighbor_contamination_chance = pumps_neighbor_contamination_chance
        self.cases_ratio_to_fix_pump = cases_ratio_to_fix_pump
        self.cases_ratio = 0.0
        self.closed = False

    def close(self):
        """Close the pump so it no longer contaminates people or neighbours."""
        self.closed = True

    def fix(self):
        """Fix the pump: it is reopened and, if needed, decontaminated."""
        self.closed = False
        if self.state == INFECTIOUS:
            self.state = SUSCEPTIBLE
            self.model.infected_pumps -= 1

    def step(self):
        if self.cell is None or self.closed:
            return

        if self.state == INFECTIOUS:
            people = [
                agent
                for agent in self.cell.agents
                if isinstance(agent, Person) and agent.state != REMOVED
            ]

            # Infect people in the cell.
            for person in people:
                if (
                    person.state == SUSCEPTIBLE
                    and self.model.random.random()
                    < self.pumps_person_contamination_chance
                ):
                    person.state = INFECTIOUS
                    self.model.susceptible -= 1
                    self.model.infectious += 1

            # Contaminate a neighbouring pump.
            if self.model.random.random() < self.pumps_neighbor_contamination_chance:
                neighbors = list(self.cell.connections.values())
                if neighbors:
                    neighbor_cell = self.model.random.choice(neighbors)
                    neighbor_pump = self.model.pump_by_cell.get(neighbor_cell)
                    if (
                        neighbor_pump is not None
                        and neighbor_pump.state == SUSCEPTIBLE
                        and not neighbor_pump.closed
                    ):
                        neighbor_pump.state = INFECTIOUS
                        self.model.infected_pumps += 1

            # If the number of cases in the cell is too high, fix the pump.
            cases = sum(1 for person in people if person.state == INFECTIOUS)
            self.cases_ratio = cases / (
                self.model.susceptible + self.model.infectious + 1e-1
            )
            if self.cases_ratio > self.cases_ratio_to_fix_pump:
                self.fix()
