# Thermostat house

I use a single room to show why a thermostat needs two switches. Below 20.5 °C the heater warms the room by 0.25 °C per time unit. At 21.5 °C it switches off. The room then loses 0.15 °C per time unit until it reaches 20.5 °C again. Between the limits, the heater keeps its current setting.

Starting at 20 °C, the room reaches 21.5 °C at time 6. The next switch happens at time 12⅔, between two plot samples. Try removing the body of `step()`. The chart stops collecting points, but the heater still switches at those times.

## Run the example

From this directory, with Python 3.14, run

```sh
python -m pip install "mesa[viz]==4.0.0a3"
python model.py
solara run app.py
```

The two temperature sliders set the limits for a new run. To move them during a simulation, try this in Python in the same directory.

```python
from model import ThermostatHouse

house = ThermostatHouse()
house.run_until(4)
house.room.set_limits(20.5, 22)
house.run_until(7)
print(house.room.temperature, house.room.heater_on)  # 21.75 True
```

Raising the upper limit postpones the first switch from time 6 to time 8. Moving both limits past the current temperature can also force a switch. Advance the simulation to process the event.

The room uses Mesa’s experimental `ContinuousValue`. The two callbacks registered with `when_below` and `when_above` change the temperature’s rate. Assigning a new `limit` reschedules the switch, even if the temperature has already passed it.

Run `python -m pytest examples/thermostat_house` from the repository root with pytest installed. The tests check fractional crossing times, a change to an already scheduled switch, and both directions of a dial jump.
