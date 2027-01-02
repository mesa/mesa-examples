# Campus Service Queue

A single campus service desk where students may leave if they lose patience while waiting.

## Summary

Students arrive at regular intervals and join a first-in, first-out queue. A
student who is waiting loses patience continuously. A student further back in
the queue loses patience faster: the loss rate per minute is
`1 + impatience * people_ahead`, where `people_ahead` counts only students in
the waiting queue. The student at the front loses one unit per minute.

When service finishes or another student leaves, the waiting students' rates
are updated to reflect their new positions. A student leaves at the exact
time their patience reaches zero. Starting service cancels the abandonment
threshold and stops patience loss. If a desk becomes free at exactly the
patience deadline, service takes priority.

This is a deliberately simple, deterministic model. The patience units and
rate formula illustrate the API rather than a fitted model of real students.

## What to Try

- Run with the default settings and observe students being served or leaving.
- Set impatience to zero. All waiting students now lose patience at the same
  rate, regardless of queue position.
- Increase the arrival interval or decrease the service time until students
  rarely need to wait.
- Pause the app while the queue is busy and inspect remaining patience. Resume
  it and watch the waiting rates change when the queue advances.

## Mesa Features

- [ContinuousValue](https://mesa.readthedocs.io/latest/apis/experimental.html#continuous-values)
  keeps track of each student's remaining patience.
- Assigning a new `rate` updates patience loss from the current time and
  reschedules its threshold automatically.
- `when_below(0, callback)` schedules abandonment without polling.
- `schedule_event()` schedules arrivals and service completions.
- No model-specific `step()` method is needed. The visualizations use queue
  event history and read the current patience directly; they do not change
  simulation behavior.

## How to Run

This example was built against Mesa commit
[`800b1a9`](https://github.com/mesa/mesa/commit/800b1a9ddc2d65b99307add34a98367f0a3fbecc).

From this folder, install the requirements:

```sh
pip install -r requirements.txt
solara run app.py
```

For a command-line run:

```sh
python model.py
```

The default 40-student run ends with 22 served and 18 abandoned.

From the mesa-examples repository root, run the deterministic tests:

```sh
python -m unittest examples.campus_service_queue.test_campus_service_queue
```

## Files

- `agents.py`: the Student agent and its adaptive patience threshold.
- `model.py`: the queue, arrivals, service and departures.
- `app.py`: an interactive queue and patience visualization.
- `test_campus_service_queue.py`: deterministic checks of timing, rate changes,
  simultaneous service and abandonment, conservation and split runs.
