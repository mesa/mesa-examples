import importlib
import os
import random

import pytest
from mesa import Model

pytest.importorskip("mesa_geo")
pytest.importorskip("geopandas")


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
                except ModuleNotFoundError as exc:
                    if exc.name == "momepy":
                        models.append(
                            pytest.param(
                                None,
                                id=module_name,
                                marks=pytest.mark.skip(
                                    reason="optional dependency 'momepy' is not installed"
                                ),
                            )
                        )
                        continue
                    raise

                for item in dir(module):
                    obj = getattr(module, item)
                    if (
                        isinstance(obj, type)
                        and issubclass(obj, Model)
                        and obj is not Model
                    ):
                        models.append(obj)

    return models


@pytest.mark.parametrize("model_class", get_models("gis"))
def test_model_steps(model_class):
    model = model_class()  # Assume no arguments are needed
    model.run_for(10)


def _is_unhappy(model, agent):
    types = [n.atype for n in model.space.get_neighbors(agent)]
    similar = types.count(agent.atype)
    different = len(types) - types.count(None) - similar
    return similar < different


@pytest.mark.parametrize(
    ("density", "minority_pc"), [(1.0, 0.2), (0.9999, 0.2), (1.0, 0.0)]
)
def test_geo_schelling_stops_when_full(monkeypatch, density, minority_pc):
    """A full map cannot change, even when some occupants are unhappy."""
    from gis.geo_schelling.model import GeoSchelling  # noqa: PLC0415

    # These draws fill every region even at the slightly lower density.
    monkeypatch.setattr(random, "random", random.Random(0).random)
    model = GeoSchelling(density=density, minority_pc=minority_pc)
    initial_types = [a.atype for a in model.agents]
    assert None not in initial_types
    unhappy = sum(_is_unhappy(model, a) for a in model.agents)
    assert (unhappy > 0) == (minority_pc > 0)

    model.run_for(1)

    assert not model.running
    assert [a.atype for a in model.agents] == initial_types
    assert model.happy == len(initial_types) - unhappy
    assert model.datacollector.model_vars["happy"] == [model.happy]


def test_geo_schelling_with_vacancies_stops_only_when_all_agents_are_happy():
    """Regions stay in the model when their occupant moves, so everyone keeps acting."""
    from gis.geo_schelling.model import GeoSchelling  # noqa: PLC0415

    random.seed(0)
    model = GeoSchelling()
    # shuffle_do() draws from the model's own generator, so seed it too
    model.random.seed(0)
    n_regions = len(model.agents)
    n_occupied = sum(a.atype is not None for a in model.agents)

    for _ in range(200):
        model.run_for(1)
        assert len(model.agents) == n_regions
        occupied = [a for a in model.agents if a.atype is not None]
        assert len(occupied) == n_occupied
        if not model.running:
            break

    assert not model.running
    assert not any(_is_unhappy(model, a) for a in occupied)


def test_rainfall_raindrops_flow_out_at_every_edge():
    """A raindrop on any of the four edges leaves the model as outflow."""
    from gis.rainfall.rainfall.model import RaindropAgent, Rainfall  # noqa: PLC0415

    model = Rainfall(rain_rate=0)
    width = model.space.raster_layer.width
    height = model.space.raster_layer.height
    edges = [
        (0, height // 2),
        (width - 1, height // 2),
        (width // 2, 0),
        (width // 2, height - 1),
    ]

    for pos in edges:
        raindrop = RaindropAgent(model, pos)
        model.space.add_raindrop(raindrop)
        assert raindrop.is_at_boundary, pos

    assert model.outflow == len(edges)


def test_urban_growth_reproducibility():
    """Models with the same seed should produce identical trajectories."""
    from gis.urban_growth.urban_growth.model import UrbanGrowth  # noqa: PLC0415

    m1 = UrbanGrowth(rng=42)
    m2 = UrbanGrowth(rng=42)
    m1.run_for(5)
    m2.run_for(5)

    df1 = m1.datacollector.get_model_vars_dataframe()
    df2 = m2.datacollector.get_model_vars_dataframe()
    assert df1.equals(df2)
    assert [c.urban for c in m1.space.raster_layer] == [
        c.urban for c in m2.space.raster_layer
    ]


def test_urban_growth_is_at_boundary():
    """Boundary checks should match 0-based raster coordinates on all four edges."""
    from gis.urban_growth.urban_growth.model import UrbanGrowth  # noqa: PLC0415

    model = UrbanGrowth(rng=42)
    city = model.space
    height = city.raster_layer.height
    width = city.raster_layer.width

    assert city.is_at_boundary(0, width // 2)
    assert city.is_at_boundary(height - 1, width // 2)
    assert city.is_at_boundary(height // 2, 0)
    assert city.is_at_boundary(height // 2, width - 1)
    assert not city.is_at_boundary(height // 2, width // 2)
    assert not city.is_at_boundary(height, width // 2)
    assert not city.is_at_boundary(height // 2, width)
