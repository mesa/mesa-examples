from mesa.discrete_space import CellAgent


class Citizen(CellAgent):
    def __init__(self, model):
        super().__init__(model)

        self.state = "healthy"
        self.resolve_at = None
        self.compliant = self.random.random() < self.model.compliance_rate

    def infect(self):
        """Start a ten-step infection."""
        self.state = "infected"
        self.resolve_at = self.model.time + 10

    def step(self):
        if self.model.quarantine_status and self.compliant:
            self.quarantine()
        else:
            self.move()

        # Resolve during this citizen's turn, before later citizens check for spread.
        if self.resolve_at is not None and self.model.time >= self.resolve_at:
            self.state = (
                "dead" if self.random.random() < self.model.death_chance else "immune"
            )
            self.resolve_at = None

        if self.state == "healthy":
            exposed = any(
                agent.state == "infected" for agent in self.cell.neighborhood.agents
            )
            # Keep high draws as transmissions for reproducibility.
            if exposed and self.random.random() >= 1 - self.model.spread_chance:
                self.infect()

    def quarantine(self):
        if self.state != "dead":
            if self.state == "infected":
                return
            else:
                infected_pos = []
                for i in self.model.agents:
                    if i.state == "infected":
                        infected_pos.append(i.cell.coordinate)

                # The last infection can resolve before quarantine is reassessed.
                if not infected_pos:
                    return

                possible_ops = self.cell.connections.values()
                emptys = []
                for i in possible_ops:
                    if i.is_empty:
                        emptys.append(i)

                if len(emptys) > 0:
                    best_cell = max(
                        emptys,
                        key=lambda cell: min(
                            abs(cell.coordinate[0] - i[0])
                            + abs(cell.coordinate[1] - i[1])
                            for i in infected_pos
                        ),
                    )
                    self.move_to(best_cell)

    def move(self):
        if self.state != "dead":
            possible_ops = self.cell.connections.values()
            emptys = []
            for i in possible_ops:
                if i.is_empty:
                    emptys.append(i)
            if len(emptys) > 0:
                self.move_to(self.random.choice(emptys))
