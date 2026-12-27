# Bucket Brigade

A production line that balances itself, without anyone planning who does which part of the work.

## Summary

Workers carry items along a line of stations. Each station fits one worker, and workers can't pass each other. When the last worker finishes an item, they walk back and take over the item of the worker behind them. That worker takes over the next item, and so on, until the first worker starts a new one. Walking back takes no time.

Bartholdi and Eisenstein (1996) show that if the workers are ordered from slowest to fastest, the points where items change hands settle by themselves. Every worker then does a share of the work in proportion to their speed. With enough stations, nobody has to wait and the output is as high as it can be. In other orders, fast workers can get stuck behind slow ones.

![Plots of the app for workers with speeds 1, 2 and 3, from the start to the end of the line](bucket_brigade.png)

## What to Try

* Run the default order, `1, 2, 3`, and see how quickly the items change hands at the balance points.
* Choose `3, 2, 1` and press Reset. The same workers finish about half as many items. The first two workers move in small steps, because they often wait for the slow worker in front.
* Try the other orders. Slowest to fastest always works, but it isn't the only order that does.
* Choose `1, 1.1, 1.2`. The line still balances, but it takes longer if the speeds are almost the same.
* Go back to `1, 2, 3` and use only 3 stations. Workers now have to wait for each other even in the best order, and the output is about 88% of the maximum.

## Mesa Features

This example uses the experimental [actions](https://mesa.readthedocs.io/latest/tutorials/13_agent_actions.html), and shows how agents can pass unfinished work to each other:

* Processing an item at a station is an `Action`. Its duration follows from the work that is left and the speed of the worker.
* Taking over an item interrupts the action of the worker behind. `on_progress` stores the work done on the item, so the next worker starts an action for only the rest.
* `on_complete` lets the worker go on to the next station.
* The model has no `step` method. Everything happens at the exact time an action ends.

An interrupt at the exact time an action ends completes the action instead, and the worker goes on to the next station. `Worker.stop_working` takes this into account.

## How to Run

Install the requirements, from this folder:

```bash
pip install -r requirements.txt
```

Run the interactive app:

```bash
solara run app.py
```

Or compare all orders of three workers with the theory:

```bash
python model.py
```

```
Speeds        Output      Last takeovers      Balance points
1, 2, 3       100.0%        0.167, 0.500        0.167, 0.500
1, 3, 2       100.0%        0.163, 0.658        0.167, 0.667
2, 1, 3       100.0%        0.333, 0.500        0.333, 0.500
2, 3, 1        54.3%        0.050, 0.125        0.333, 0.833
3, 1, 2        92.3%        0.412, 0.838        0.500, 0.667
3, 2, 1        54.3%        0.075, 0.125        0.500, 0.833
```

The output is a share of the maximum, which is reached if nobody ever waits. A position is the share of all the work on an item that is done. In the last three orders the takeovers never settle, so the values shown are only a snapshot.

## Files

* [agents.py](agents.py): The `Worker`, the `Item` they carry and the `ProcessItem` action.
* [model.py](model.py): The `BucketBrigade` model, its scenario and the balance points from the theory.
* [app.py](app.py): The interactive app.

## Further Reading

* Bartholdi, J. J., & Eisenstein, D. D. (1996). [A production line that balances itself](https://ideas.repec.org/a/inm/oropre/v44y1996i1p21-34.html). *Operations Research*, 44(1), 21–34.
* [Bucket brigades](https://www2.isye.gatech.edu/~jjb/bucket-brigades.html), a website by the authors with more background.
