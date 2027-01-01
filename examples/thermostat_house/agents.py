"""Event-driven heating and cooling in one room."""

from math import isfinite

from mesa import Agent
from mesa.experimental.continuous_values import ContinuousValue


def check_limits(low, high):
    """Keep the two switches apart so they cannot fire at the same time."""
    if not (isfinite(low) and isfinite(high) and low < high):
        raise ValueError("The heater must turn on below its switch-off temperature.")


class Room(Agent):
    """Switch the temperature's rate at the two thermostat limits."""

    def __init__(self, model):
        super().__init__(model)
        s = model.scenario
        # Collect the correct state even before the first event at time zero.
        rate = (
            s.heating_rate
            if s.initial_temperature <= s.heat_on_temp
            else s.cooling_rate
        )
        self._temperature = ContinuousValue(self, s.initial_temperature, rate)
        self._on = self._temperature.when_below(s.heat_on_temp, self.start_heating)
        self._off = self._temperature.when_above(s.heat_off_temp, self.stop_heating)

    def start_heating(self):
        self._temperature.rate = self.model.scenario.heating_rate

    def stop_heating(self):
        self._temperature.rate = self.model.scenario.cooling_rate

    def set_limits(self, low, high):
        """Move both switches. Mesa schedules any resulting change at this time."""
        check_limits(low, high)
        self._on.limit = low
        self._off.limit = high

    @property
    def temperature(self):
        return self._temperature.value

    @property
    def heater_on(self):
        return self._temperature.rate > 0

    @property
    def heat_on_temp(self):
        return self._on.limit

    @property
    def heat_off_temp(self):
        return self._off.limit
