"""Regression tests for event-scheduled growth in HexSnowflake."""

from unittest.mock import patch

from hex_snowflake.cell import Cell
from hex_snowflake.model import HexSnowflake


def test_first_tick_activates_all_six_center_neighbors():
    """After one tick, all six neighbors of the center cell become alive synchronously."""
    model = HexSnowflake(width=10, height=10)
    center = model.grid[(5, 5)].agents[0]
    expected_ring = {a.cell.coordinate for a in center.cell.neighborhood.agents}

    assert sum(a.is_alive for a in model.agents) == 1

    model.run_for(1)
    alive_coords = {a.cell.coordinate for a in model.agents if a.is_alive}
    assert alive_coords == {center.cell.coordinate} | expected_ring


def test_cells_with_two_live_neighbors_stay_dead():
    """On tick 2, only cells touching exactly one live cell activate; shared neighbors stay dead."""
    model = HexSnowflake(width=10, height=10)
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
    """Cells are never evaluated again, also not on later ticks."""
    with patch.object(
        Cell, "evaluate", autospec=True, side_effect=Cell.evaluate
    ) as evaluate:
        model = HexSnowflake(width=10, height=10)
        model.run_for(15)

    evaluated = [call.args[0] for call in evaluate.call_args_list]
    assert evaluated
    assert len(evaluated) == len(set(evaluated))
