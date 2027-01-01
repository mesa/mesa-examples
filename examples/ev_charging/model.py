"""Event-driven EV Charging Station model using ContinuousValue and Actions."""

from __future__ import annotations

import numpy as np
from mesa import Model
from mesa.datacollection import DataCollector
from mesa.experimental.scenarios import Scenario
from mesa.time import Priority, Schedule

try:
    from .agents import ChargingStation, EVDriver
except ImportError:
    from agents import ChargingStation, EVDriver


class EVChargingScenario(Scenario):
    """Scenario parameters for the continuous-time EV charging model."""

    width: float = 20.0
    height: float = 20.0
    n_evs: int = 25
    n_stations: int = 4
    station_capacity: int = 2
    base_price: float = 1.0
    drain_rate: float = 4.0
    charge_rate: float = 16.0
    low_battery_threshold: float = 35.0
    ev_speed: float = 3.0
    rush_hour_interval: float = 20.0
    rush_hour_duration: float = 6.0


class EVChargingModel(Model):
    """EV charging network run solely via ContinuousValue, thresholds, and actions."""

    def __init__(self, scenario: EVChargingScenario = EVChargingScenario) -> None:
        super().__init__(scenario=scenario)
        self.rush_hour: bool = False
        self.total_wait_time: float = 0.0
        self.completed_waits: int = 0

        # Spawn charging stations across the 2D city area
        station_positions = [
            (
                self.random.uniform(2.0, self.scenario.width - 2.0),
                self.random.uniform(2.0, self.scenario.height - 2.0),
            )
            for _ in range(int(self.scenario.n_stations))
        ]
        ChargingStation.create_agents(
            self,
            n=int(self.scenario.n_stations),
            pos=station_positions,
            capacity=int(self.scenario.station_capacity),
            base_price=self.scenario.base_price,
        )

        # Spawn EV drivers with staggered initial battery above low threshold
        n_evs = int(self.scenario.n_evs)
        ev_positions = [
            (
                self.random.uniform(0.0, self.scenario.width),
                self.random.uniform(0.0, self.scenario.height),
            )
            for _ in range(n_evs)
        ]
        initial_batteries = self.rng.uniform(
            max(self.scenario.low_battery_threshold + 10.0, 45.0),
            100.0,
            size=n_evs,
        )
        evs = EVDriver.create_agents(
            self,
            n=n_evs,
            pos=ev_positions,
            battery=initial_batteries,
            drain_rate=self.scenario.drain_rate,
            charge_rate=self.scenario.charge_rate,
            low_battery_threshold=self.scenario.low_battery_threshold,
            speed=self.scenario.ev_speed,
        )

        # Schedule initial cruising departures on the event list
        for ev in evs:
            self.schedule_event(ev.start_cruising, at=0.0)

        # Schedule recurring rush-hour demand/drain waves
        self.schedule_recurring(
            self.start_rush_hour,
            Schedule(
                interval=self.scenario.rush_hour_interval,
                start=self.scenario.rush_hour_interval,
            ),
            priority=Priority.HIGH,
        )

        # DataCollector is used solely to feed live SolaraViz plots.
        self.datacollector = DataCollector(
            model_reporters={
                "Driving": lambda m: sum(
                    1 for a in m.agents_by_type.get(EVDriver, ()) if a.mode == "driving"
                ),
                "Seeking": lambda m: sum(
                    1 for a in m.agents_by_type.get(EVDriver, ()) if a.mode == "seeking"
                ),
                "Queued": lambda m: sum(
                    1 for a in m.agents_by_type.get(EVDriver, ()) if a.mode == "queued"
                ),
                "Charging": lambda m: sum(
                    1
                    for a in m.agents_by_type.get(EVDriver, ())
                    if a.mode == "charging"
                ),
                "Stranded": lambda m: sum(
                    1
                    for a in m.agents_by_type.get(EVDriver, ())
                    if a.mode == "stranded"
                ),
                "Avg Price": lambda m: (
                    float(
                        np.mean(
                            [
                                s.current_price
                                for s in m.agents_by_type.get(ChargingStation, ())
                            ]
                        )
                    )
                    if m.agents_by_type.get(ChargingStation)
                    else 0.0
                ),
                "Avg Wait": lambda m: (
                    m.total_wait_time / m.completed_waits if m.completed_waits else 0.0
                ),
            }
        )
        self.datacollector.collect(self)

    def set_rush_hour(self, active: bool) -> None:
        """Update rush-hour flag and recompute drain rates for active EVs."""
        self.rush_hour = active
        for ev in self.agents_by_type.get(EVDriver, ()):
            ev.update_battery_rate()

    def start_rush_hour(self) -> None:
        """Enable rush-hour drain multiplier and schedule end of wave."""
        self.set_rush_hour(True)
        self.schedule_event(
            self.end_rush_hour,
            after=self.scenario.rush_hour_duration,
            priority=Priority.HIGH,
        )

    def end_rush_hour(self) -> None:
        """Restore baseline driving drain rate after rush-hour wave ends."""
        self.set_rush_hour(False)

    def step(self) -> None:
        """Sample states for plotting; agent dynamics run strictly on events."""
        self.datacollector.collect(self)


if __name__ == "__main__":
    model = EVChargingModel(scenario=EVChargingScenario(rng=42))
    model.run_for(50)
    print(model.datacollector.get_model_vars_dataframe().tail(10))
    print(f"Completed waits: {model.completed_waits}, time: {model.time}")
