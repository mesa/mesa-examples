import importlib
import inspect
import os
import random
import re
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


def test_aco_tsp_preserves_input_graph():
    """Models start with the supplied pheromone levels and update their own trails."""
    aco_tsp = importlib.import_module("examples.aco_tsp.aco_tsp.model")
    graph = aco_tsp.TSPGraph.from_random(5, seed=10)
    u, v = next(iter(graph.g.edges))
    graph.g[u][v]["pheromone"] = 0.25
    initial_edges = {edge: data.copy() for edge, data in graph.g.edges.items()}

    first = aco_tsp.AcoTspModel(num_agents=1, tsp_graph=graph)
    assert dict(graph.g.edges) == initial_edges
    second = aco_tsp.AcoTspModel(num_agents=1, tsp_graph=graph)
    assert dict(graph.g.edges) == initial_edges
    assert dict(first.grid.G.edges) == initial_edges
    assert dict(second.grid.G.edges) == initial_edges

    first.run_for(1)
    assert dict(first.grid.G.edges) != initial_edges
    assert dict(graph.g.edges) == initial_edges
    assert dict(second.grid.G.edges) == initial_edges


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


def _as_text(model):
    """Return the public attributes of the model and its agents as text."""
    found = []
    for item in [model, *model.agents]:
        values = {k: v for k, v in vars(item).items() if not k.startswith("_")}
        values["cell"] = getattr(item, "cell", None)
        values["position"] = getattr(item, "position", None)
        # Two objects never have the same address
        found.append({k: re.sub(r" at 0x\w+", "", repr(v)) for k, v in values.items()})
    return found


@pytest.mark.parametrize("model_class", get_models("examples"))
def test_same_seed_gives_same_run(model_class, request):
    """All random numbers should come from the seed of the model."""
    if isinstance(model_class, Exception):
        pytest.skip("test_model_steps reports that it can't be imported")
    parameters = inspect.signature(model_class).parameters
    seeds = (42, 42, 43)
    if "rng" in parameters:
        models = [model_class(rng=seed) for seed in seeds]
    elif "scenario" in parameters:
        scenario_class = type(model_class().scenario)
        models = [model_class(scenario=scenario_class(rng=seed)) for seed in seeds]
    else:
        pytest.skip("the model doesn't take a seed")
    if model_class.__name__ == "BoltzmannWealthModelNetwork":
        # Remove this once #597 is merged
        request.applymarker(pytest.mark.xfail(reason="doesn't use the seed everywhere"))

    for model in models:
        model.run_for(10)
    first, same, other = map(_as_text, models)
    assert first == same
    # A model with a fixed seed inside passes that too. These three aren't random.
    if model_class.__name__ not in ("BucketBrigade", "HexSnowflake", "TransitSystem"):
        assert first != other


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


@pytest.mark.parametrize("homophily", [False, True])
def test_emperor_dilemma_seeded_initialization(homophily):
    """The model seed determines each cell's private belief and conviction."""
    emperor = importlib.import_module("examples.emperor_dilemma.model")

    def initial_state(model_seed, global_seed):
        random.seed(global_seed)
        model = emperor.EmperorModel(
            width=10, height=10, homophily=homophily, rng=model_seed
        )
        return {
            agent.cell.coordinate: (agent.private_belief, agent.conviction)
            for agent in model.agents
        }

    original_state = random.getstate()
    try:
        initial = initial_state(model_seed=42, global_seed=1)
        assert initial == initial_state(model_seed=42, global_seed=2)
        assert initial != initial_state(model_seed=43, global_seed=1)
    finally:
        random.setstate(original_state)


def test_termites_on_a_grid_full_of_wood_chips():
    """Termites should give up without a free spot, and move off the chips once there is one."""
    termites = importlib.import_module("examples.termites.termites.model")
    model = termites.TermiteModel(
        num_termites=10, width=32, height=32, wood_chip_density=1, rng=42
    )
    model.run_for(3)

    assert model.time == 3
    assert model.grid.woodcell.sum() == 32 * 32

    # Clear alternating rows, so that every termite has a free spot nearby
    model.grid.woodcell[::2] = False
    model.run_for(1)

    assert not any(termite.cell.woodcell for termite in model.agents)
    assert model.grid.woodcell.sum() == 32 * 32 / 2


@pytest.mark.parametrize("speeds", [(1, 2, 3), (1, 1.5), (1, 1.2, 1.4, 1.6, 1.8)])
def test_bucket_brigade_balances_itself(speeds):
    """Workers ordered from slowest to fastest should settle at the balance points."""
    bucket_brigade = importlib.import_module("examples.bucket_brigade.model")
    scenario = bucket_brigade.BucketBrigadeScenario(speeds=speeds)
    model = bucket_brigade.BucketBrigade(scenario)
    model.run_until(2000)

    takeovers = [worker.takeovers[-1] for worker in model.workers[1:]]
    assert takeovers == pytest.approx(model.balance_points)
    assert model.output_since(1000) == pytest.approx(1, abs=0.01)


def test_bucket_brigade_wrong_order_costs_output():
    """Fast workers behind slow ones should have to wait, and finish fewer items."""
    bucket_brigade = importlib.import_module("examples.bucket_brigade.model")
    scenario = bucket_brigade.BucketBrigadeScenario(speeds=(3, 2, 1))
    model = bucket_brigade.BucketBrigade(scenario)
    model.run_until(2000)

    assert 0.5 < model.output_since(1000) < 0.6


def test_bucket_brigade_passes_on_unfinished_work():
    """The next worker should finish an item with only the work that is left."""
    bucket_brigade = importlib.import_module("examples.bucket_brigade.model")
    scenario = bucket_brigade.BucketBrigadeScenario(speeds=(1, 2), n_stations=4)
    model = bucket_brigade.BucketBrigade(scenario)
    first, second = model.workers

    # The second worker starts at station 1, and needs 1.5 for three stations.
    # The first worker is then halfway station 1, with 2.5 of the 4 stations left.
    model.run_until(1.5)
    assert model.finish_times == [1.5]
    assert second.takeovers == [1.5 / 4]
    assert (first.position, second.position) == (0, 1.5 / 4)

    model.run_until(1.5 + 2.5 / 2)
    assert model.finish_times == [1.5, 2.75]


def test_bucket_brigade_takeover_when_a_station_is_just_done():
    """An item should also change hands at the exact time its station is done."""
    bucket_brigade = importlib.import_module("examples.bucket_brigade.model")
    scenario = bucket_brigade.BucketBrigadeScenario(speeds=(2, 1), n_stations=4)
    model = bucket_brigade.BucketBrigade(scenario)

    # The second worker finishes items at times 3 and 4. The first worker starts
    # a new item at time 3, and is done with two stations at time 4.
    model.run_until(4)
    assert model.finish_times == [3, 4]
    assert model.workers[1].takeovers == [3 / 4, 2 / 4]


@pytest.mark.parametrize("speeds", [(3, 2, 1), (2, 2, 2), (1, 1, 1, 1)])
def test_bucket_brigade_workers_never_share_a_station(speeds):
    """Workers should stay in order with one per station, also if they are blocked."""
    bucket_brigade = importlib.import_module("examples.bucket_brigade.model")
    scenario = bucket_brigade.BucketBrigadeScenario(speeds=speeds, n_stations=5)
    model = bucket_brigade.BucketBrigade(scenario)

    for _ in range(200):
        model.run_for(0.25)
        # A new item can wait in front of the line, at station -1
        stations = [worker.item.station for worker in model.workers]
        assert stations == sorted(set(stations))
        assert all(worker.is_busy or worker.is_waiting for worker in model.workers)


@pytest.mark.parametrize(
    ("parameters", "message"),
    [
        ({"speeds": ()}, "positive, finite"),
        ({"speeds": (1, 0)}, "positive, finite"),
        ({"speeds": (1, float("nan"))}, "positive, finite"),
        ({"speeds": (1, float("inf"))}, "positive, finite"),
        ({"n_stations": 2}, "3 workers need at least as many stations"),
    ],
)
def test_bucket_brigade_rejects_invalid_parameters(parameters, message):
    """Parameters without a working line should raise a clear error."""
    bucket_brigade = importlib.import_module("examples.bucket_brigade.model")
    scenario = bucket_brigade.BucketBrigadeScenario(**parameters)
    with pytest.raises(ValueError, match=message):
        bucket_brigade.BucketBrigade(scenario)


@pytest.mark.parametrize(("speeds", "n_stations"), [((3, 2, 1), 40), ((1, 2, 3), 3)])
def test_bucket_brigade_path_includes_waiting(speeds, n_stations):
    """Between two points of a path, a worker should work at full speed or wait."""
    bucket_brigade = importlib.import_module("examples.bucket_brigade.model")
    scenario = bucket_brigade.BucketBrigadeScenario(
        speeds=speeds, n_stations=n_stations
    )
    model = bucket_brigade.BucketBrigade(scenario)
    model.run_until(200)

    for worker in model.workers:
        for (start, before), (end, after) in zip(worker.path, worker.path[1:]):
            if end > start:
                at_full_speed = worker.speed * (end - start) / scenario.n_stations
                assert after - before == pytest.approx(0) or (
                    after - before == pytest.approx(at_full_speed)
                )
