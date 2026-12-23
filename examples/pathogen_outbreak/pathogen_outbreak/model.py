from functools import partial

from mesa import DataCollector, Model
from mesa.discrete_space import OrthogonalMooreGrid

from .agents import Citizen


def count_state(state, model):
    return sum(1 for i in model.agents if i.state == state)


c_infected = partial(count_state, "infected")


class PathogenModel(Model):
    def __init__(
        self,
        n=100,
        infn=5,
        width=20,
        height=20,
        quarantine_threshold_strt=25,
        quarantine_threshold_stp=5,
        compliance=0.25,
        rng=None,
    ):
        if not 0 <= n <= width * height:
            raise ValueError("n must be between 0 and the number of grid cells")
        if not 0 <= infn <= n:
            raise ValueError("infn must be between 0 and n")

        super().__init__(rng=rng)
        self.compliance_rate = compliance
        self.quarantine_thresh_up = quarantine_threshold_strt
        self.quarantine_thresh_lw = quarantine_threshold_stp
        self.infected_count = infn
        self.quarantine_status = False

        self.grid = OrthogonalMooreGrid(
            (width, height), capacity=1, torus=False, random=self.random
        )

        self.datacollector = DataCollector(
            model_reporters={
                "healthy": partial(count_state, "healthy"),
                "immune": partial(count_state, "immune"),
                "infected": "infected_count",
                "dead": partial(count_state, "dead"),
                "quarantine": lambda i: int(i.quarantine_status),
            }
        )

        cells = self.random.sample(self.grid.all_cells.cells, n)
        for i, cell in enumerate(cells):
            citizen = Citizen(self)
            citizen.move_to(cell)
            if i < infn:
                citizen.infect()

        self.datacollector.collect(self)

    def step(self):
        if self.infected_count > self.quarantine_thresh_up:
            self.quarantine_status = True
        elif self.infected_count < self.quarantine_thresh_lw:
            self.quarantine_status = False

        self.agents.shuffle_do("step")
        self.infected_count = c_infected(self)
        self.datacollector.collect(self)
