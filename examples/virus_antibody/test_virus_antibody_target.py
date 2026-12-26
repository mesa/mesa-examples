"""Regression test for how an antibody picks a virus to chase."""

from virus_antibody.agents import AntibodyAgent, VirusAgent
from virus_antibody.model import VirusAntibodyModel


def test_antibody_targets_the_closest_virus_in_sight():
    model = VirusAntibodyModel(
        rng=42,
        initial_antibody=1,
        initial_viruses=2,
        antibody_duplication_rate=0,
        virus_duplication_rate=0,
    )
    antibody = model.agents_by_type[AntibodyAgent][0]
    far_virus, near_virus = model.agents_by_type[VirusAgent]
    # Both viruses are within sight_range, the first one created is further away.
    antibody.position = (50, 50)
    far_virus.position = (58, 50)
    near_virus.position = (50, 52)

    antibody.step()

    assert antibody.target() is near_virus
