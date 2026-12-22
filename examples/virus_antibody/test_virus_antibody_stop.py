"""Regression tests for ending a run."""

import pytest
from virus_antibody.agents import AntibodyAgent, VirusAgent
from virus_antibody.model import VirusAntibodyModel


@pytest.mark.parametrize(
    "extinct, message",
    [
        (AntibodyAgent, "All antibodies are dead"),
        (VirusAgent, "All viruses are dead"),
    ],
)
def test_run_ends_when_one_side_is_dead(extinct, message, capsys):
    """The run should end in the step where a population has died out."""
    model = VirusAntibodyModel(rng=42)
    model.agents_by_type[extinct].do("remove")
    model.run_for(10)

    assert model.stopped
    assert model.time == 1
    assert capsys.readouterr().out.splitlines() == [message]


def test_run_ends_with_too_many_agents(capsys):
    """The run should end once a population is larger than 200."""
    model = VirusAntibodyModel(rng=42, initial_viruses=250)
    model.run_for(10)

    assert model.stopped
    assert model.time == 1
    assert capsys.readouterr().out.splitlines() == [
        "Too many agents, stopping the simulation"
    ]
