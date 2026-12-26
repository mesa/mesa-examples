# Conway's Game Of "Life" on a hexagonal grid

## Summary

In this model, each dead cell will become alive if it has exactly one neighbor. Alive cells stay alive forever.


## How to Run

```bash
solara run app.py
```

## Files

* ``hex_snowflake/cell.py``: Defines the behavior of an individual cell (`DEAD` or `ALIVE`). When a cell activates, it schedules its dead neighbors to evaluate on the next tick via `schedule_event`, and cells with exactly one live neighbor activate synchronously at `Priority.LOW`.
* ``hex_snowflake/model.py``: Defines the model itself, initialized by activating one cell at the center.
* ``app.py``: Defines and launches the interactive visualization.

## Further Reading
[Explanation of how hexagon neighbors are calculated. (The method is slightly different for Cartesian coordinates)](http://www.redblobgames.com/grids/hexagons/#neighbors-offset)
