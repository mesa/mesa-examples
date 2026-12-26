"""Regression tests for ending a run."""

import pytest
from virus_antibody.agents import AntibodyAgent, VirusAgent
from virus_antibody.model import VirusAntibodyModel


@pytest.mark.parametrize("extinct", [AntibodyAgent, VirusAgent])
def test_run_ends_when_one_side_is_dead(extinct):
    """The run should end in the step where a population has died out."""
    model = VirusAntibodyModel(rng=42)
    model.agents_by_type[extinct].do("remove")
    model.run_for(10)

    assert model.stopped
    assert model.time == 1


def test_run_ends_with_too_many_agents():
    """The run should end once a population is larger than 200."""
    model = VirusAntibodyModel(rng=42, initial_viruses=250)
    model.run_for(10)

    assert model.stopped
    assert model.time == 1
