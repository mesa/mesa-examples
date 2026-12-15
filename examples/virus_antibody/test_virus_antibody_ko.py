"""Regression coverage for event-driven knockout recovery."""

from types import SimpleNamespace

import numpy as np
import pytest
from mesa import Model
from mesa.experimental.continuous_space import ContinuousSpace
from virus_antibody.agents import AntibodyAgent


class MovementModel(Model):
    """Activate the test agent once per scheduled model step."""

    def step(self):
        self.agents.do("step")


@pytest.fixture
def antibody():
    model = MovementModel(rng=42)
    space = ContinuousSpace([[0, 10], [0, 10]], torus=True, random=model.random)
    return AntibodyAgent(model, space, duplication_rate=0, initial_position=(1, 1))


def test_recovery_preserves_the_number_of_skipped_activations(antibody):
    model = antibody.model
    # Trigger KO from within a scheduled step, just as in the example.
    opponent = SimpleNamespace(dna=[0, 1, 2])
    initial_position = antibody.position.copy()
    original_step = antibody.step

    def trigger_ko():
        antibody.step = original_step
        antibody.engage_virus(opponent)

    antibody.step = trigger_ko
    model.step()

    for _ in range(antibody.ko_timeout):
        model.step()
        np.testing.assert_array_equal(antibody.position, initial_position)

    assert antibody.target is None
    model.step()
    assert not np.array_equal(antibody.position, initial_position)


def test_fatal_knockout_does_not_schedule_recovery(antibody, monkeypatch):
    def unexpected_recovery(*args, **kwargs):
        pytest.fail("a removed agent should not schedule recovery")

    monkeypatch.setattr(antibody.model, "schedule_event", unexpected_recovery)
    antibody.health = 1
    antibody.engage_virus(SimpleNamespace(dna=[0, 1, 2]))
    assert antibody not in antibody.model.agents
