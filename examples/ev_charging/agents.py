"""Agents and event-driven actions for the EV Charging Station model."""

from __future__ import annotations

import math
from collections import deque
from typing import TYPE_CHECKING

from mesa import Agent
from mesa.experimental.actions import Action, HasActions
from mesa.experimental.continuous_values import ContinuousValue

if TYPE_CHECKING:
    from .model import EVChargingModel


class _MoveAction(Action):
    """Timed, interruptible 2D travel action interpolating position via progress."""

    def __init__(
        self,
        agent: EVDriver,
        target_pos: tuple[float, float],
        *,
        name: str | None = None,
    ) -> None:
        start_pos = agent.position
        distance = math.hypot(
            target_pos[0] - start_pos[0], target_pos[1] - start_pos[1]
        )
        duration = distance / agent.speed if agent.speed > 0 and distance > 0 else 0.0
        super().__init__(agent, duration=duration, interruptible=True, name=name)
        self.start_pos = start_pos
        self.target_pos = target_pos

    def position_at_progress(self) -> tuple[float, float]:
        """Return interpolated (x, y) coordinates at current action progress."""
        p = self.progress
        return (
            self.start_pos[0] + p * (self.target_pos[0] - self.start_pos[0]),
            self.start_pos[1] + p * (self.target_pos[1] - self.start_pos[1]),
        )

    def on_stop(self) -> None:
        """Snapshot exact coordinates before any next action starts."""
        self.agent._pos = self.position_at_progress()


class DriveToWaypoint(_MoveAction):
    """Cruise toward a random waypoint while battery remains above threshold."""

    def __init__(self, agent: EVDriver, target_pos: tuple[float, float]) -> None:
        super().__init__(agent, target_pos, name="DriveToWaypoint")


class DriveToStation(_MoveAction):
    """Head directly toward the selected charging station."""

    def __init__(self, agent: EVDriver, station: ChargingStation) -> None:
        self.station = station
        super().__init__(agent, station.pos, name="DriveToStation")

    def on_complete(self) -> None:
        """Attempt to claim a port immediately upon arrival, before on_idle."""
        if self.agent.mode == "seeking":
            self.agent.start_action(Charge(self.agent, self.station))


class Charge(Action):
    """Claim a charger port via start_requirements and charge until full."""

    def __init__(self, agent: EVDriver, station: ChargingStation) -> None:
        self.station = station
        super().__init__(
            agent,
            duration=lambda a: max(0.0, (100.0 - a.battery.value) / a.charge_rate),
            interruptible=False,
            start_requirements=lambda _: station.available_ports > 0,
            name="Charge",
        )

    def on_start(self) -> None:
        """Occupy a charger port and switch battery rate to charging."""
        self.station.dock(self.agent)
        if self.agent.wait_start_time is not None:
            self.agent.model.total_wait_time += (
                self.model.time - self.agent.wait_start_time
            )
            self.agent.model.completed_waits += 1
            self.agent.wait_start_time = None
        self.agent.target_station = self.station
        self.agent.mode = "charging"

    def on_fail(self) -> None:
        """Queue the EV when no charger port is free."""
        self.station.enqueue(self.agent)

    def on_complete(self) -> None:
        """Reset battery to full, resume driving mode, and free the port."""
        self.agent.battery.value = 100.0
        self.agent.target_station = None
        self.agent.mode = "driving"
        self.station.release_ev(self.agent)


class ChargingStation(Agent):
    """Stationary EV charging hub with finite ports, FIFO queue, and surge pricing."""

    def __init__(
        self,
        model: EVChargingModel,
        pos: tuple[float, float],
        capacity: int = 2,
        base_price: float = 1.0,
    ) -> None:
        super().__init__(model)
        self.pos = pos
        self.capacity = capacity
        self.base_price = base_price
        self.current_price = base_price
        self.charging_evs: list[EVDriver] = []
        self.queue: deque[EVDriver] = deque()

    @property
    def available_ports(self) -> int:
        """Number of free charger ports at this station."""
        return self.capacity - len(self.charging_evs)

    def update_price(self) -> None:
        """Recalculate surge price from port utilization and queue depth."""
        utilization = (
            len(self.charging_evs) / self.capacity if self.capacity > 0 else 0.0
        )
        self.current_price = self.base_price * (
            1.0 + 0.5 * utilization + 0.25 * len(self.queue)
        )

    def dock(self, ev: EVDriver) -> None:
        """Register an EV on an active port."""
        if ev not in self.charging_evs:
            self.charging_evs.append(ev)
        self.update_price()

    def enqueue(self, ev: EVDriver) -> None:
        """Place a waiting EV in the FIFO queue without duplicating entries."""
        if ev not in self.queue:
            self.queue.append(ev)
        ev.target_station = self
        ev.mode = "queued"
        if ev.wait_start_time is None:
            ev.wait_start_time = self.model.time
        self.update_price()

    def release_ev(self, ev: EVDriver) -> None:
        """Free a finished EV's port and start charging the next queued EV."""
        if ev in self.charging_evs:
            self.charging_evs.remove(ev)
        self.update_price()

        if self.queue and self.available_ports > 0:
            next_ev = self.queue.popleft()
            next_ev.start_action(Charge(next_ev, self))
            self.update_price()


class EVDriver(HasActions, Agent):
    """EV agent driven by continuous battery thresholds and interruptible actions."""

    def __init__(
        self,
        model: EVChargingModel,
        pos: tuple[float, float],
        *,
        battery: float = 100.0,
        drain_rate: float = 4.0,
        charge_rate: float = 15.0,
        low_battery_threshold: float = 35.0,
        speed: float = 3.0,
        price_weight: float = 1.0,
        queue_weight: float = 2.0,
    ) -> None:
        super().__init__(model)
        self._pos = pos
        self.speed = speed
        self.price_weight = price_weight
        self.queue_weight = queue_weight
        self.target_station: ChargingStation | None = None
        self.wait_start_time: float | None = None
        self.drain_rate = float(drain_rate)
        self.charge_rate = float(charge_rate)
        self.low_battery_threshold = float(low_battery_threshold)

        self.battery = ContinuousValue(self, float(battery))
        self.mode = "driving"  # also sets the battery's rate
        self.battery.when_below(self.low_battery_threshold, self.seek_station)
        self.battery.when_below(0.0, self.become_stranded)

    @property
    def mode(self) -> str:
        """Current driver state."""
        return self._mode

    @mode.setter
    def mode(self, mode: str) -> None:
        self._mode = mode
        self.update_battery_rate()

    def update_battery_rate(self) -> None:
        """Update the battery's rate for the current mode and rush-hour state."""
        if self.mode in ("queued", "stranded"):
            self.battery.rate = 0.0
        elif self.mode == "charging":
            self.battery.rate = self.charge_rate
        else:
            self.battery.rate = -self.drain_rate * (
                1.5 if self.model.rush_hour else 1.0
            )

    @property
    def position(self) -> tuple[float, float]:
        """Current continuous (x, y) coordinates, interpolated mid-action."""
        if isinstance(self.current_action, _MoveAction):
            return self.current_action.position_at_progress()
        return self._pos

    def pick_station(self) -> ChargingStation | None:
        """Select station minimizing travel distance, price, and queue penalty."""
        stations = self.model.agents_by_type.get(ChargingStation, ())
        if not stations:
            return None
        px, py = self.position

        def score(station: ChargingStation) -> float:
            dist = math.hypot(station.pos[0] - px, station.pos[1] - py)
            return (
                dist
                + self.price_weight * station.current_price
                + self.queue_weight * len(station.queue)
            )

        return min(stations, key=score)

    def _random_waypoint(self) -> tuple[float, float]:
        return (
            self.model.random.uniform(0.0, self.model.scenario.width),
            self.model.random.uniform(0.0, self.model.scenario.height),
        )

    def start_cruising(self) -> None:
        """Begin cruising when initialized in driving mode."""
        if self.mode == "driving" and self.current_action is None:
            self.start_action(DriveToWaypoint(self, self._random_waypoint()))

    def seek_station(self) -> None:
        """Preempt cruising and route to the best charging station."""
        if self.mode != "driving":
            return
        station = self.pick_station()
        if station is None:
            return
        self.target_station = station
        self.mode = "seeking"
        self.interrupt_for(DriveToStation(self, station))

    def become_stranded(self) -> None:
        """Halt movement when battery drains to zero before charging."""
        if self.mode == "stranded":
            return
        self.mode = "stranded"
        self.target_station = None
        self.battery.value = 0.0
        if self.current_action is not None:
            self.cancel_action()

    def on_idle(self, previous: Action | None) -> None:
        """Chain next cruising trip once driving resumes."""
        if self.mode != "driving":
            return
        self.start_action(DriveToWaypoint(self, self._random_waypoint()))
