# Predator Stalking

## Summary

One predator hunts grazing prey in a square field. This is idea 4 of
[issue #492](https://github.com/mesa/mesa-examples/issues/492): stalk, chase and flee as
timed actions, with `should_interrupt` and a callable priority deciding who runs when.

- The predator rests, picks the nearest prey and **stalks** it until the gap is at most 5 units.
- It then **chases** in short sprints. A sprint that ends within 1.5 units is a catch.
  After `max_sprints` without a catch it gives up and rests.
- Prey **graze** until the threat is high enough, then **flee**. The priority of `Flee` is the
  prey's flight distance minus the gap at the moment the flight is proposed, and `Graze` has
  priority zero. Shy prey have a flight distance of 5, bold prey of 2.5.

## How it works

Nothing is decided in `step()`, which only schedules the data collection. Actions end, `on_idle` picks the next
one, and every new stalk or sprint asks the prey to reconsider. Because `Move.on_stop` saves the
distance already covered, an interrupted action leaves the agent where it actually got to.

Once no prey is left, the run stops at the next sample. Distances are only checked at these decision points, so a threshold can be crossed a moment
before anyone reacts.

## How to run

Built against Mesa 4.0.0a3.dev, commit
[31c646ec](https://github.com/mesa/mesa/commit/31c646ecb7cd2701c973def3f5c99c279d859f4b)
(the actions API is experimental).

```bash
pip install -r requirements.txt
python model.py       # prints a short trace
solara run app.py     # interactive view
```

In the app the predator is a triangle, shy prey are circles and bold prey are squares. Color shows
the current action. Change the fraction of shy prey with a fixed seed, press **Reset** and compare
catches and give-ups.

## Files

- `agents.py`: predator, prey, their actions and the interruption rule
- `model.py`: the field, the population and data collection
- `app.py`: SolaraViz page
- `test_predator_stalking.py`: tests for interruption, temperament, stalk and chase, seeding
