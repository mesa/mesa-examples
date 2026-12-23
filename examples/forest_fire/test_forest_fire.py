"""Regression tests for event-scheduled fire spread in ForestFire."""

from unittest.mock import patch

from forest_fire.agent import TreeCell
from forest_fire.model import ForestFire


def test_fire_advances_one_column_per_step():
    """Each tree burns for one tick before igniting its neighbors and burning out."""
    model = ForestFire(width=5, height=1, density=1.0, rng=42)

    # Initial state at t=0: only x=0 is on fire.
    assert ForestFire.count_type(model, "On Fire") == 1
    assert ForestFire.count_type(model, "Burned Out") == 0
    assert ForestFire.count_type(model, "Fine") == 4

    for tick in range(1, 5):
        model.step()
        assert not model.stopped
        assert ForestFire.count_type(model, "Burned Out") == tick
        assert ForestFire.count_type(model, "On Fire") == 1
        assert ForestFire.count_type(model, "Fine") == 4 - tick

    # Final tree burns out on tick 5 and halts the model.
    model.step()
    assert model.stopped
    assert ForestFire.count_type(model, "Burned Out") == 5
    assert ForestFire.count_type(model, "On Fire") == 0
    assert ForestFire.count_type(model, "Fine") == 0

    df = model.datacollector.get_model_vars_dataframe()
    assert list(df["Burned Out"]) == [0, 1, 2, 3, 4, 5]
    assert list(df["On Fire"]) == [1, 1, 1, 1, 1, 0]


def test_shared_neighbor_only_schedules_one_burn():
    """Igniting a tree from multiple burning neighbors schedules burn only once."""
    model = ForestFire(width=2, height=2, density=1.0, rng=42)
    with patch.object(
        model, "schedule_event", wraps=model.schedule_event
    ) as schedule_event:
        model.step()

    # Only the two column-1 trees should be newly scheduled (once each).
    assert schedule_event.call_count == 2
    assert ForestFire.count_type(model, "Burned Out") == 2
    assert ForestFire.count_type(model, "On Fire") == 2


def test_unreachable_trees_stay_fine_without_scheduling_events():
    """A firebreak stops spread and leaves unreachable trees unburned."""
    model = ForestFire(width=3, height=1, density=0.0, rng=42)
    left = TreeCell(model, model.grid[(0, 0)])
    right = TreeCell(model, model.grid[(2, 0)])
    left.ignite()

    model.step()
    assert left.condition == "Burned Out"
    assert right.condition == "Fine"
    assert model.stopped


def test_run_for_stops_when_fire_is_out():
    """run_for() stops immediately once no trees remain on fire."""
    model = ForestFire(width=5, height=1, density=1.0, rng=42)
    model.run_for(50)

    assert model.stopped
    assert model.time == 5
    assert len(model.datacollector.get_model_vars_dataframe()) == 6


def test_run_for_and_step_produce_identical_history():
    """Advancing with run_for() matches stepping one tick at a time."""
    stepped = ForestFire(width=20, height=20, density=0.65, rng=42)
    for _ in range(10):
        stepped.step()

    ran = ForestFire(width=20, height=20, density=0.65, rng=42)
    ran.run_for(10)

    assert stepped.datacollector.get_model_vars_dataframe().equals(
        ran.datacollector.get_model_vars_dataframe()
    )
