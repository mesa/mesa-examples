"""Regression tests for event-scheduled growth in HexSnowflake."""

from unittest.mock import patch

from hex_snowflake.model import HexSnowflake


def test_first_tick_activates_all_six_center_neighbors():
    """After one tick, all six neighbors of the center cell become alive synchronously."""
    model = HexSnowflake(width=10, height=10, rng=42)
    center = model.grid[(5, 5)].agents[0]
    expected_ring = {a.cell.coordinate for a in center.cell.neighborhood.agents}

    assert sum(a.is_alive for a in model.agents) == 1

    model.run_for(1)
    alive_coords = {a.cell.coordinate for a in model.agents if a.is_alive}
    assert alive_coords == {center.cell.coordinate} | expected_ring


def test_cells_with_two_live_neighbors_stay_dead():
    """On tick 2, only cells touching exactly one live cell activate; shared neighbors stay dead."""
    model = HexSnowflake(width=10, height=10, rng=42)
    model.run_for(1)

    ring1_alive = {a.cell.coordinate for a in model.agents if a.is_alive}
    expected_new = {
        a.cell.coordinate
        for a in model.agents
        if not a.is_alive and sum(n.is_alive for n in a.cell.neighborhood.agents) == 1
    }
    assert len(expected_new) == 6

    model.run_for(1)
    alive_after_tick2 = {a.cell.coordinate for a in model.agents if a.is_alive}
    assert alive_after_tick2 == ring1_alive | expected_new


def test_each_cell_is_evaluated_at_most_once():
    """Shared neighbors are scheduled only once and never re-evaluated on later ticks."""
    model = HexSnowflake(width=10, height=10, rng=42)
    center = model.grid[(5, 5)].agents[0]
    ring1 = list(center.cell.neighborhood.agents)
    outer_neighbors = {
        n
        for cell_agent in ring1
        for n in cell_agent.cell.neighborhood.agents
        if not n.is_alive and n not in ring1
    }

    with patch.object(
        model, "schedule_event", wraps=model.schedule_event
    ) as schedule_event:
        model.run_for(1)

    # Tick 1 schedules 6 activations (Priority.LOW) plus 1 evaluation per unique outer neighbor.
    assert schedule_event.call_count == 6 + len(outer_neighbors)


def test_step_by_step_matches_run_for():
    """Running 15 ticks in one call produces the exact same grid as 15 single-tick runs."""
    stepped = HexSnowflake(width=10, height=10, rng=42)
    for _ in range(15):
        stepped.run_for(1)

    batched = HexSnowflake(width=10, height=10, rng=42)
    batched.run_for(15)

    assert {a.cell.coordinate: a.state for a in stepped.agents} == {
        a.cell.coordinate: a.state for a in batched.agents
    }
