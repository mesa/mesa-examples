# Adaptive Pathways

## Summary

A town lies along a river that rises, but nobody knows how fast. It can raise the dike, pay households to protect their house, or wait. Households also act by themselves: they worry after a flood, and follow their friends.

When should the town do what? This example splits a running model at the moment of a decision, and goes on once for every option. That is the idea of [Dynamic Adaptive Policy Pathways](https://doi.org/10.1016/j.gloenvcha.2012.12.006): you don't choose a fixed plan, but a rule that says what to do when you see certain signs.

## How it works

`pathways` in `pathways.py` works with any Mesa model that can be copied. You give it a function that returns the options, or `None` if there is nothing to decide:

```python
def decide(model):
    if model.time == 30:
        return {"wait": wait, "subsidy": subsidise, "dike": raise_dike}


for path, model in pathways(RiverTown(rng=1), until=80, decide=decide):
    print(path, model.cost)
```

The branches are made with `copy.deepcopy`, and keep the same random numbers. So each one ends exactly like a run from the start with the same decisions, which `test_adaptive_pathways.py` checks.

## How to run

From the root of this repository, with Mesa 4:

```bash
pip install -r examples/adaptive_pathways/requirements.txt
python -m examples.adaptive_pathways.run
```

This takes about 10 seconds:

```

```

- **Always the same** is the best fixed choice.
- **The rule** estimates what each option will cost from the recent water levels, their trend, and how many houses are protected. It is learned from the branches of 200 towns, and tested on 200 others.
- **The best branch afterwards** looks even better, but no town can choose like that: it uses floods that still have to come. So don't report it as the result of adaptive planning.

The numbers of this model are made up, so they say nothing about real rivers.

## Files

- `agents.py`: the households
- `model.py`: the town, the river and the measures
- `pathways.py`: splits a run at every decision
- `run.py`: the analysis above
- `test_adaptive_pathways.py`: compares branches with full runs
