"""Regression tests for infection timing and activation order."""

from unittest.mock import patch

import pytest
from pathogen_outbreak.model import PathogenModel


@pytest.fixture
def neighbors():
    """Keep two citizens adjacent, with the infected citizen acting first."""
    model = PathogenModel(n=2, infn=1, width=2, height=1, rng=42)
    first, second = model.agents
    first.move_to(model.grid[(0, 0)])
    second.move_to(model.grid[(1, 0)])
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


def test_no_spread_after_resolution(neighbors):
    """A later neighbor cannot catch the infection on the recovery step."""
    model, first, second = neighbors
    with patch.object(model.random, "random", return_value=0.2):
        model.run_until(9)
    with patch.object(model.random, "random", return_value=0.9):
        model.step()
    assert first.state == "immune"
    assert second.state == "healthy"
