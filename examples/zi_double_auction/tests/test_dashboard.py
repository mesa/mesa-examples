import importlib.util
import os

import pytest

pytest.importorskip("solara")
reacton = pytest.importorskip("reacton")
matplotlib = pytest.importorskip("matplotlib")

APP_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "notebook", "app.py")
)


@pytest.fixture(scope="module")
def dashboard():
    """Import notebook/app.py under its own module name."""
    matplotlib.use("Agg")
    spec = importlib.util.spec_from_file_location("zi_double_auction_app", APP_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_dashboard_renders(dashboard):
    """`solara run notebook/app.py` shows the dashboard instead of a traceback.

    SolaraViz takes the model first and a SpaceRenderer second, so a list of
    plot components passed positionally lands in the renderer and the page
    fails to render.
    """
    _, render_context = reacton.render(dashboard.page, handle_error=False)
    render_context.close()
