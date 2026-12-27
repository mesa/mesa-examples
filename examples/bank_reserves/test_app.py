import runpy
from pathlib import Path

import pytest


def test_initial_view(monkeypatch):
    """The first view should use the slider defaults and show the whole grid."""
    solara = pytest.importorskip("solara")
    pytest.importorskip("matplotlib")
    pytest.importorskip("altair")

    app_path = Path(__file__).with_name("app.py")
    monkeypatch.syspath_prepend(str(app_path.parent))
    app = runpy.run_path(str(app_path))
    model = app["model"]
    assert len(model.agents) == app["model_params"]["init_people"].value

    _, context = solara.render(app["page"], handle_error=False)
    try:
        ax = app["renderer"].canvas
        assert ax.get_xlim() == (-0.5, model.width - 0.5)
        assert ax.get_ylim() == (-0.5, model.height - 0.5)
    finally:
        context.close()
