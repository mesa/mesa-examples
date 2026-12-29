"""Regression tests for scheduled antibody recovery."""

from unittest.mock import patch

import numpy as np
import pytest
from virus_antibody.agents import AntibodyAgent, VirusAgent
from virus_antibody.model import VirusAntibodyModel


@pytest.fixture
def encounter():
    """Place an antibody and an unfamiliar virus within reach of each other."""
    model = VirusAntibodyModel(
        rng=42,
        initial_antibody=1,
        initial_viruses=1,
        antibody_duplication_rate=0,
        virus_duplication_rate=0,
    )
    antibody = model.agents_by_type[AntibodyAgent][0]
    virus = model.agents_by_type[VirusAgent][0]
    antibody.position = virus.position = (10, 10)
    return model, antibody, virus


def test_recovery_preserves_the_number_of_skipped_activations(encounter):
    model, antibody, virus = encounter
    model.run_for(1)
    assert antibody.health == 1

    # Keep the virus out of sight so the antibody can move freely on recovery.
    virus.position = (60, 60)
    position = antibody.position.copy()
    for _ in range(antibody.ko_timeout):
        model.run_for(1)
        np.testing.assert_array_equal(antibody.position, position)

    assert antibody.target is None
    model.run_for(1)
    assert not np.array_equal(antibody.position, position)


def test_fatal_knockout_does_not_schedule_recovery(encounter):
    model, antibody, virus = encounter
    antibody.health = 1
    with patch.object(model, "schedule_event") as schedule_event:
        antibody.engage_virus(virus)
    schedule_event.assert_not_called()
    assert antibody not in model.agents
