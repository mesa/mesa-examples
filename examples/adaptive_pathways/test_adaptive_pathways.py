from examples.adaptive_pathways.model import RiverTown, raise_dike, subsidise, wait
from examples.adaptive_pathways.pathways import pathways

OPTIONS = {"wait": wait, "subsidy": subsidise, "dike": raise_dike}


def test_branches_equal_full_runs():
    """Every branch should end like a run from the start with the same decisions."""

    def decide(model):
        return OPTIONS if model.time in (20, 40) else None

    branches = dict(pathways(RiverTown(trend=0.02, rng=1), 60, decide))
    assert len(branches) == 9

    for path, branch in branches.items():
        model = RiverTown(trend=0.02, rng=1)
        for time, name in path:
            model.run_until(time)
            OPTIONS[name](model)
        model.run_until(60)
        assert branch.cost == model.cost
        assert branch.random.getstate() == model.random.getstate()


def test_no_decision_gives_one_run():
    """Without anything to decide there should be a single branch."""
    ((path, model),) = pathways(RiverTown(rng=1), 10, lambda model: None)
    assert path == ()
    assert model.time == 10
