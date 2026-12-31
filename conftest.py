"""Shared pytest setup for the examples."""

import sys
from pathlib import Path

import pytest

EXAMPLES_DIR = (Path(__file__).parent / "examples").resolve()


def _forget_bare_example_modules():
    """Remove example modules that were imported by a bare name.

    Example apps are started with `solara run app.py`, and some tests add an
    example's folder to `sys.path`, so their files get imported as top-level
    modules (`from model import ...`). Several examples use the same names, so
    a `model` cached for one example would be handed to the next one that asks
    for it. Modules imported through the `examples.` package are unique and are
    left alone.
    """
    for name, module in list(sys.modules.items()):
        if name == "examples" or name.startswith("examples."):
            continue
        file = getattr(module, "__file__", None)
        if file is not None and EXAMPLES_DIR in Path(file).resolve().parents:
            del sys.modules[name]


@pytest.fixture(autouse=True, scope="module")
def _isolate_example_modules():
    """Give each test file a clean slate of bare-named example modules."""
    path_before = list(sys.path)
    _forget_bare_example_modules()
    yield
    _forget_bare_example_modules()
    sys.path[:] = path_before
