"""Regression tests for termite model construction."""

import pytest
from termites.model import TermiteModel


def test_too_many_termites_raises():
    """More termites than grid cells is rejected with a clear error."""
    with pytest.raises(ValueError, match="grid cells"):
        TermiteModel(num_termites=200, width=10, height=10)
