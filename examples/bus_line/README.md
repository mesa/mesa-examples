# Bus Line Model (Scheduled Motion and Actions Example)

## Summary

A bus runs a loop of stops while passengers arrive at random and board through its door. The model is event-driven throughout: the bus's motion is a sequence of scheduled events, and boarding is a timed, interruptible action.

**The bus** moves the way the tram in Mesa's [Tram Route Model](https://github.com/mesa/mesa/tree/main/mesa/examples/experimental/tram_model) does. It accelerates away from a stop, coasts at cruise speed and brakes to a stop, with constant acceleration in each phase. When it departs, it works out the segment's peak speed and schedules the moments at which it starts coasting, starts braking and arrives. Its `position` and `speed` are properties computed from the time since the last change of motion, so they are exact at any moment without being updated on every tick. At each stop it opens its doors for a fixed dwell time, and when that time is up it leaves, whether or not everyone has boarded.

**Passengers** arrive at each stop as a Poisson stream, each arrival scheduling the next one. Boarding is an `Action` that takes a fixed time per passenger, and only one passenger fits through the door at a time:

```python
class Board(Action):
    def __init__(self, passenger, bus, duration):
        super().__init__(
            passenger,
            duration=duration,
            completion_requirements=lambda p: bus.doors_open_at == p.origin,
        )
```

When a boarding completes, the next waiting passenger steps into the door. When the dwell time runs out, the bus interrupts the passenger in the door (`on_interrupt` puts them back in the queue) and everyone still waiting is left behind until the next lap. The completion requirement re-checks that the doors are open when the boarding time is up, so a boarding that ends at the very moment the bus leaves does not count.

This makes the trade-off at the heart of bus scheduling visible: a short dwell keeps the bus moving but leaves passengers behind at busy stops, and a long one carries more passengers per lap but makes every lap slower. Try the dwell time, boarding time and arrival rate sliders and watch the "Left behind" curve.

As in the tram model, the model's `step` only samples data for the plots. The bus and the passengers need no per-step logic: position and speed are computed when they are read, the changes of motion are scheduled events, and boarding completes or is interrupted on the event queue.

## How to Run

Install Mesa with recommended dependencies:

```
pip install -U --pre "mesa[rec]"
```

Then run the example:

```
solara run app.py
```

Open the displayed local URL in your browser.

To run the model for half an hour of simulated time without visualization:

```
python model.py
```

## Files

* `model.py`: The `BusLine` model and its `BusLineScenario`.
* `agents.py`: The `Bus` agent with its scheduled motion, the `Passenger` agent, and the `Board` action.
* `app.py`: The interactive visualization.

## Further Reading

The actions live in `mesa.experimental.actions`, which is experimental and can change without deprecation. This example was updated against Mesa `main` at commit `8a4b9c7` (2026-12-27).
