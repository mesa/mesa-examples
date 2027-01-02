"""Small encounters with known distances and times."""

import numpy as np
import pytest
from mesa.experimental.actions import ActionState

from examples.predator_stalking.agents import Chase, Flee, Graze, Prey, Rest, Stalk
from examples.predator_stalking.model import PredatorStalking


def encounter(distance, **kwargs):
    """Hold the first grazing patch still so the initial gap is exact."""
    model = PredatorStalking(n_prey=0, rng=42, **kwargs)
    prey = Prey(model, [20 + distance, 20], shy=True)
    prey.current_action.offset[:] = 0
    return model, prey


def test_threat_interrupts_graze_mid_move():
    model, prey = encounter(3)
    graze = prey.current_action
    graze.offset[:] = [1, 0]
    model.run_until(2.25)

    assert graze.state is ActionState.INTERRUPTED
    assert isinstance(prey.current_action, Flee)
    assert prey.current_action.priority > graze.priority
    assert graze.progress == 2.25 / 4
    assert tuple(prey.position_now) == (23 + graze.progress, 20)
    model.run_for(0.25)
    assert prey.position_now[0] == 23 + graze.progress + 0.25 * 2.5


def test_shy_prey_flees_at_a_larger_distance():
    model = PredatorStalking(n_prey=0, rng=42)
    bold = Prey(model, [24, 20], shy=False)
    shy = Prey(model, [16, 20], shy=True)
    for prey in model.prey:
        prey.current_action.offset[:] = 0

    model.run_until(2.25)
    assert shy.distance_to(model.predator) == bold.distance_to(model.predator) == 4
    assert isinstance(shy.current_action, Flee)
    assert isinstance(bold.current_action, Graze)

    model.run_for(0.5)
    assert bold.distance_to(model.predator) == 2
    assert isinstance(bold.current_action, Flee)


@pytest.mark.parametrize(("shy", "distance"), [(True, 5), (False, 2.5)])
def test_prey_flees_exactly_at_its_flight_distance(shy, distance):
    model = PredatorStalking(n_prey=0, rng=42)
    prey = Prey(model, [20 + distance, 20], shy=shy)
    prey.current_action.offset[:] = 0
    model.run_until(2.25)
    assert isinstance(prey.current_action, Flee)


def test_resumed_move_is_not_counted_twice():
    model, prey = encounter(10)
    graze = prey.current_action
    graze.offset[:] = [1, 0]
    model.run_until(2)
    prey.interrupt_action()
    assert graze.resume()
    model.run_until(4)
    np.testing.assert_allclose(prey.position, [31, 20])


def test_collected_rows_match_the_model():
    model = PredatorStalking(rng=42)
    for time in range(1, 61):
        model.run_until(time)
        row = model.datacollector.get_model_vars_dataframe().iloc[-1]
        assert row["Predator"] == model.predator.action_name
        assert row["Prey"] == len(model.prey)
        assert row["Catches"] == model.catches
        assert row["Fleeing"] == sum(
            isinstance(p.current_action, Flee) for p in model.prey
        )


def test_run_stops_at_the_first_sample_without_prey():
    model, _ = encounter(3)
    while model.prey:
        model.run_for(0.25)
    caught_at = model.time
    model.run_until(100)
    assert model.stopped
    assert model.time == np.ceil(caught_at)
    trace = model.datacollector.get_model_vars_dataframe()
    assert trace.index[-1] == model.time
    assert (trace.iloc[-1]["Prey"], trace.iloc[-1]["Catches"]) == (0, 1)


def test_stalk_becomes_chase():
    model, prey = encounter(6)
    model.run_until(2.25)
    assert isinstance(model.predator.current_action, Stalk)
    model.run_for(1)
    assert prey.distance_to(model.predator) == 4.5
    assert isinstance(model.predator.current_action, Chase)


@pytest.mark.parametrize(
    ("distance", "elapsed", "flee_state"),
    [
        (1, 0.5, ActionState.CANCELED),
        (4.5, 2, ActionState.COMPLETED),  # Flee ends just before the catch.
    ],
)
def test_catch_cancels_prey_events(distance, elapsed, flee_state):
    model, prey = encounter(distance)
    graze = prey.current_action
    model.run_until(2.25)
    flee = prey.current_action
    assert isinstance(flee, Flee)
    model.run_for(elapsed)

    assert (model.catches, model.give_ups) == (1, 0)
    assert model.predator.current_action is None  # that was the last prey
    assert model.predator.target is None
    assert prey not in model.agents and prey not in model.space.agents
    assert graze.state is ActionState.CANCELED
    assert flee.state is flee_state
    assert not prey.is_busy
    model.run_until(10)  # no event of the removed prey may fire


def test_give_up_after_last_sprint():
    model, prey = encounter(5, max_sprints=2)
    model.run_until(2.75)
    assert isinstance(model.predator.current_action, Chase)
    model.run_for(0.5)
    assert (model.catches, model.give_ups) == (0, 1)
    assert prey in model.prey
    assert isinstance(model.predator.current_action, Rest)
    assert model.predator.target is None


@pytest.mark.parametrize(
    ("distance", "action_type"), [(6, Stalk), (4, Chase), (4, Flee)]
)
def test_interruption_keeps_partial_move(distance, action_type):
    model, prey = encounter(distance)
    model.run_until(2.5)
    agent = prey if action_type is Flee else model.predator
    action = agent.current_action
    assert isinstance(action, action_type)
    assert 0 < action.progress < 1
    expected = agent.position + action.progress * action.offset
    assert agent.interrupt_action()
    np.testing.assert_allclose(agent.position, expected)
    np.testing.assert_allclose(agent.position_now, expected)


def test_positions_stay_in_bounds():
    model, prey = encounter(20)
    prey.current_action.offset[:] = [1, 1]
    for _ in range(100):
        model.run_for(0.25)
        assert model.space.in_bounds(model.space.agent_positions)
        assert all(model.space.in_bounds(a.position_now) for a in model.agents)
        if model.stopped:
            break


def snapshot(model):
    agents = [(a.unique_id, a.action_name, tuple(a.position_now)) for a in model.agents]
    return model.time, model.catches, model.give_ups, agents


def test_same_seed_repeats_the_hunt():
    first = PredatorStalking(rng=42)
    second = PredatorStalking(rng=42)
    for _ in range(40):
        first.run_for(1)
        second.run_for(1)
        assert snapshot(first) == snapshot(second)


def test_run_until_matches_split_run_for():
    first = PredatorStalking(rng=7)
    second = PredatorStalking(rng=7)
    first.run_until(40)
    for _ in range(160):
        second.run_for(0.25)
    assert snapshot(first) == snapshot(second)
    assert first.datacollector.get_model_vars_dataframe().equals(
        second.datacollector.get_model_vars_dataframe()
    )


class Unsampled(PredatorStalking):
    def step(self):
        """Collect nothing."""


def test_hunt_is_independent_of_step():
    sampled = PredatorStalking(rng=42)
    unsampled = Unsampled(rng=42)
    for time in (2.25, 7.5, 19, 60):
        sampled.run_until(time)
        unsampled.run_until(time)
        assert snapshot(sampled) == snapshot(unsampled)
    assert sampled.catches > 0
    assert len(sampled.datacollector.get_model_vars_dataframe()) == 61
    assert len(unsampled.datacollector.get_model_vars_dataframe()) == 1


def test_page_renders_field_and_plot():
    solara = pytest.importorskip("solara")
    ipywidgets = pytest.importorskip("ipywidgets")
    app = pytest.importorskip("examples.predator_stalking.app")

    page = solara.AppLayout(children=[app.page])
    _, context = solara.render(page, handle_error=False)
    try:
        images = context.find(ipywidgets.Image).widgets
        assert len(images) == 2
        assert all(image.value for image in images)
    finally:
        context.close()
