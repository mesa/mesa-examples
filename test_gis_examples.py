import importlib
import math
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


def test_population_people_stay_near_their_cell():
    """Everyone in the raster gets a place in their own cell, also after moving."""
    from gis.population.population.model import Person, Population  # noqa: PLC0415

    model = Population()
    layer = model.space.population_layer
    people = model.agents_by_type[Person]
    # Nobody lives in the lake, so nobody should be left out
    assert len(people) == sum(math.ceil(max(cell.population, 0)) for cell in layer)

    for _ in range(2):
        for person in people:
            x, y = person.img_coord
            center_x, center_y = layer.cells[x][y].xy
            assert abs(person.geometry.x - center_x) <= 0.51 * layer.resolution[0]
            assert abs(person.geometry.y - center_y) <= 0.51 * layer.resolution[1]
        model.run_for(1)


def test_rainfall_raindrops_are_drawn_in_their_cell():
    """The position of a raindrop on the map is the center of its cell."""
    from gis.rainfall.rainfall.model import RaindropAgent, Rainfall  # noqa: PLC0415

    model = Rainfall(rain_rate=0)
    layer = model.space.raster_layer
    for pos in [(0, 0), (layer.width - 1, 0), (20, layer.height - 1)]:
        raindrop = RaindropAgent(model, pos)
        x, y = pos
        assert raindrop.geometry.coords[0] == pytest.approx(layer.cells[x][y].xy)
