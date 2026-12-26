import importlib
import importlib.util
import os
import sys
from unittest.mock import Mock

import pytest
from mesa import Model


def get_models(directory):
    models = []
    for root, _, files in os.walk(directory):
        for file in files:
            if file == "model.py":
                module_name = os.path.relpath(os.path.join(root, file[:-3])).replace(
                    os.sep, "."
                )

                try:
                    module = importlib.import_module(module_name)
                except Exception as exc:
                    # Report an unimportable example as one failing test. Raising
                    # here would abort collection for the whole file, so a single
                    # broken import would hide every other example's result.
                    models.append(pytest.param(exc, id=module_name))
                    continue

                for item in dir(module):
                    obj = getattr(module, item)
                    if (
                        isinstance(obj, type)
                        and issubclass(obj, Model)
                        and obj is not Model
                    ):
                        models.append(obj)

    return models


def test_aco_tsp_tours_visit_every_city_once():
    """Every tour should be complete, also after the first step."""
    aco_tsp = importlib.import_module("examples.aco_tsp.aco_tsp.model")
    model = aco_tsp.AcoTspModel(num_agents=5)
    for _ in range(3):
        model.run_for(1)
        for ant in model.agents:
            tour = ant.tsp_solution
            assert sorted(tour) == sorted(model.grid.G.nodes)
            length = sum(model.grid.G[a][b]["distance"] for a, b in zip(tour, tour[1:]))
            assert ant.tsp_distance == pytest.approx(length)


@pytest.mark.parametrize("model_class", get_models("examples"))
def test_model_steps(model_class):
    if isinstance(model_class, Exception):
        pytest.fail(f"example could not be imported: {model_class!r}")

    model = model_class()  # Assume no arguments are needed
    model.run_for(10)
    assert model.time == 10.0


def test_aco_tsp_stops_at_max_steps():
    """The ants should count their steps and stop after max_steps."""
    aco_tsp = importlib.import_module("examples.aco_tsp.aco_tsp.model")
    model = aco_tsp.AcoTspModel(num_agents=2, max_steps=3)
    model.run_for(10)

    data = model.datacollector.get_model_vars_dataframe()
    assert data["num_steps"].tolist() == [0, 1, 2, 3]
    assert model.time == 3
    assert model.stopped


def test_hotelling_store_reporters():
    """Each store should have a column for each metric under its own ID."""
    hotelling = importlib.import_module("examples.hotelling_law.hotelling_law.model")
    model = hotelling.HotellingModel(n_stores=3, rng=42)
    expected = {}
    for i, store in enumerate(model.agents_by_type[hotelling.StoreAgent], start=1):
        store.price = 10 + i
        store.market_share = i
        prefix = f"Store_{store.unique_id}"
        expected[f"{prefix}_Price"] = store.price
        expected[f"{prefix}_Market Share"] = store.market_share
        expected[f"{prefix}_Revenue"] = store.price * store.market_share

    model.datacollector.collect(model)
    data = model.datacollector.get_model_vars_dataframe()
    assert data.filter(regex="^Store_").iloc[0].to_dict() == expected


def test_caching_and_replay_stops_when_everyone_is_happy():
    """The run should end in the first step in which all agents are happy."""
    schelling = importlib.import_module("examples.caching_and_replay.model")
    model = schelling.Schelling(homophily=2, rng=42)
    model.run_for(200)

    happy = model.datacollector.get_model_vars_dataframe()["happy"]
    assert model.stopped
    assert model.time < 200
    assert happy.iloc[-1] == len(model.agents)
    assert (happy.iloc[:-1] < len(model.agents)).all()


def test_server_utilization_includes_unfinished_service():
    """Count only the busy time elapsed by each observation, even across runs."""
    mmc_queue = importlib.import_module("examples.mmc_queue.model")
    model = mmc_queue.MMcQueue(n_servers=2, rng=42)
    # Alternate service durations and interarrival times. The servers are busy
    # over [0, 4] and [1, 3], with no further arrivals until time 11.
    model.rng = Mock()
    model.rng.exponential.side_effect = [4.0, 1.0, 2.0, 10.0]

    assert model.server_utilization == 0.0
    model.run_until(2)
    assert model.server_utilization == 3 / 4
    model.run_until(3)
    assert model.server_utilization == 5 / 6
    model.run_until(5)
    assert model.server_utilization == 6 / 10


@pytest.mark.parametrize(
    ("mode", "consumer_preferences"),
    [
        ("default", "default"),
        ("moving_only", "price"),
    ],
)
def test_hotelling_reproducibility(mode, consumer_preferences):
    """Models with the same seed should produce identical trajectories."""
    hotelling = importlib.import_module("examples.hotelling_law.hotelling_law.model")
    m1 = hotelling.HotellingModel(
        mode=mode, consumer_preferences=consumer_preferences, rng=42
    )
    m2 = hotelling.HotellingModel(
        mode=mode, consumer_preferences=consumer_preferences, rng=42
    )
    m1.run_for(10)
    m2.run_for(10)

    df1 = m1.datacollector.get_model_vars_dataframe()
    df2 = m2.datacollector.get_model_vars_dataframe()
    assert df1.equals(df2)


def _import_example_app(example):
    """Import an example's app module from its folder, as ``solara run`` does."""
    example_dir = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "examples", example)
    )
    old_cwd = os.getcwd()
    old_path = list(sys.path)
    before = set(sys.modules)
    module_name = f"example_app_{example}"
    sys.path.insert(0, example_dir)
    os.chdir(example_dir)
    try:
        spec = importlib.util.spec_from_file_location(
            module_name, os.path.join(example_dir, "app.py")
        )
        app = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = app
        spec.loader.exec_module(app)
    finally:
        os.chdir(old_cwd)
        sys.path[:] = old_path
        for name in set(sys.modules) - before:
            module_file = getattr(sys.modules[name], "__file__", None) or ""
            if name == module_name or module_file.startswith(example_dir):
                sys.modules.pop(name, None)
    return app


@pytest.mark.parametrize(
    ("example", "model_attribute"),
    [
        ("color_patches", "model"),
        ("emperor_dilemma", "model"),
        ("deffuant_weisbuch", "model"),
        ("aco_tsp", "model"),
        ("axelrod_culture", "model"),
        ("conways_game_of_life_fast", "model1"),
        ("virus_antibody", "model"),
    ],
)
def test_app_starts_with_the_model_its_controls_show(example, model_attribute):
    """Reset with untouched controls should rebuild the model the app starts with."""
    from mesa.visualization.solara_viz import (  # noqa: PLC0415
        _build_model_init_kwargs,
        split_model_params,
    )

    app = _import_example_app(example)
    model = getattr(app, model_attribute)

    user_params, fixed_params = split_model_params(app.model_params)
    controls = {**fixed_params, **{k: v.get("value") for k, v in user_params.items()}}
    reset = type(model)(
        **_build_model_init_kwargs(
            model,
            controls,
            add_scenario_when_empty=True,
            require_model_accepts_scenario=True,
        )
    )

    if "rng" in controls:
        assert (
            model.scenario.seed_sequence.entropy == reset.scenario.seed_sequence.entropy
        )

    assert len(model.agents) == len(reset.agents)
    grid = getattr(model, "grid", None)
    if grid is not None and hasattr(grid, "width") and hasattr(grid, "height"):
        assert (grid.width, grid.height) == (reset.grid.width, reset.grid.height)

    for attribute in (
        "alive_count",
        "antibody_duplication_rate",
        "epsilon",
        "f",
        "fraction_true_believers",
        "height",
        "homophily",
        "initial_antibody",
        "initial_viruses",
        "k",
        "mu",
        "n",
        "num_agents",
        "num_cities",
        "q",
        "total_cells",
        "virus_duplication_rate",
        "virus_mutation_rate",
    ):
        if hasattr(model, attribute):
            assert getattr(model, attribute) == getattr(reset, attribute)
