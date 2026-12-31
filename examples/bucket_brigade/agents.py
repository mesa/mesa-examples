"""The workers of a bucket brigade and the items they carry."""

from __future__ import annotations

from dataclasses import dataclass

from mesa import Agent, Model
from mesa.experimental.actions import Action, HasActions


@dataclass
class Item:
    """An item that is processed at every station of the line, in order.

    A new item waits in front of the first station, with no work left before it
    can enter the line.

    Attributes:
        station: Index of the item's station, or -1 in front of the line.
        done: Share of the work at that station that is done, from 0 to 1.
    """

    station: int = -1
    done: float = 1.0


class ProcessItem(Action):
    """Do the work that is left on the worker's item at its station.

    The work done is stored on the item and not only in this action. When the
    action is interrupted, the next worker can continue where this one stopped.
    """

    def __init__(self, worker: Worker) -> None:
        """Create the action for the item the worker has now.

        Args:
            worker: The worker who does the work.
        """
        self.item = worker.item
        super().__init__(worker, duration=(1 - self.item.done) / worker.speed)

    def on_start(self) -> None:
        """Record where the worker starts."""
        self.agent.record_position()

    def on_progress(self, delta: float) -> None:
        """Add the work done to the item, also if the action is interrupted."""
        self.item.done += delta * (1 - self.item.done)

    def on_stop(self) -> None:
        """Record where the worker stops."""
        self.agent.record_position()

    def on_complete(self) -> None:
        """Let the worker decide what to do after this station."""
        self.item.done = 1.0  # exactly, without rounding errors
        self.agent.finish_station()


class Worker(HasActions, Agent):
    """A worker who carries one item at a time and never passes another worker.

    Attributes:
        speed: Number of stations the worker can process per unit of time.
        behind: The next worker towards the start of the line, or None.
        item: The item the worker has now.
        takeovers: Position of each item when the worker took it over.
        path: Every (time, position) at which the worker started or stopped
            working. In between, the worker moves at a constant speed or waits.
    """

    def __init__(
        self, model: Model, speed: float, behind: Worker | None, item: Item
    ) -> None:
        """Create a worker, who does not start working yet.

        Args:
            model: The model the worker belongs to.
            speed: Number of stations the worker can process per unit of time.
            behind: The next worker towards the start of the line, or None.
            item: The item the worker starts with.
        """
        super().__init__(model)
        self.speed = speed
        self.behind = behind
        self.item = item
        self.takeovers: list[float] = []
        self.path: list[tuple[float, float]] = []

    @property
    def position(self) -> float:
        """Share of all the work on the worker's item that is done, from 0 to 1."""
        done = self.item.done
        if self.is_busy:
            done += self.current_action.progress * (1 - done)
        return (self.item.station + done) / self.model.scenario.n_stations

    @property
    def is_waiting(self) -> bool:
        """Whether the worker is done at a station and the next one is occupied."""
        return not self.is_busy and self.item.done == 1

    def record_position(self) -> None:
        """Add the current time and position to the path."""
        self.path.append((self.model.time, self.position))

    def proceed(self) -> None:
        """Work on the item, at the next station if this one is done.

        If the next station is occupied, the worker waits. The worker in front
        calls this method again when they leave that station.
        """
        enters_station = self.item.done == 1
        if enters_station:
            if self.model.is_occupied(self.item.station + 1):
                return
            self.item.station += 1
            self.item.done = 0.0

        self.start_action(ProcessItem(self))

        if enters_station and self.behind is not None and self.behind.is_waiting:
            self.behind.proceed()

    def finish_station(self) -> None:
        """Go on to the next station, or get another item after the last one."""
        if self.item.station == self.model.scenario.n_stations - 1:
            self.model.finish_times.append(self.model.time)
            self.get_next_item()
        else:
            self.proceed()

    def get_next_item(self) -> None:
        """Take over the item of the worker behind, or start a new one.

        The worker behind then does the same, up to the first worker. Everyone
        has their next item before anyone proceeds, because the stations they
        can enter depend on where the other items are.
        """
        if self.behind is None:
            self.item = Item()
        else:
            self.behind.stop_working()
            self.item = self.behind.item
            self.takeovers.append(self.position)
            self.behind.get_next_item()

        self.record_position()  # the worker may have to wait before proceeding
        self.proceed()

    def stop_working(self) -> None:
        """Interrupt the work on the item, so another worker can take it over."""
        # Interrupting an action that ends at this exact time completes it, and
        # the worker proceeds to the next station. So check again afterwards.
        while self.is_busy:
            self.interrupt_action()
        self.record_position()  # a waiting worker has no action that does this
