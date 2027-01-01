"""A predator and its prey in a square field."""

import numpy as np
from mesa.experimental.actions import Action, HasActions
from mesa.experimental.continuous_space import ContinuousSpaceAgent

STALK_RANGE = 5  # closer than this, the predator starts sprinting
CATCH_RANGE = 1.5


class Move(Action):
    """Travel in a straight line until the action stops or we hit a wall."""

    # progress is cumulative over resumed attempts, so remember what is applied
    applied = 0.0

    @property
    def position_now(self):
        point = self.agent.position + (self.progress - self.applied) * self.offset
        return np.clip(point, 0, self.agent.space.size)

    def on_stop(self):
        # Keep the part of the trip we made, even if we were interrupted.
        self.agent.position = self.position_now
        self.applied = self.progress


class Graze(Move):
    """Wander slowly while eating."""

    def __init__(self, prey):
        super().__init__(prey, duration=4)
        self.offset = prey.rng.uniform(-1, 1, size=2)


class Flee(Move):
    """Run directly away from the predator."""

    def __init__(self, prey):
        super().__init__(
            prey,
            duration=2,
            priority=lambda p: p.flight_distance - p.distance_to(p.model.predator),
        )

    def on_start(self):
        prey = self.agent
        away = prey.position - prey.model.predator.position_now
        distance = np.linalg.norm(away)
        self.offset = 5 * away / distance if distance else np.array([5.0, 0.0])


class Rest(Action):
    """Pause between hunts."""

    def __init__(self, predator):
        super().__init__(predator, duration=2.25)


class Stalk(Move):
    """Creep towards the prey."""

    def __init__(self, predator):
        super().__init__(predator, duration=1)
        self.offset = predator.towards_target(1.5)


class Chase(Move):
    """Sprint towards the last sighting of the prey."""

    def __init__(self, predator):
        super().__init__(predator, duration=0.5)
        self.offset = predator.towards_target(2)

    def on_complete(self):
        predator = self.agent
        predator.sprints += 1
        if predator.distance_to(predator.target) <= CATCH_RANGE:
            predator.target.remove()
            self.model.catches += 1
        elif predator.sprints >= self.model.max_sprints:
            self.model.give_ups += 1
        else:
            return
        predator.target = None


class Animal(HasActions, ContinuousSpaceAgent):
    """The space holds the last stop. Read position_now between stops."""

    @property
    def action_name(self):
        return self.current_action.name if self.is_busy else "Idle"

    @property
    def position_now(self):
        if isinstance(self.current_action, Move):
            return self.current_action.position_now
        return self.position

    def distance_to(self, other):
        return np.linalg.norm(other.position_now - self.position_now)


class Prey(Animal):
    """Shy prey give up grazing sooner than bold prey."""

    def __init__(self, model, position, shy):
        super().__init__(model, model.space, position=position)
        self.shy = shy
        self.flight_distance = 5 if shy else 2.5
        self.start_action(Graze(self))

    def should_interrupt(self, current, incoming):
        # Grazing has priority zero. A tie goes to safety.
        return (
            isinstance(current, Graze)
            and isinstance(incoming, Flee)
            and incoming.priority >= current.priority
        )

    def notice_predator(self):
        if self.is_busy:
            self.interrupt_for(Flee(self))

    def on_idle(self, previous):
        self.start_action(Graze(self))
        if isinstance(self.model.predator.current_action, (Stalk, Chase)):
            self.notice_predator()


class Predator(Animal):
    """Pick the nearest prey after resting and stick with it for one hunt."""

    def __init__(self, model):
        super().__init__(model, model.space, position=model.space.center)
        self.target = None
        self.start_action(Rest(self))

    def towards_target(self, reach):
        delta = self.target.position_now - self.position_now
        distance = np.linalg.norm(delta)
        return delta if distance <= reach else delta * (reach / distance)

    def on_idle(self, previous):
        if not self.model.prey:
            return  # nothing left to hunt, the model ends the run at its next sample

        if isinstance(previous, Rest):
            self.target = min(self.model.prey, key=self.distance_to)
            self.sprints = 0
        elif self.target is None:
            self.start_action(Rest(self))
            return

        if self.sprints > 0 or self.distance_to(self.target) <= STALK_RANGE:
            self.start_action(Chase(self))
        else:
            self.start_action(Stalk(self))
        self.model.prey.do("notice_predator")
