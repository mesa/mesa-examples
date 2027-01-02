import runpy
from contextlib import contextmanager
from pathlib import Path

import pytest
from mesa import Model

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
APP_PATH = Path(__file__).with_name("app.py")


@contextmanager
def _render_bank_reserves(monkeypatch):
    """Load and render the Bank Reserves SolaraViz app with scoped cleanup."""
    solara = pytest.importorskip("solara")
    matplotlib = pytest.importorskip("matplotlib")
    matplotlib.use("Agg")
    plt = pytest.importorskip("matplotlib.pyplot")
    pytest.importorskip("altair")
    pytest.importorskip("ipyvuetify")
    pytest.importorskip("ipywidgets")

    before_fignums = set(plt.get_fignums())
    monkeypatch.syspath_prepend(str(APP_PATH.parent))

    created_models = []
    original_init = Model.__init__

    def recording_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        created_models.append(self)

    monkeypatch.setattr(Model, "__init__", recording_init)
    app = runpy.run_path(str(APP_PATH))

    layout = solara.AppLayout(children=[app["page"]])
    _, context = solara.render(layout, handle_error=False)
    try:
        yield app, context, created_models
    finally:
        try:
            context.close()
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


def test_initial_view(monkeypatch):
    """The first view should use the slider defaults and show the whole grid."""
    solara = pytest.importorskip("solara")
    matplotlib = pytest.importorskip("matplotlib")
    matplotlib.use("Agg")
    plt = pytest.importorskip("matplotlib.pyplot")
    pytest.importorskip("altair")

    before_fignums = set(plt.get_fignums())
    monkeypatch.syspath_prepend(str(APP_PATH.parent))
    app = runpy.run_path(str(APP_PATH))
    model = app["model"]
    assert len(model.agents) == app["model_params"]["init_people"].value
    assert model.rich_threshold == app["model_params"]["rich_threshold"].value
    assert model.reserve_percent == app["model_params"]["reserve_percent"].value

    _, context = solara.render(app["page"], handle_error=False)
    try:
        ax = app["renderer"].canvas
        assert ax.get_xlim() == (-0.5, model.width - 0.5)
        assert ax.get_ylim() == (-0.5, model.height - 0.5)
    finally:
        try:
            context.close()
        finally:
            for fignum in set(plt.get_fignums()) - before_fignums:
                plt.close(fignum)


def test_step_updates_model_and_visualizations(monkeypatch):
    """Stepping should advance Bank Reserves, collect wealth series, and update plots."""
    with _render_bank_reserves(monkeypatch) as (app, context, created_models):
        _assert_no_error_alerts(context)
        assert len(created_models) == 1
        model = created_models[0]
        assert model is app["model"]

        initial_pngs = _get_rendered_pngs(context)
        assert len(initial_pngs) == 2
        assert _get_displayed_time(context) == 0.0

        step_btn, reset_btn = _get_control_buttons(context)
        assert not step_btn.disabled
        assert not reset_btn.disabled

        step_btn.fire_event("click", None)
        step_btn.fire_event("click", None)

        _assert_no_error_alerts(context)
        assert model.time == 2
        assert _get_displayed_time(context) == 2.0
        assert len(model.agents) == app["model_params"]["init_people"].value

        df = model.datacollector.get_model_vars_dataframe()
        assert len(df) == 3
        for col in ("Rich", "Poor", "Middle Class"):
            assert col in df.columns
            assert (df[col] >= 0).all()
            assert (df[col] <= model.init_people).all()

        stepped_pngs = _get_rendered_pngs(context)
        assert len(stepped_pngs) == 2
        assert any(
            before != after for before, after in zip(initial_pngs, stepped_pngs)
        ), "Expected Bank Reserves space or wealth plot to update after stepping"


def test_reset_restores_initial_state_and_grid_bounds(monkeypatch):
    """Reset should create a fresh model with configured defaults and full grid bounds."""
    with _render_bank_reserves(monkeypatch) as (app, context, created_models):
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
        assert reset_model.time == 0
        assert len(reset_model.agents) == app["model_params"]["init_people"].value
        assert reset_model.rich_threshold == app["model_params"]["rich_threshold"].value
        assert (
            reset_model.reserve_percent == app["model_params"]["reserve_percent"].value
        )
        assert len(reset_model.datacollector.get_model_vars_dataframe()) == 1
        assert _get_displayed_time(context) == 0.0

        # Full grid boundaries should be preserved after Reset.
        ax = app["renderer"].canvas
        assert ax.get_xlim() == (-0.5, reset_model.width - 0.5)
        assert ax.get_ylim() == (-0.5, reset_model.height - 0.5)

        reset_pngs = _get_rendered_pngs(context)
        assert len(reset_pngs) == 2
        assert any(before != after for before, after in zip(stepped_pngs, reset_pngs))

        # Stepping after Reset should advance only the fresh model.
        step_btn_after, _ = _get_control_buttons(context)
        step_btn_after.fire_event("click", None)

        _assert_no_error_alerts(context)
        assert reset_model.time == 1
        assert initial_model.time == 2
        assert _get_displayed_time(context) == 1.0
        assert len(reset_model.datacollector.get_model_vars_dataframe()) == 2
        post_reset_pngs = _get_rendered_pngs(context)
        assert len(post_reset_pngs) == 2
        assert any(
            before != after for before, after in zip(reset_pngs, post_reset_pngs)
        )
