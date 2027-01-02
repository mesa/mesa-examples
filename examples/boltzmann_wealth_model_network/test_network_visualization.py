import runpy
from contextlib import contextmanager
from pathlib import Path

import pytest
from mesa import Model

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
APP_PATH = Path(__file__).with_name("app.py")


@contextmanager
def _render_boltzmann_network(monkeypatch):
    """Load and render the Boltzmann Network SolaraViz app with scoped cleanup."""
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


def test_initial_view_and_model_parameters(monkeypatch):
    """Initial view should match model_params and render network space with wealth colorbar and Gini plot."""
    with _render_boltzmann_network(monkeypatch) as (app, context, created_models):
        _assert_no_error_alerts(context)
        assert len(created_models) == 1
        model = created_models[0]
        assert model is app["money_model"]

        params = app["model_params"]
        assert model.num_agents == params["n"]["value"]
        assert model.num_nodes == params["num_nodes"]["value"]
        assert len(model.agents) == params["n"]["value"]
        assert len(model.G.nodes) == params["num_nodes"]["value"]
        assert model.scenario.seed_sequence.entropy == params["rng"]["value"]

        # All agents start with equal wealth (1), so initial Gini is 0.
        df = model.datacollector.get_model_vars_dataframe()
        assert len(df) == 1
        assert "Gini" in df.columns
        assert df["Gini"].iloc[0] == pytest.approx(0.0)
        assert sum(agent.wealth for agent in model.agents) == model.num_agents

        # Network space figure should include the wealth colorbar added by post_process.
        fig = app["renderer"].canvas.get_figure()
        assert len(fig.axes) == 2
        assert any(ax.get_ylabel() == "wealth" for ax in fig.axes)

        assert _get_displayed_time(context) == 0.0
        pngs = _get_rendered_pngs(context)
        assert len(pngs) == 2


def test_step_updates_model_and_gini_plot(monkeypatch):
    """Stepping should advance the model, conserve total wealth, and update rendered figures."""
    with _render_boltzmann_network(monkeypatch) as (_, context, created_models):
        model = created_models[0]
        initial_pngs = _get_rendered_pngs(context)
        step_btn, reset_btn = _get_control_buttons(context)
        assert not step_btn.disabled
        assert not reset_btn.disabled

        step_btn.fire_event("click", None)
        step_btn.fire_event("click", None)

        _assert_no_error_alerts(context)
        assert model.time == 2
        assert _get_displayed_time(context) == 2.0
        assert sum(agent.wealth for agent in model.agents) == model.num_agents

        df = model.datacollector.get_model_vars_dataframe()
        assert len(df) == 3
        assert "Gini" in df.columns
        assert (df["Gini"] >= 0.0).all()
        assert (df["Gini"] <= 1.0).all()

        stepped_pngs = _get_rendered_pngs(context)
        assert len(stepped_pngs) == 2
        assert any(
            before != after for before, after in zip(initial_pngs, stepped_pngs)
        ), "Expected network space or Gini plot to update after stepping"


def test_reset_restores_initial_state_and_allows_stepping(monkeypatch):
    """Reset should create a fresh model with configured parameters and support further stepping."""
    with _render_boltzmann_network(monkeypatch) as (app, context, created_models):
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

        params = app["model_params"]
        assert reset_model.num_agents == params["n"]["value"]
        assert reset_model.num_nodes == params["num_nodes"]["value"]
        assert len(reset_model.agents) == params["n"]["value"]
        assert len(reset_model.G.nodes) == params["num_nodes"]["value"]
        assert reset_model.time == 0
        assert (
            sum(agent.wealth for agent in reset_model.agents) == reset_model.num_agents
        )

        df_reset = reset_model.datacollector.get_model_vars_dataframe()
        assert len(df_reset) == 1
        assert df_reset["Gini"].iloc[0] == pytest.approx(0.0)
        assert _get_displayed_time(context) == 0.0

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
        assert (
            sum(agent.wealth for agent in reset_model.agents) == reset_model.num_agents
        )
        assert len(reset_model.datacollector.get_model_vars_dataframe()) == 2

        post_reset_pngs = _get_rendered_pngs(context)
        assert len(post_reset_pngs) == 2
        assert any(
            before != after for before, after in zip(reset_pngs, post_reset_pngs)
        )
