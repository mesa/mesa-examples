import importlib
import os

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
