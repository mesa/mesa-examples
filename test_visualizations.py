import runpy
import sys
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import ipyvuetify as v
import ipywidgets
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pytest
import solara
from mesa import Model

REPO_ROOT = Path(__file__).resolve().parent
EXAMPLES_ROOT = REPO_ROOT / "examples"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


@dataclass(frozen=True)
class VisualizationExample:
    name: str
    app_path: Path
    expected_figures: int


REPRESENTATIVE_EXAMPLES = [
    VisualizationExample(
        name="bank_reserves",
        app_path=EXAMPLES_ROOT / "bank_reserves" / "app.py",
        expected_figures=2,
    ),
    VisualizationExample(
        name="zi_double_auction",
        app_path=EXAMPLES_ROOT / "zi_double_auction" / "notebook" / "app.py",
        expected_figures=3,
    ),
    VisualizationExample(
        name="boltzmann_wealth_model_network",
        app_path=EXAMPLES_ROOT / "boltzmann_wealth_model_network" / "app.py",
        expected_figures=2,
    ),
]


def _is_example_module(module) -> bool:
    module_file = getattr(module, "__file__", None)
    if not module_file:
        return False
    try:
        Path(module_file).resolve().relative_to(EXAMPLES_ROOT)
    except ValueError:
        return False
    return True


@contextmanager
def render_example(example: VisualizationExample):
    """Load an example app and render its SolaraViz page in an isolated context."""
    original_sys_path = list(sys.path)
    original_modules = set(sys.modules)
    saved_example_modules = {
        name: sys.modules.pop(name)
        for name, module in list(sys.modules.items())
        if "." not in name and _is_example_module(module)
    }

    sys.path.insert(0, str(example.app_path.parent))
    render_context = None
    try:
        app_namespace = runpy.run_path(str(example.app_path))
        assert "page" in app_namespace, f"{example.name} did not define `page`"
        layout = solara.AppLayout(children=[app_namespace["page"]])
        _, render_context = solara.render(layout, handle_error=False)
        yield render_context, app_namespace
    finally:
        try:
            if render_context is not None:
                render_context.close()
        finally:
            plt.close("all")
            for name in list(sys.modules):
                if name not in original_modules and _is_example_module(
                    sys.modules[name]
                ):
                    sys.modules.pop(name, None)
            sys.modules.update(saved_example_modules)
            sys.path[:] = original_sys_path


def _get_control_buttons(rc) -> tuple[v.Btn, v.Btn]:
    step_btn = rc.find(v.Btn, children=["Step"]).widget
    reset_btn = rc.find(v.Btn, children=["Reset"]).widget
    return step_btn, reset_btn


def _assert_no_error_alerts(rc) -> None:
    alerts = [w.widget for w in rc.find(v.Alert)]
    error_alerts = [
        alert
        for alert in alerts
        if getattr(alert, "type", None) == "error"
        or any("error" in str(child).lower() for child in (alert.children or []))
    ]
    assert not error_alerts, f"Unexpected error alert(s): {error_alerts}"


def _get_displayed_time(rc) -> float:
    time_labels = [
        child
        for match in rc.find(v.Html, tag="span")
        for child in (match.widget.children or [])
        if isinstance(child, str) and child.startswith("Time:")
    ]
    assert len(time_labels) == 1, f"Expected 1 Time label, found {time_labels}"
    return float(time_labels[0].split(":", maxsplit=1)[1].strip())


def _get_rendered_pngs(rc) -> list[bytes]:
    images = [bytes(match.widget.value) for match in rc.find(ipywidgets.Image)]
    for image in images:
        assert image.startswith(PNG_SIGNATURE), "Rendered figure is not a valid PNG"
    return images


@pytest.mark.parametrize("example", REPRESENTATIVE_EXAMPLES, ids=lambda e: e.name)
def test_visualization_initial_render(example: VisualizationExample):
    """Each example visualization should render cleanly with its controls and figures."""
    with render_example(example) as (rc, _):
        _assert_no_error_alerts(rc)

        step_btn, reset_btn = _get_control_buttons(rc)
        assert not step_btn.disabled
        assert not reset_btn.disabled

        assert _get_displayed_time(rc) == 0.0
        pngs = _get_rendered_pngs(rc)
        assert len(pngs) == example.expected_figures


@pytest.mark.parametrize("example", REPRESENTATIVE_EXAMPLES, ids=lambda e: e.name)
def test_visualization_step_updates(example: VisualizationExample):
    """Triggering Step should advance the model and re-render updated visualization figures."""
    with render_example(example) as (rc, _):
        step_btn, _ = _get_control_buttons(rc)
        initial_time = _get_displayed_time(rc)
        initial_pngs = _get_rendered_pngs(rc)

        step_btn.fire_event("click", None)
        step_btn.fire_event("click", None)

        _assert_no_error_alerts(rc)
        stepped_time = _get_displayed_time(rc)
        stepped_pngs = _get_rendered_pngs(rc)

        assert stepped_time > initial_time
        assert len(stepped_pngs) == example.expected_figures
        assert any(
            before != after for before, after in zip(initial_pngs, stepped_pngs)
        ), (
            "Expected at least one rendered visualization figure to update after stepping"
        )


@pytest.mark.parametrize("example", REPRESENTATIVE_EXAMPLES, ids=lambda e: e.name)
def test_visualization_reset_restores_initial_state(example: VisualizationExample):
    """Triggering Reset after stepping should restore initial state and support further stepping."""
    with render_example(example) as (rc, app_namespace):
        initial_models = [
            obj for obj in app_namespace.values() if isinstance(obj, Model)
        ]
        step_btn, reset_btn = _get_control_buttons(rc)
        initial_time = _get_displayed_time(rc)

        step_btn.fire_event("click", None)
        step_btn.fire_event("click", None)

        stepped_time = _get_displayed_time(rc)
        stepped_pngs = _get_rendered_pngs(rc)
        assert stepped_time > initial_time

        reset_btn.fire_event("click", None)

        _assert_no_error_alerts(rc)
        step_btn_after, reset_btn_after = _get_control_buttons(rc)
        assert not step_btn_after.disabled
        assert not reset_btn_after.disabled

        assert _get_displayed_time(rc) == initial_time
        reset_pngs = _get_rendered_pngs(rc)
        assert len(reset_pngs) == example.expected_figures
        assert any(
            before != after for before, after in zip(stepped_pngs, reset_pngs)
        ), "Expected at least one rendered visualization figure to update after reset"

        # Verify the reset visualization can be stepped again cleanly.
        step_btn_after.fire_event("click", None)

        _assert_no_error_alerts(rc)
        post_reset_time = _get_displayed_time(rc)
        post_reset_pngs = _get_rendered_pngs(rc)
        assert post_reset_time > initial_time
        assert len(post_reset_pngs) == example.expected_figures
        assert any(
            before != after for before, after in zip(reset_pngs, post_reset_pngs)
        ), (
            "Expected at least one rendered visualization figure to update when stepping after reset"
        )

        # If the app exposed its initial Model instance, confirm Reset bound a fresh model.
        for initial_model in initial_models:
            assert initial_model.time == stepped_time
