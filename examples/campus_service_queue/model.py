"""A campus service desk with event-driven, adaptive student patience."""

from math import isfinite

from mesa import Model
from mesa.time import Priority

if __package__:
    from .agents import Student
else:
    from agents import Student


class CampusServiceQueue(Model):
    """A single service desk with a first-in, first-out waiting queue.

    Time is measured in minutes, and patience in abstract units. All students
    start with the same patience. A student with k students ahead in the
    waiting queue loses 1 + impatience * k units of patience per minute.
    """

    def __init__(
        self,
        n_students=40,
        arrival_interval=1.5,
        service_time=3.0,
        initial_patience=8.0,
        impatience=0.5,
        rng=None,
    ):
        super().__init__(rng=rng)
        if not isinstance(n_students, int) or n_students < 1:
            raise ValueError("n_students must be a positive integer")
        for name, value in (
            ("arrival_interval", arrival_interval),
            ("service_time", service_time),
            ("initial_patience", initial_patience),
        ):
            if not isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be positive and finite")
        if not isfinite(impatience) or impatience < 0:
            raise ValueError("impatience must be non-negative and finite")

        self.n_students = n_students
        self.arrival_interval = arrival_interval
        self.service_time = service_time
        self.initial_patience = initial_patience
        self.impatience = impatience

        self.waiting = []
        self.in_service = None
        self.arrived = 0
        self.served = 0
        self.abandoned = 0
        # Departure records: (student ID, arrival time, departure time, outcome).
        self.departures = []
        # Plot samples: (time, waiting, served, abandoned), taken only at events.
        self.history = [(0.0, 0, 0, 0)]

        self.schedule_event(self.arrive, at=0)

    def arrive(self):
        """Create a student and schedule the next arrival."""
        self.arrived += 1
        self.waiting.append(Student(self))
        self.start_next()
        self.update_queue()
        self.record_history()

        if self.arrived < self.n_students:
            self.schedule_event(self.arrive, at=self.arrived * self.arrival_interval)

    def start_next(self):
        """Start the first waiting student's service if the desk is free."""
        if self.in_service is None and self.waiting:
            student = self.waiting.pop(0)
            student.start_service()
            self.in_service = student
            # Service wins if it becomes available exactly as patience expires.
            self.schedule_event(
                self.finish_service, after=self.service_time, priority=Priority.HIGH
            )

    def finish_service(self):
        """Complete service and offer the desk to the next student."""
        student = self.in_service
        self.in_service = None
        self.served += 1
        self.departures.append(
            (student.unique_id, student.arrival_time, self.time, "served")
        )
        student.remove()
        self.start_next()
        self.update_queue()
        self.record_history()

    def abandon(self, student):
        """Remove an impatient student and update the remaining queue."""
        self.waiting.remove(student)
        self.abandoned += 1
        self.departures.append(
            (student.unique_id, student.arrival_time, self.time, "abandoned")
        )
        student.remove()
        self.update_queue()
        self.record_history()

    def update_queue(self):
        """Change waiting rates only when the queue changes."""
        for people_ahead, student in enumerate(self.waiting):
            student.update_patience(people_ahead)

    def record_history(self):
        """Keep a snapshot after each queue event for visualization."""
        self.history.append((self.time, len(self.waiting), self.served, self.abandoned))


if __name__ == "__main__":
    model = CampusServiceQueue(rng=42)
    model.run_until(150)
    print(f"Arrived: {model.arrived}")
    print(f"Served: {model.served}")
    print(f"Abandoned: {model.abandoned}")
