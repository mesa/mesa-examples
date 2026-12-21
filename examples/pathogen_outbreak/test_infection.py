"""Regression tests for infection timing and activation order."""

from unittest.mock import patch

import pytest
from pathogen_outbreak.model import PathogenModel


@pytest.fixture
def neighbors():
    """Keep two citizens adjacent and infect the first one."""
    model = PathogenModel(n=2, infn=1, width=2, height=1, rng=42)
    first, second = model.agents
    return model, first, second


def test_infection_duration(neighbors):
    """Secondary infections resolve ten steps after transmission."""
    model, first, second = neighbors
    with patch.object(model.random, "random", return_value=0.9):
        model.step()
        assert second.state == "infected"
        model.run_until(9)
        assert first.state == "infected"
        model.step()
        assert first.state == "immune"
        assert second.state == "infected"
        model.step()
        assert second.state == "immune"


@pytest.mark.parametrize("reverse, expected", [(False, "healthy"), (True, "infected")])
def test_spread_on_recovery_step(neighbors, reverse, expected, monkeypatch):
    """Only neighbors acting before recovery can still catch the infection."""
    model, first, second = neighbors
    with patch.object(model.random, "random", return_value=0.2):
        model.run_until(9)

    def order(agents):
        if reverse:
            agents.reverse()

    monkeypatch.setattr(model.random, "shuffle", order)
    with patch.object(model.random, "random", return_value=0.9):
        model.step()
    assert first.state == "immune"
    assert second.state == expected


def test_last_infections_resolve_during_quarantine():
    """The final turn ends quarantine without moving the later citizen."""
    model = PathogenModel(
        n=4,
        infn=3,
        width=6,
        height=1,
        compliance=1,
        quarantine_threshold_strt=2,
        quarantine_threshold_stp=1,
        rng=42,
    )
    for citizen in model.agents:
        citizen.cell = None
    for x, citizen in zip((0, 1, 2, 5), model.agents, strict=True):
        citizen.move_to(model.grid[(x, 0)])

    last = model.agents[3]
    model.run_until(9)
    assert model.quarantine_status
    before = last.cell
    # Let all infected citizens act before the healthy one.
    with patch.object(model.random, "shuffle"):
        model.step()
    assert last.cell is before
    assert not model.running
    assert not model.quarantine_status
    data = model.datacollector.get_model_vars_dataframe()
    assert data["infected"].iloc[-1] == 0
    assert data["quarantine"].iloc[-1] == 0


def test_report_infections_at_end_of_step(neighbors):
    """The first recorded step includes infections acquired on that step."""
    model, _, _ = neighbors
    assert model.infected_count == 1
    with patch.object(model.random, "random", return_value=0.9):
        model.step()
    assert model.infected_count == 2
    data = model.datacollector.get_model_vars_dataframe()
    assert data["infected"].tolist() == [1, 2]
    assert data["healthy"].tolist() == [1, 0]


def test_full_grid():
    """Every citizen has a distinct cell even at maximum density."""
    model = PathogenModel(n=12, infn=2, width=3, height=4, rng=42)
    assert len({citizen.cell for citizen in model.agents}) == 12
    assert all(cell.capacity == 1 for cell in model.grid.all_cells.cells)


def test_invalid_population():
    with pytest.raises(ValueError, match="grid cells"):
        PathogenModel(n=7, width=3, height=2)
    with pytest.raises(ValueError, match="infn"):
        PathogenModel(n=3, infn=4)


@pytest.mark.parametrize(
    "spread, death, expected",
    [(0, 0, ["immune", "healthy"]), (1, 1, ["dead", "dead"])],
)
def test_probability_extremes(spread, death, expected):
    model = PathogenModel(
        n=2, infn=1, width=2, height=1, rng=42, spread_chance=spread, death_chance=death
    )
    model.run_for(11)
    assert [citizen.state for citizen in model.agents] == expected


@pytest.mark.parametrize("parameter", ["spread_chance", "death_chance"])
@pytest.mark.parametrize("value", [-0.01, 1.01])
def test_invalid_probability(parameter, value):
    with pytest.raises(ValueError, match=parameter):
        PathogenModel(**{parameter: value})


@pytest.mark.parametrize("infn, duration", [(0, 0), (1, 10)])
def test_stop_at_extinction(infn, duration):
    """No more movement or observations after the last infection resolves."""
    model = PathogenModel(n=5, infn=infn, spread_chance=0, rng=42)
    model.run_model()
    assert not model.running
    assert model.time == duration
    assert model.infected_count == 0
    positions = [citizen.cell for citizen in model.agents]
    model.run_for(5)
    assert [citizen.cell for citizen in model.agents] == positions
    assert len(model.datacollector.get_model_vars_dataframe()) == duration + 1
