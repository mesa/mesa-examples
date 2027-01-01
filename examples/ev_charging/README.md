# Event-Driven EV Charging Network

## Summary

This example demonstrates Mesa 4's event-driven **continuous values** (`mesa.experimental.continuous_values`) and **interruptible actions** (`mesa.experimental.actions`) working together with **no `step()` agent logic**.

- **`ContinuousValue` & explicit rate updates:** Each `EVDriver`'s `battery` is a `ContinuousValue` whose `.rate` updates cleanly via `EVDriver.mode` (`driving`/`seeking`, `charging`, `queued`, `stranded`) and `EVChargingModel.set_rush_hour()`, while `.value` extrapolates live at any model time.
- **Declarative `when_below` thresholds:** `battery.when_below(low_battery_threshold, self.seek_station)` triggers station seeking at the exact fractional timestamp battery crosses the threshold (or immediately if created past the limit), and `battery.when_below(0.0, self.become_stranded)` halts travel if battery empties before reaching a charger.
- **Timed `Action`s, preemption & `start_requirements`:**
  - `DriveToWaypoint` and `DriveToStation` compute travel duration from Euclidean distance and interpolate live `(x, y)` coordinates via `action.progress`.
  - Low battery preempts `DriveToWaypoint` via `interrupt_for(DriveToStation(...))`, snapshotting exact position in `on_stop()`.
  - `Charge` guards charger ports using `start_requirements=lambda _: station.available_ports > 0`: if free, it docks and charges deterministically to `100.0%`; if full, `ActionState.FAILED` triggers `on_fail()`, queuing the EV until `station.release_ev()` frees a port and wakes the next queued EV.
  - `DriveToStation.on_complete()` hands off directly to `Charge`, keeping `EVDriver.on_idle()` focused on cruising while guarding against `"queued"` and `"stranded"` modes.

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
