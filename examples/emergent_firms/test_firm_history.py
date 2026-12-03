"""Regression tests for firm history collection."""

from emergent_firms.model import FirmModel, FirmScenario


def test_every_new_firm_gets_a_history_entry():
    """Firms born and dissolved in the same period must still be recorded."""
    model = FirmModel(scenario=FirmScenario(num_agents=50, rng=1))
    created = 0
    for _ in range(100):
        model.step()
        created += model.new_firms_count

    assert len(model.firm_history) == model.num_agents + created

    dissolved = [fid for step in model.dissolved_by_step for fid in step]
    assert all(fid in model.firm_history for fid in dissolved)
