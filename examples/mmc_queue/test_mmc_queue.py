"""Tests for the M/M/c queue example."""

from unittest.mock import Mock

from examples.mmc_queue.model import MMcQueue


def test_server_utilization_includes_unfinished_service():
    """Count only the busy time elapsed by each observation, even across runs."""
    model = MMcQueue(n_servers=2, rng=42)
    # Alternate service durations and interarrival times. The servers are busy
    # over [0, 4] and [1, 3], with no further arrivals until time 11.
    model.rng = Mock()
    model.rng.exponential.side_effect = [4.0, 1.0, 2.0, 10.0]

    assert model.server_utilization == 0.0
    model.run_until(2)
    assert model.server_utilization == 3 / 4
    model.run_until(3)
    assert model.server_utilization == 5 / 6
    model.run_until(5)
    assert model.server_utilization == 6 / 10
