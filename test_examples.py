import importlib
import os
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


def test_humanitarian_aid_metabolism_slowdown_is_temporary():
    """Aid cuts decay to 80% of the base rate, without compounding, for a while."""
    agents = importlib.import_module(
        "examples.humanitarian_aid_distribution.humanitarian_aid_distribution.agents"
    )
    model_module = importlib.import_module(
        "examples.humanitarian_aid_distribution.humanitarian_aid_distribution.model"
    )
    model = model_module.HumanitarianModel(num_beneficiaries=1, num_trucks=1, rng=42)
    beneficiary = model.agents_by_type[agents.Beneficiary][0]
    truck = model.agents_by_type[agents.Truck][0]
    base_water, base_food = 2, 1

    for _ in range(5):
        beneficiary.water_urgency = beneficiary.food_urgency = 50
        truck.distribute_aid(beneficiary)
    assert beneficiary.water_decay == pytest.approx(base_water * 0.8)
    assert beneficiary.food_decay == pytest.approx(base_food * 0.8)

    truck.remove()  # The truck is gone, so the restart is applied directly
    model.run_for(5)
    # Repeated aid restarts the timer
    beneficiary.slow_metabolism(truck.METABOLISM_SLOWDOWN_STEPS)
    model.run_for(6)  # Past the original restore step, which was cancelled
    assert beneficiary.water_decay == pytest.approx(base_water * 0.8)
    assert beneficiary.food_decay == pytest.approx(base_food * 0.8)

    model.run_for(5)
    assert beneficiary.water_decay == base_water
    assert beneficiary.food_decay == base_food
