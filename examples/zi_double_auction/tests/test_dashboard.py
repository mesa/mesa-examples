import importlib

import pytest

pytest.importorskip("solara")
reacton = pytest.importorskip("reacton")
matplotlib = pytest.importorskip("matplotlib")


@pytest.fixture(scope="module")
def dashboard():
    """Import the app under its canonical package name."""
    matplotlib.use("Agg")
    return importlib.import_module("examples.zi_double_auction.notebook.app")


def test_dashboard_renders(dashboard):
    """`solara run notebook/app.py` shows the dashboard instead of a traceback.

    SolaraViz takes the model first and a SpaceRenderer second, so a list of
    plot components passed positionally lands in the renderer and the page
    fails to render.
    """
    _, render_context = reacton.render(dashboard.page, handle_error=False)
    render_context.close()
