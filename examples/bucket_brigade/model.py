"""Bucket brigade: a production line that balances itself.

Every worker carries an item down the line. When the last worker finishes an
item, they take over the item of the worker behind them, who takes over the next
one, until the first worker starts a new item. If the workers are ordered from
slowest to fastest, the split of the work settles into a balance by itself.

Based on Bartholdi and Eisenstein (1996), "A Production Line that Balances
Itself", Operations Research 44(1), 21-34.
"""

from itertools import accumulate, permutations
from math import inf

from mesa import Model
from mesa.experimental.scenarios import Scenario

try:
    from .agents import Item, Worker
except ImportError:
    from agents import Item, Worker


class BucketBrigadeScenario(Scenario):
    """Scenario for the bucket brigade.

    Args:
        speeds: Speed of each worker, from the start to the end of the line, in
            stations per unit of time.
        n_stations: Number of stations. Each one fits a single worker, and has
            the same amount of work.
        rng: Seed for the random number generator. The model has no randomness,
            so it doesn't change the results.
    """

    speeds: tuple[float, ...] = (1, 2, 3)
    n_stations: int = 40


class BucketBrigade(Model):
    """A production line run by a bucket brigade.

    There is no step method. Everything happens when a worker's action ends.

    Attributes:
        workers: The workers, from the start to the end of the line.
        finish_times: Time at which each item was finished.
    """

    def __init__(self, scenario: BucketBrigadeScenario = BucketBrigadeScenario) -> None:
        """Create the line, with the workers at the first stations.

        Args:
            scenario: The parameters of the model.

        Raises:
            ValueError: If there are no workers, if a speed is not positive and
                finite, or if there are fewer stations than workers.
        """
        super().__init__(scenario=scenario)
        speeds = self.scenario.speeds
        n_stations = self.scenario.n_stations

        if not speeds or not all(0 < speed < inf for speed in speeds):
            raise ValueError(
                f"speeds must be one or more positive, finite numbers, got {speeds}"
            )
        if n_stations < len(speeds):
            raise ValueError(
                f"{len(speeds)} workers need at least as many stations, "
                f"but n_stations is {n_stations}"
            )

        self.finish_times: list[float] = []
        self.workers: list[Worker] = []
        behind = None
        for station, speed in enumerate(speeds):
            behind = Worker(self, speed, behind, Item(station, done=0.0))
            self.workers.append(behind)
        for worker in self.workers:
            worker.proceed()

    @property
    def max_rate(self) -> float:
        """Items finished per unit of time if nobody ever has to wait."""
        return sum(self.scenario.speeds) / self.scenario.n_stations

    @property
    def balance_points(self) -> list[float]:
        """Positions at which items change hands once the line is balanced.

        Each worker then does a share of the work in proportion to their speed.
        There is one point for every worker but the first.
        """
        *sums, total = accumulate(self.scenario.speeds)
        return [speed_sum / total for speed_sum in sums]

    def is_occupied(self, station: int) -> bool:
        """Return whether a worker is at the station."""
        return any(worker.item.station == station for worker in self.workers)

    def output_since(self, start: float) -> float:
        """Return the output from a start time until now, as a share of the maximum.

        Args:
            start: Time from which to count finished items, before the current time.
        """
        n_finished = sum(time > start for time in self.finish_times)
        return n_finished / ((self.time - start) * self.max_rate)


if __name__ == "__main__":
    print(f"{'Speeds':<12}{'Output':>8}{'Last takeovers':>20}{'Balance points':>20}")
    for speeds in permutations((1, 2, 3)):
        model = BucketBrigade(BucketBrigadeScenario(speeds=speeds))
        model.run_until(4_000)
        takeovers = [worker.takeovers[-1] for worker in model.workers[1:]]
        print(
            f"{', '.join(map(str, speeds)):<12}"
            f"{model.output_since(2_000):>8.1%}"
            f"{', '.join(f'{x:.3f}' for x in takeovers):>20}"
            f"{', '.join(f'{x:.3f}' for x in model.balance_points):>20}"
        )
