import importlib.util
import os
import sys
from contextlib import contextmanager

import pytest
from mesa import Model

pytest.importorskip("solara")
reacton = pytest.importorskip("reacton")
matplotlib = pytest.importorskip("matplotlib")

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
APP_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "notebook", "app.py")
)


def _is_bare_model_module(name: str) -> bool:
    return name == "model" or name.startswith("model.")


@contextmanager
def _load_dashboard_isolated():
    """Load notebook/app.py with scoped sys.path and sys.modules restoration."""
    matplotlib.use("Agg")
    original_sys_path = list(sys.path)
    saved_model_modules = {
        name: sys.modules.pop(name)
        for name in list(sys.modules)
        if _is_bare_model_module(name)
    }
    try:
        spec = importlib.util.spec_from_file_location("zi_double_auction_app", APP_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        yield module
    finally:
        for name in list(sys.modules):
            if _is_bare_model_module(name):
                sys.modules.pop(name, None)
        sys.modules.update(saved_model_modules)
        sys.path[:] = original_sys_path


@contextmanager
def _render_dashboard(monkeypatch):
    """Render a fresh ZI Double Auction dashboard with scoped cleanup."""
    solara = pytest.importorskip("solara")
    plt = pytest.importorskip("matplotlib.pyplot")
    pytest.importorskip("ipyvuetify")
    pytest.importorskip("ipywidgets")

    before_fignums = set(plt.get_fignums())
    created_models = []
    original_init = Model.__init__

    def recording_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        created_models.append(self)

    monkeypatch.setattr(Model, "__init__", recording_init)
    with _load_dashboard_isolated() as module:
        layout = solara.AppLayout(children=[module.page])
        _, render_context = solara.render(layout, handle_error=False)
        try:
            yield module, render_context, created_models
        finally:
            try:
                render_context.close()
            finally:
                for fignum in set(plt.get_fignums()) - before_fignums:
                    plt.close(fignum)


def _assert_no_error_alerts(context):
    v = pytest.importorskip("ipyvuetify")

    alerts = [match.widget for match in context.find(v.Alert)]
    error_alerts = [
        alert
        for alert in alerts
        if getattr(alert, "type", None) == "error"
        or any("error" in str(child).lower() for child in (alert.children or []))
    ]
    assert not error_alerts, f"Unexpected error alert(s): {error_alerts}"


def _get_control_buttons(context):
    v = pytest.importorskip("ipyvuetify")

    step_btn = context.find(v.Btn, children=["Step"]).widget
    reset_btn = context.find(v.Btn, children=["Reset"]).widget
    return step_btn, reset_btn


def _get_displayed_time(context) -> float:
    v = pytest.importorskip("ipyvuetify")

    time_labels = [
        child
        for match in context.find(v.Html, tag="span")
        for child in (match.widget.children or [])
        if isinstance(child, str) and child.startswith("Time:")
    ]
    assert len(time_labels) == 1, f"Expected 1 Time label, found {time_labels}"
    return float(time_labels[0].split(":", maxsplit=1)[1].strip())


def _get_rendered_pngs(context) -> list[bytes]:
    ipywidgets = pytest.importorskip("ipywidgets")

    images = [bytes(match.widget.value) for match in context.find(ipywidgets.Image)]
    for image in images:
        assert image.startswith(PNG_SIGNATURE), "Rendered figure is not a valid PNG"
    return images


@pytest.fixture
def dashboard():
    """Import notebook/app.py in isolation for each test."""
    with _load_dashboard_isolated() as module:
        yield module


def test_dashboard_renders(dashboard):
    """`solara run notebook/app.py` shows the dashboard instead of a traceback.

    SolaraViz takes the model first and a SpaceRenderer second, so a list of
    plot components passed positionally lands in the renderer and the page
    fails to render.
    """
    plt = pytest.importorskip("matplotlib.pyplot")
    before_fignums = set(plt.get_fignums())
    _, render_context = reacton.render(dashboard.page, handle_error=False)
    try:
        assert render_context is not None
    finally:
        try:
            render_context.close()
        finally:
            for fignum in set(plt.get_fignums()) - before_fignums:
                plt.close(fignum)


def test_dashboard_step_updates_market_plots(monkeypatch):
    """Stepping should advance DoubleAuctionModel and update its three market plots."""
    with _render_dashboard(monkeypatch) as (module, context, created_models):
        _assert_no_error_alerts(context)
        assert len(created_models) == 1
        model = created_models[0]

        expected_buyers = module.model_params["n_buyers"].value
        expected_sellers = module.model_params["n_sellers"].value
        assert len(model.agents) == expected_buyers + expected_sellers
        assert model.cumulative_volume == 0
        assert _get_displayed_time(context) == 0.0

        # ClearingPrice, CumulativeVolume, and Spread plot components.
        initial_pngs = _get_rendered_pngs(context)
        assert len(initial_pngs) == 3

        step_btn, reset_btn = _get_control_buttons(context)
        assert not step_btn.disabled
        assert not reset_btn.disabled

        step_btn.fire_event("click", None)
        step_btn.fire_event("click", None)

        _assert_no_error_alerts(context)
        assert model.time == 2
        assert _get_displayed_time(context) == 2.0

        df = model.datacollector.get_model_vars_dataframe()
        assert len(df) == 2
        for col in ("ClearingPrice", "CumulativeVolume", "Spread"):
            assert col in df.columns
        assert (df["CumulativeVolume"] >= 0).all()
        assert df["CumulativeVolume"].is_monotonic_increasing

        stepped_pngs = _get_rendered_pngs(context)
        assert len(stepped_pngs) == 3
        assert any(
            before != after for before, after in zip(initial_pngs, stepped_pngs)
        ), "Expected at least one market plot to update after stepping"


def test_dashboard_reset_restores_initial_state(monkeypatch):
    """Reset should bind a fresh DoubleAuctionModel and allow clean subsequent stepping."""
    with _render_dashboard(monkeypatch) as (module, context, created_models):
        initial_model = created_models[0]
        step_btn, reset_btn = _get_control_buttons(context)

        step_btn.fire_event("click", None)
        step_btn.fire_event("click", None)
        assert initial_model.time == 2
        stepped_pngs = _get_rendered_pngs(context)

        reset_btn.fire_event("click", None)

        _assert_no_error_alerts(context)
        assert len(created_models) == 2
        reset_model = created_models[1]
        assert reset_model is not initial_model

        expected_buyers = module.model_params["n_buyers"].value
        expected_sellers = module.model_params["n_sellers"].value
        assert len(reset_model.agents) == expected_buyers + expected_sellers
        assert reset_model.max_valuation == module.model_params["max_valuation"].value
        assert (
            reset_model.mean_interarrival
            == module.model_params["mean_interarrival"].value
        )
        assert reset_model.time == 0
        assert reset_model.cumulative_volume == 0
        assert len(reset_model.datacollector.get_model_vars_dataframe()) == 0
        assert _get_displayed_time(context) == 0.0

        reset_pngs = _get_rendered_pngs(context)
        assert len(reset_pngs) == 3
        assert any(before != after for before, after in zip(stepped_pngs, reset_pngs))

        # Stepping after Reset should advance only the fresh model.
        step_btn_after, _ = _get_control_buttons(context)
        step_btn_after.fire_event("click", None)

        _assert_no_error_alerts(context)
        assert reset_model.time == 1
        assert initial_model.time == 2
        assert _get_displayed_time(context) == 1.0
        df_after = reset_model.datacollector.get_model_vars_dataframe()
        assert len(df_after) == 1
        for col in ("ClearingPrice", "CumulativeVolume", "Spread"):
            assert col in df_after.columns

        post_reset_pngs = _get_rendered_pngs(context)
        assert len(post_reset_pngs) == 3
        assert any(
            before != after for before, after in zip(reset_pngs, post_reset_pngs)
        )
