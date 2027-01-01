"""Agents for the Elevator Bank model."""

import math

from mesa import Agent, Model


class Call:
    """A request for a car to come to a floor.

    Attributes:
        floor (int): The floor the call was made from.
        placed_at (float): Model time at which the button was pressed.
    """

    def __init__(self, floor: int, placed_at: float) -> None:
        """Create a call for `floor` placed at time `placed_at`."""
        self.floor = floor
        self.placed_at = placed_at


class ElevatorCar(Agent):
    """One car in the bank.

    As in the tram example, each phase of a trip has a constant acceleration,
    so ``height`` and ``velocity`` are computed in closed form from the state at
    the last change, and the next phase is scheduled as an event. Re-targeting
    a cruising car only moves its brake event.

    Attributes:
        acceleration (float): Signed acceleration, m/s^2. Positive is up.
        target_floor (int | None): Floor the car is heading for, if any.
        doors_open (bool): Whether the car is standing with its doors open.
        served (int): Number of calls answered so far.
    """

    def __init__(
        self,
        model: Model,
        floor_height: float = 3.5,
        max_speed: float = 2.5,
        acceleration_rate: float = 1.0,
        door_time: float = 8.0,
        start_floor: int = 0,
    ) -> None:
        """Create a car parked at `start_floor`.

        Args:
            model (Model): The model that owns the car.
            floor_height (float, optional): Distance between floors, m.
            max_speed (float, optional): Cruise speed, m/s.
            acceleration_rate (float, optional): Acceleration and braking
                rate, m/s^2.
            door_time (float, optional): Seconds spent at a floor with the
                doors open before the car is free again.
            start_floor (int, optional): Floor the car starts on.
        """
        super().__init__(model)
        self.floor_height = floor_height
        self.max_speed = max_speed
        self.acceleration_rate = acceleration_rate
        self.door_time = door_time

        self.target_floor: int | None = None
        self.doors_open = False
        self.served = 0

        self._height = start_floor * floor_height
        self._velocity = 0.0
        self._since = model.time
        self.acceleration = 0.0
        self._brake_event = None

    # --- kinematics --------------------------------------------------------

    @property
    def velocity(self) -> float:
        """Signed speed in m/s at the current model time. Positive is up."""
        return self._velocity + self.acceleration * (self.model.time - self._since)

    @property
    def height(self) -> float:
        """Height above the ground floor in meters at the current model time."""
        elapsed = self.model.time - self._since
        return self._height + (self._velocity + self.velocity) * elapsed / 2

    def _change_acceleration(self, acceleration: float) -> None:
        self._height, self._velocity = self.height, self.velocity
        self._since = self.model.time
        self.acceleration = float(acceleration)

    # --- read-only helpers -------------------------------------------------

    @property
    def idle(self) -> bool:
        """True when the car has no target and its doors are closed."""
        return self.target_floor is None and not self.doors_open

    @property
    def moving(self) -> bool:
        """True while the car is travelling between floors."""
        return self.target_floor is not None and not self.doors_open

    @property
    def direction(self) -> int:
        """+1 travelling up, -1 travelling down, 0 when stopped."""
        velocity = self.velocity
        if velocity > 0 or (velocity == 0 and self.acceleration > 0):
            return 1
        if velocity < 0 or (velocity == 0 and self.acceleration < 0):
            return -1
        return 0

    @property
    def floor(self) -> float:
        """Current height expressed in floors (fractional while moving)."""
        return self.height / self.floor_height

    def height_of(self, floor: int) -> float:
        """Height of `floor` above the ground floor."""
        return floor * self.floor_height

    def distance_to(self, floor: int) -> float:
        """Straight-line distance from the car to `floor`, in meters."""
        return abs(self.height_of(floor) - self.height)

    def can_stop_at(self, floor: int) -> bool:
        """Whether a cruising car can still come to rest exactly at `floor`.

        The car must be coasting at cruise speed, the floor must lie ahead in
        the direction of travel, and the distance left to it must exceed the
        braking distance from the current speed. This model only re-targets
        cruising cars, which keeps the dispatch rule simple.
        """
        if not self.moving or self.acceleration != 0.0:
            return False
        remaining = (self.height_of(floor) - self.height) * self.direction
        braking = self.velocity**2 / (2.0 * self.acceleration_rate)
        return remaining > braking + 1e-9

    # --- trip planning -----------------------------------------------------

    def peak_speed(self, distance: float) -> float:
        """Top speed reached on a trip of `distance` meters from rest.

        A long trip reaches the cruise speed; a short one is triangular and
        turns around at ``sqrt(a * d)`` with equal acceleration and braking.
        """
        return min(self.max_speed, math.sqrt(self.acceleration_rate * distance))

    def go_to(self, floor: int) -> None:
        """Start, or re-plan, a trip to `floor`.

        Called for a car at rest to depart, and for a cruising car whenever a
        new call appears ahead of it that it can still stop for. In the second
        case only the brake event moves.
        """
        target = self.height_of(floor)
        if not self.moving and abs(target - self.height) < 1e-9:
            # Called from the floor the car is already on: just open the doors.
            self.target_floor = floor
            self.model.schedule_event(self.arrive, after=0.0)
            return

        was_moving = self.moving
        self.target_floor = floor
        if was_moving:
            self._schedule_brake()
            return

        direction = 1 if target > self.height else -1
        peak = self.peak_speed(abs(target - self.height))
        accelerate_for = peak / self.acceleration_rate
        self._change_acceleration(direction * self.acceleration_rate)
        if peak == self.max_speed:
            self.model.schedule_event(self.start_coasting, after=accelerate_for)
        else:
            self._brake_event = self.model.schedule_event(
                self.brake, after=accelerate_for
            )

    def _schedule_brake(self) -> None:
        """Schedule braking for the current target, replacing an earlier one."""
        if self._brake_event is not None:
            self._brake_event.cancel()
        speed = abs(self.velocity)
        braking = speed**2 / (2 * self.acceleration_rate)
        coast_for = (self.distance_to(self.target_floor) - braking) / speed
        self._brake_event = self.model.schedule_event(
            self.brake, after=max(0.0, coast_for)
        )

    # --- trip phases -------------------------------------------------------

    def start_coasting(self) -> None:
        """Hold the cruise speed until it is time to brake."""
        self._change_acceleration(0.0)
        self._schedule_brake()

    def brake(self) -> None:
        """Decelerate towards the target floor."""
        self._brake_event = None
        self._change_acceleration(-self.direction * self.acceleration_rate)
        self.model.schedule_event(
            self.arrive, after=abs(self.velocity) / self.acceleration_rate
        )

    def arrive(self) -> None:
        """Come to rest at the target floor and open the doors."""
        floor = self.target_floor
        self._height = self.height_of(floor)
        self._velocity = self.acceleration = 0.0
        self._since = self.model.time
        self.target_floor = None
        self.doors_open = True
        self.served += self.model.calls_answered(self, floor)
        self.model.schedule_event(self.close_doors, after=self.door_time)

    def close_doors(self) -> None:
        """Close the doors and ask the dispatcher for the next job."""
        self.doors_open = False
        self.model.car_available(self)
