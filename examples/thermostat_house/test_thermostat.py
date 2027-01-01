"""Crossings, dial changes and the plot-free thermostat."""

import pytest

from examples.thermostat_house.model import ThermostatHouse, ThermostatScenario


def test_crossings_without_plot_samples():
    class UnsampledHouse(ThermostatHouse):
        def step(self):
            pass

    model = UnsampledHouse()
    assert model.datacollector.get_model_vars_dataframe()["Heater"].iloc[0] == 1
    # The first switch is at t=6. Cooling the next degree takes 1 / 0.15.
    model.run_until(5.5)
    assert model.room.temperature == pytest.approx(21.375)
    assert model.room.heater_on
    model.run_until(6)
    assert model.room.temperature == pytest.approx(21.5)
    assert not model.room.heater_on
    model.run_until(12.5)
    assert model.room.temperature == pytest.approx(20.525)
    assert not model.room.heater_on
    model.run_until(13)
    assert model.room.temperature == pytest.approx(20.5 + 0.25 / 3)
    assert model.room.heater_on


def test_moving_limits_replaces_the_pending_crossing():
    model = ThermostatHouse()
    model.run_until(4)
    model.room.set_limits(20.5, 22)
    model.run_until(7)
    assert model.room.heater_on
    assert model.room.temperature == pytest.approx(21.75)
    model.room.set_limits(18, 19)
    model.run_until(8)
    assert not model.room.heater_on
    assert model.room.temperature == pytest.approx(21.6)
    model.room.set_limits(24, 26)
    model.run_until(9)
    assert model.room.heater_on
    assert model.room.temperature == pytest.approx(21.85)


@pytest.mark.parametrize(
    ("initial", "heating"), [(20.5, True), (21.5, False), (25, False)]
)
def test_start_on_a_limit_or_above_it(initial, heating):
    model = ThermostatHouse(ThermostatScenario(initial_temperature=initial))
    model.run_for(0.5)
    assert model.room.heater_on is heating
    assert model.room.temperature == pytest.approx(
        initial + (0.125 if heating else -0.075)
    )


def test_invalid_limits_leave_the_pending_crossing_intact():
    model = ThermostatHouse()
    with pytest.raises(ValueError):
        model.room.set_limits(22, 22)
    model.run_until(6.5)
    assert model.room.temperature == pytest.approx(21.425)
    assert not model.room.heater_on
