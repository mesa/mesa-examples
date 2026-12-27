"""One room with two switches. Only the plot samples at regular intervals."""

from math import isfinite

from mesa import Model
from mesa.datacollection import DataCollector
from mesa.experimental.scenarios import Scenario

if __package__:
    from .agents import Room, check_limits
else:
    from agents import Room, check_limits


class ThermostatScenario(Scenario):
    """Temperatures in degrees and rates in degrees per unit of model time."""

    initial_temperature: float = 20.0
    heat_on_temp: float = 20.5
    heat_off_temp: float = 21.5
    heating_rate: float = 0.25
    cooling_rate: float = -0.15


class ThermostatHouse(Model):
    """Heat at or below the lower limit and cool at or above the upper limit."""

    def __init__(self, scenario: ThermostatScenario = ThermostatScenario):
        super().__init__(scenario=scenario)
        s = self.scenario
        check_limits(s.heat_on_temp, s.heat_off_temp)
        if not isfinite(s.initial_temperature):
            raise ValueError("The initial temperature must be finite.")
        if not (
            0 < s.heating_rate < float("inf") and float("-inf") < s.cooling_rate < 0
        ):
            raise ValueError(
                "Use finite rates, positive for heating and negative for cooling."
            )

        self.room = Room(self)
        self.datacollector = DataCollector(
            model_reporters={
                "Temperature": lambda m: m.room.temperature,
                "Heat On": lambda m: m.room.heat_on_temp,
                "Heat Off": lambda m: m.room.heat_off_temp,
                "Heater": lambda m: int(m.room.heater_on),
            }
        )
        self.datacollector.collect(self)

    def step(self):
        """Sample the plots. The heater runs independently of this method."""
        self.datacollector.collect(self)


if __name__ == "__main__":
    model = ThermostatHouse()
    model.run_for(50)
    df = model.datacollector.get_model_vars_dataframe()
    print(df.to_string())
    # The default room warms from 20 to 20.5 in the first two time units.
    assert df["Temperature"].iloc[2:].between(20.5 - 1e-9, 21.5 + 1e-9).all()
