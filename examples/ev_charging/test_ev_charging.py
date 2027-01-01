"""Tests for the event-driven EV Charging Station example (#492)."""

import solara

try:
    from examples.ev_charging import app
    from examples.ev_charging.agents import ChargingStation, DriveToStation, EVDriver
    from examples.ev_charging.model import EVChargingModel, EVChargingScenario
except ImportError:
    import app
    from agents import ChargingStation, DriveToStation, EVDriver
    from model import EVChargingModel, EVChargingScenario


def test_event_driven_timings_without_step():
    """Simulation dynamics run identically even when step() never runs."""
    m_with_steps = EVChargingModel(scenario=EVChargingScenario(rng=7))
    m_with_steps.run_for(40)

    m_events_only = EVChargingModel(scenario=EVChargingScenario(rng=7))
    m_events_only.run_until(40)

    states_a = [
        (
            a.unique_id,
            a.mode,
            round(a.battery.value, 6),
            round(a.position[0], 6),
            round(a.position[1], 6),
        )
        for a in m_with_steps.agents_by_type[EVDriver]
    ]
    states_b = [
        (
            a.unique_id,
            a.mode,
            round(a.battery.value, 6),
            round(a.position[0], 6),
            round(a.position[1], 6),
        )
        for a in m_events_only.agents_by_type[EVDriver]
    ]
    assert states_a == states_b
    assert m_events_only.completed_waits == m_with_steps.completed_waits


def test_contested_charger_queue_and_wakeup():
    """Second arriving EV fails start_requirements, queues, and wakes when port frees."""
    model = EVChargingModel(
        scenario=EVChargingScenario(
            n_evs=0, n_stations=0, charge_rate=20.0, rush_hour_interval=100.0, rng=1
        )
    )
    station = ChargingStation(model, pos=(5.0, 5.0), capacity=1)
    ev1 = EVDriver(model, pos=(5.0, 5.0), battery=60.0, charge_rate=20.0)
    ev2 = EVDriver(model, pos=(5.0, 5.0), battery=80.0, charge_rate=20.0)

    ev1.mode = "seeking"
    ev2.mode = "seeking"

    def arrive_ev1():
        ev1.start_action(DriveToStation(ev1, station))

    def arrive_ev2():
        ev2.start_action(DriveToStation(ev2, station))

    model.schedule_event(arrive_ev1, at=0.0)
    model.schedule_event(arrive_ev2, at=0.1)

    model.run_until(1.0)
    assert ev1.mode == "charging"
    assert ev2.mode == "queued"
    assert list(station.queue) == [ev2]

    # ev1 needed (100 - 60) / 20 = 2.0 time units, finishing at t=2.0 -> ev2 wakes and takes 1.0 -> finishes at t=3.0
    model.run_until(2.5)
    assert ev1.mode == "driving"
    assert ev2.mode == "charging"
    assert len(station.queue) == 0

    model.run_until(3.5)
    assert ev2.mode == "driving"
    assert model.completed_waits == 1
    assert model.total_wait_time > 1.5


def test_preemption_snapshots_position_and_stranding_halts_on_idle():
    """Low battery preempts cruising cleanly without teleporting, and stranded EV stays put."""
    model = EVChargingModel(
        scenario=EVChargingScenario(
            n_evs=0,
            n_stations=0,
            drain_rate=10.0,
            low_battery_threshold=50.0,
            rush_hour_interval=100.0,
            rng=2,
        )
    )
    station = ChargingStation(model, pos=(100.0, 0.0), capacity=1)
    ev = EVDriver(
        model,
        pos=(0.0, 0.0),
        battery=60.0,
        drain_rate=10.0,
        low_battery_threshold=50.0,
        speed=2.0,
    )
    model.schedule_event(ev.start_cruising, at=0.0)

    # At t=1.0, battery crosses 50.0 (after moving 1*2 = 2 units toward random waypoint)
    model.run_until(1.5)
    assert ev.mode == "seeking"
    assert isinstance(ev.current_action, DriveToStation)
    assert ev.current_action.station is station

    # Station is far away (100 units), so battery empties at t=6.0 -> stranded
    model.run_until(7.0)
    assert ev.mode == "stranded"
    assert ev.battery.value == 0.0
    assert ev.current_action is None
    stranded_pos = ev.position

    model.run_until(15.0)
    assert ev.mode == "stranded"
    assert ev.position == stranded_pos


def test_rush_hour_does_not_affect_charging_ev():
    """Flipping rush_hour changes driving rate but leaves charging rate untouched."""
    model = EVChargingModel(
        scenario=EVChargingScenario(
            n_evs=0,
            n_stations=0,
            drain_rate=4.0,
            charge_rate=20.0,
            rush_hour_interval=100.0,
            rng=3,
        )
    )
    station = ChargingStation(model, pos=(0.0, 0.0), capacity=1)
    ev = EVDriver(model, pos=(0.0, 0.0), battery=60.0, drain_rate=4.0, charge_rate=20.0)
    ev.mode = "seeking"

    def arrive_ev():
        ev.start_action(DriveToStation(ev, station))

    model.schedule_event(arrive_ev, at=0.0)

    model.run_until(0.5)
    assert ev.mode == "charging"
    model.set_rush_hour(True)
    # Remaining time = 1.5 -> completes at t=2.0 regardless of rush_hour
    model.run_until(1.5)
    assert abs(ev.battery.value - 90.0) < 1e-6

    model.run_until(2.1)
    assert ev.mode == "driving"
    # Battery drained 0.1 * (4.0 * 1.5) = 0.6 after completing at t=2.0
    assert abs(ev.battery.value - 99.4) < 1e-6

    # After charging back to 100.0, when_below re-arms (rush_hour drain=6.0 -> crosses 35 at 2 + 65/6 = 12.833)
    model.run_until(13.0)
    assert ev.mode in ("seeking", "charging")


def test_solara_app_renders():
    """The SolaraViz dashboard renders cleanly at t=0 and after stepping."""
    _, rc = solara.render(app.page, handle_error=False)
    try:
        app.model.run_for(10)
        _, rc2 = solara.render(app.page, handle_error=False)
        rc2.close()
    finally:
        rc.close()
