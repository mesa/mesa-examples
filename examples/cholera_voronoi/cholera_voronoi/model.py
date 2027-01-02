"""John Snow's cholera model using Mesa's VoronoiGrid discrete space.

Each Voronoi cell represents the catchment area of one water pump. The model
follows the classic John Snow 1854 Broad Street cholera outbreak: contaminated
pumps infect people in their cell and neighbouring pumps, people move between
cells, and pumps can be closed or fixed.
"""

from collections.abc import Sequence

import mesa
from mesa.discrete_space import VoronoiGrid

from .agents import INFECTIOUS, Person, Pump

# Population of each pump catchment area.
cell_population = [400] * 8

# Locations of the water pumps in John Snow's Soho map (in metres/arbitrary
# map units).
points = [
    (9.909976449792431, 11.542846828417543),
    (0.40972334441912234, 14.266853186123692),
    (0.0, 20.0),
    (20.0, 5.111991897435429),
    (12.566609556906684, 1.57960921165571),
    (5.232766132031835, 0.0),
    (10.196872670067446, 4.1842030053700165),
    (16.553612933660478, 4.449943091510793),
]

# The Broad Street pump is contaminated at the start of the simulation.
is_pump_contaminated = [True, False, False, False, False, False, False, False]


class Cholera(mesa.Model):
    """A cholera outbreak model on a Voronoi grid."""

    def __init__(
        self,
        cell_population: Sequence[int] | None = None,
        pumps_location: Sequence[Sequence[float]] = points,
        is_pump_contaminated: Sequence[bool] | None = None,
        cases_ratio_to_fix_pump: float = 9e-1,
        pumps_neighbor_contamination_chance: float = 2e-1,
        pumps_person_contamination_chance: float = 2e-1,
        recovery_chance: float = 2e-1,
        mortality_chance: float = 1e-1,
        movement_chance: float = 1e-1,
        rng=None,
    ):
        super().__init__(rng=rng)

        n_pumps = len(pumps_location)
        if cell_population is None:
            cell_population = [400] * n_pumps
        elif len(cell_population) != n_pumps:
            raise ValueError(
                "cell_population and pumps_location must have the same length"
            )
        if is_pump_contaminated is None:
            is_pump_contaminated = [True] + [False] * (n_pumps - 1)
        elif len(is_pump_contaminated) != n_pumps:
            raise ValueError(
                "is_pump_contaminated and pumps_location must have the same length"
            )

        self.cases_ratio_to_fix_pump = cases_ratio_to_fix_pump
        self.pumps_neighbor_contamination_chance = pumps_neighbor_contamination_chance
        self.pumps_person_contamination_chance = pumps_person_contamination_chance
        self.recovery_chance = recovery_chance
        self.mortality_chance = mortality_chance
        self.movement_chance = movement_chance

        self.susceptible = int(sum(cell_population))
        self.infectious = 0
        self.removed = 0

        self.number_pumps = len(pumps_location)
        self.infected_pumps = 0

        # A cell is the catchment area of one pump, and its neighbours are
        # determined by the Voronoi tessellation of the pump locations.
        self.grid = VoronoiGrid(
            centroids_coordinates=pumps_location,
            capacity=None,
            random=self.random,
        )

        self.pumps = []
        self.pump_by_cell = {}

        cells = list(self.grid.all_cells)
        for population, cell, contaminated in zip(
            cell_population, cells, is_pump_contaminated
        ):
            pump = Pump(
                self,
                contaminated,
                pumps_person_contamination_chance,
                pumps_neighbor_contamination_chance,
                cases_ratio_to_fix_pump,
            )
            pump.cell = cell
            self.pumps.append(pump)
            self.pump_by_cell[cell] = pump
            if pump.state == INFECTIOUS:
                self.infected_pumps += 1

            for _ in range(population):
                person = Person(
                    self, mortality_chance, recovery_chance, movement_chance
                )
                person.cell = cell

        self.datacollector = mesa.DataCollector(
            model_reporters={
                "Susceptible": "susceptible",
                "Infectious": "infectious",
                "Removed": "removed",
            }
        )

    def step(self):
        self.datacollector.collect(self)
        self.agents.shuffle_do("step")
