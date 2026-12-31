"""Split runs of the river town, and learn from the branches when to do what."""

import numpy as np

from examples.adaptive_pathways.model import RiverTown, raise_dike, subsidise, wait
from examples.adaptive_pathways.pathways import pathways

END = 80
OPTIONS = {"wait": wait, "subsidy": subsidise, "dike": raise_dike}


def new_town(seed):
    """Create a town with a trend that nobody knows."""
    trend = np.random.default_rng(seed).uniform(0, 0.02)
    return RiverTown(trend=trend, rng=seed)


def after_a_flood(model):
    """After every bad flood, choose between the measures that are left."""
    if model.damage < 60:
        return None
    options = {}
    if not model.subsidy:
        options["subsidy"] = subsidise
    if model.dike < 2:
        options["dike"] = raise_dike
    return options


def split_in_year_30(seeds):
    """Return what each town saw in year 30, and what every option cost in the end."""
    signposts, costs = [], []

    def decide(model):
        if model.time == 30:
            signposts.append(model.signposts())
            return OPTIONS

    for seed in seeds:
        cost = {
            path[0][1]: model.cost
            for path, model in pathways(new_town(seed), END, decide)
        }
        costs.append([cost[name] for name in OPTIONS])
    return np.array(signposts), np.array(costs)


def terms(signposts):
    """Return the terms of a quadratic regression."""
    return np.column_stack([np.ones(len(signposts)), signposts, signposts**2])


if __name__ == "__main__":
    print("One town, split after every bad flood:")
    for path, model in pathways(new_town(9), END, after_a_flood):
        steps = ", ".join(f"{name} in year {time:.0f}" for time, name in path)
        print(f"  {steps}: cost {model.cost:.0f}")

    # Learn what every option costs from what a town can see in year 30
    signposts, costs = split_in_year_30(range(200))
    weights = np.linalg.lstsq(terms(signposts), costs, rcond=None)[0]
    fixed = costs.mean(axis=0).argmin()

    # Then choose for towns that weren't used to learn from
    signposts, costs = split_in_year_30(range(1000, 1200))
    choice = (terms(signposts) @ weights).argmin(axis=1)
    print("Average cost of 200 other towns, if in year 30 they choose:")
    print(f"  always {list(OPTIONS)[fixed]}: {costs[:, fixed].mean():.0f}")
    print(f"  with the rule: {costs[np.arange(200), choice].mean():.0f}")
    print(f"  the best branch afterwards: {costs.min(axis=1).mean():.0f}")
