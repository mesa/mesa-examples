# Elevator Bank

A bank of elevator cars answering hall calls in a building, built on Mesa's experimental continuous states and run entirely in continuous time.

## Summary
Each phase of a trip has a constant acceleration, so a car's `height` and `velocity` are properties computed in closed form from the state at the last change, the same way the updated `tram_model` example in Mesa does it. A trip is a chain of scheduled events: start coasting at cruise speed, start braking, come to rest and open the doors. Nothing is polled per tick; `step()` only samples data for the plots and can be deleted without changing a single event time.

What this example adds over the tram is **reactive re-targeting**. Hall calls arrive as events on random floors. When a call lands on a floor ahead of a cruising car that can still stop there, the dispatcher sends that car to the new floor by cancelling its brake event and scheduling a new one for the nearer floor. The car stops at the nearer floor, and the floor it was originally heading for stays in the queue and is picked up afterwards. Calls on a floor no car can take wait in a FIFO queue and are handed to the next car that closes its doors.

### Mesa features demonstrated

| Feature | Usage |
|---|---|
| Closed form kinematics | `height` and `velocity` as properties of the state at the last acceleration change |
| Cancellable events | Re-targeting a cruising car cancels its brake event and schedules a new one |
| `schedule_event(after=...)` | Every trip phase, door closing, stochastic hall calls |
| `run_until` | Running the pure event-driven model to a target time |
| `Scenario` | Typed model parameters with a seed (`ElevatorScenario`) |
| `Recorder` + `track_agents` | Recording every car's height, velocity and acceleration |

## How to run
```bash
python model.py
```
Runs one hour of simulated time with two cars on twelve floors and prints how many calls were placed and answered, the mean wait, and where each car ended up.

```bash
solara run app.py
```
Opens the interactive app: a shaft view with each car at its current height and the floors with a waiting call marked, plus plots of the queue length and mean wait. Floors, cars, cruise speed, acceleration, door time and call rate are sliders.

## Files

| File | Description |
|---|---|
| `agents.py` | `ElevatorCar` (continuous states, thresholds, trip planning) and `Call` |
| `model.py` | `ElevatorBank` model and `ElevatorScenario`, with the dispatcher |
| `app.py` | Solara visualisation |

## Notes
- Acceleration and braking share one rate, so a short trip has a triangular speed profile that peaks at `sqrt(a·d)`; a long one cruises at `max_speed`.
- Only cruising cars are re-targeted. That is a choice in this model: a car at constant speed has a simple braking point, and it covers the common case.
- Requires a Mesa build with `mesa.experimental.data_collection.Recorder` (Mesa 4.0 development versions).
