"""Tests for the Tram Route Model."""

import gc
import runpy
import weakref
from pathlib import Path

import pytest

from examples.tram_model.model import TramScenario, TransitSystem


def test_tram_motion_between_events():
    """Sample each phase on a 100 m segment with a speed cap of 10 m/s."""
    scenario = TramScenario(
        n_stations=2,
        station_spacing=100,
        cruise_speed=10,
        acceleration_rate=2,
        deceleration_rate=2,
        rng=42,
    )
    model = TransitSystem(scenario=scenario)
    for time, position, speed in [
        (2.5, 6.25, 5),
        (7.5, 50, 10),
        (12.5, 93.75, 5),
        (15, 100, 0),
    ]:
        model.run_until(time)
        assert model.tram.position == pytest.approx(position)
        assert model.tram.speed == pytest.approx(speed)


def test_tram_model_reaches_every_stop_across_parameters():
    """The tram must stop exactly on each station for any app slider setting.

    On short segments the tram must start braking before it reaches cruise speed.
    """
    for cruise_speed, acceleration, deceleration, spacing in [
        (5.0, 2.0, 3.0, 200.0),
        (30.0, 2.0, 3.0, 200.0),
        (15.0, 0.5, 0.5, 100.0),
        (15.0, 5.0, 0.5, 100.0),
        (30.0, 0.5, 0.5, 100.0),
    ]:
        scenario = TramScenario(
            n_stations=4,
            station_spacing=spacing,
            cruise_speed=cruise_speed,
            acceleration_rate=acceleration,
            deceleration_rate=deceleration,
        )
        model = TransitSystem(scenario=scenario)
        model.run_until(5000.0)

        assert model.tram.route_complete
        assert model.tram.position == pytest.approx(model.route[-1])
        assert model.tram.speed == pytest.approx(0.0)

        peak = model.datacollector.get_model_vars_dataframe()["Speed"].max()
        assert peak <= cruise_speed + 1e-9


def test_tram_model():
    """The recorded data covers the route, and the model can be garbage collected."""
    scenario = TramScenario(n_stations=4, station_spacing=200.0, rng=42)
    model = TransitSystem(scenario=scenario)
    ref = weakref.ref(model)

    model.run_until(500.0)

    # Every station is reached exactly, and the tram ends the route at rest.
    assert model.tram.route_complete
    assert model.tram.position == pytest.approx(model.route[-1])
    assert model.tram.speed == pytest.approx(0.0)

    df = model.datacollector.get_model_vars_dataframe()
    assert list(df.columns) == ["Position", "Speed", "Acceleration"]
    assert df["Speed"].max() <= scenario.cruise_speed + 1e-9

    recorded = model.recorder.datasets["tram_data"].to_pandas()
    assert list(recorded.columns) == [
        "time",
        "unique_id",
        "position",
        "speed",
        "acceleration",
    ]
    assert (recorded["unique_id"] == model.tram.unique_id).all()
    assert recorded["position"].iloc[-1] == pytest.approx(model.route[-1])

    model.remove_all_agents()

    del model
    gc.collect()
    assert ref() is None


def test_app_starts_with_the_model_its_controls_show(monkeypatch):
    """The app renders, and its first model matches the untouched controls."""
    solara = pytest.importorskip("solara")
    pytest.importorskip("matplotlib")
    pytest.importorskip("altair")

    app_path = Path(__file__).with_name("app.py")
    monkeypatch.syspath_prepend(str(app_path.parent))
    app = runpy.run_path(str(app_path))

    scenario = app["model"].scenario
    for name, control in app["model_params"].items():
        if name == "rng":
            assert scenario.seed_sequence.entropy == control["value"]
        else:
            assert getattr(scenario, name) == control.value

    _, context = solara.render(app["page"], handle_error=False)
    context.close()
