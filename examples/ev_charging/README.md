# Event-Driven EV Charging Network

## Summary

This example demonstrates Mesa 4's event-driven **continuous states** (`mesa.experimental.states`) and **interruptible actions** (`mesa.experimental.actions`) working together with **no `step()` agent logic**.

- **`ContinuousState` & reactive rates:** Each `EVDriver`'s `battery` is a continuous trajectory whose rate reacts automatically to `agent.mode` (`driving`/`seeking`, `charging`, `queued`, `stranded`) and the model's `Observable` `rush_hour` flag.
- **Declarative `Threshold` transitions:** `_low_battery` triggers `seek_station()` at the exact fractional timestamp battery crosses `low_battery_threshold`, and `_empty_battery` triggers `become_stranded()` if battery drains to `0.0` before reaching a charger.
- **Timed `Action`s, preemption & `start_requirements`:**
  - `DriveToWaypoint` and `DriveToStation` compute travel duration from Euclidean distance and interpolate live `(x, y)` coordinates via `action.progress`.
  - `_low_battery` preempts `DriveToWaypoint` via `interrupt_for(DriveToStation(...))`, snapshotting exact position in `on_stop()`.
  - `Charge` guards charger ports using `start_requirements=lambda _: station.available_ports > 0`: if free, it docks and charges deterministically to `100.0%`; if full, `ActionState.FAILED` triggers `on_fail()`, queuing the EV until `station.release_ev()` frees a port and wakes the next queued EV.
  - `EVDriver.on_idle()` chains cruising trips and transitions completed station arrivals to `Charge`, while guarding against `"queued"` and `"stranded"` modes.

`EVChargingModel.step()` exists solely to sample `DataCollector` metrics for `SolaraViz` plots. Removing `step()` leaves all simulation timestamps and outcomes unchanged.

## How to Run

From this folder:

```bash
solara run app.py
```

Or run headless:

```bash
python model.py
```
