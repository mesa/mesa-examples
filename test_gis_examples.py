import importlib
import os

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
