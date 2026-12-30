"""Render the example apps and check they follow their own controls.

These tests need the visualization stack (solara, matplotlib, altair), which
the model tests in test_examples.py do not. They are skipped when it is not
installed, so the plain ``mesa[network]`` jobs keep running the model tests
alone.
"""

import importlib.util
import sys

import pytest

pytest.importorskip("solara")
pytest.importorskip("matplotlib")
pytest.importorskip("altair")

import ipyvuetify as vw
import solara


def _load_app(monkeypatch, example):
    """Import an example's app module with its own directory on the path."""
    app_path = (
        pytest.importorskip("pathlib").Path(__file__).with_name("examples")
        / example
        / "app.py"
    )
    monkeypatch.chdir(app_path.parent)
    monkeypatch.syspath_prepend(str(app_path.parent))
    # Examples that keep their model in a plain model.py all import it as
    # "model"; drop the one an earlier example left behind.
    for name, module in list(sys.modules.items()):
        path = getattr(module, "__file__", None) or ""
        if path.endswith("model.py") and not path.startswith(str(app_path.parent)):
            monkeypatch.delitem(sys.modules, name)
    spec = importlib.util.spec_from_file_location(f"example_app_{example}", app_path)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    return module


def _record_models(monkeypatch, app, class_name):
    """Record every model the app builds, keeping the app's own factory."""
    created = []
    original = getattr(app, class_name)

    def recording(*args, **kwargs):
        model = original(*args, **kwargs)
        created.append(model)
        return model

    monkeypatch.setattr(app, class_name, recording)
    return created


def _render(app):
    _, rc = solara.render(solara.AppLayout(children=[app.page]), handle_error=False)
    return rc


def _button(rc, label):
    return rc.find(vw.Btn, children=[label]).widget


def _set_slider(rc, label, value):
    slider = next(w.widget for w in rc.find(vw.Slider) if w.widget.label == label)
    slider.v_model = value


def _open_and_reset(monkeypatch, example, class_name, slider_label, new_value):
    """Render the app, move one control, press Reset, and return both models."""
    app = _load_app(monkeypatch, example)
    created = _record_models(monkeypatch, app, class_name)
    rc = _render(app)
    try:
        assert len(created) == 1, "opening the page builds one model from the controls"
        _set_slider(rc, slider_label, new_value)
        _button(rc, "Reset").click()
        assert len(created) == 2, "Reset builds a new model"
        assert created[1] is not created[0]
    finally:
        rc.close()
    return created


def test_deffuant_weisbuch_reset_uses_the_agent_slider(monkeypatch):
    first, second = _open_and_reset(
        monkeypatch,
        "deffuant_weisbuch",
        "DeffuantWeisbuchModel",
        "Number of agents:",
        30,
    )
    assert (first.n, first.epsilon, first.mu) == (20, 0.2, 0.5)
    assert second.n == 30
    assert len(second.agents) == 30


def test_aco_tsp_starts_from_the_kroa100_instance(monkeypatch):
    first, second = _open_and_reset(
        monkeypatch, "aco_tsp", "AcoTspModel", "Alpha: pheromone exponent", 2.0
    )
    # The cities are the ones in kroA100.tsp, not a stand-in graph.
    assert first.num_agents == first.tsp_graph.num_cities == 100
    assert first.tsp_graph.pos[1] == (1380.0, 939.0)
    assert {agent.alpha for agent in second.agents} == {2.0}


def test_color_patches_reset_uses_the_width_slider(monkeypatch):
    first, second = _open_and_reset(
        monkeypatch, "color_patches", "ColorPatches", "Grid Width", 30
    )
    assert first.grid.dimensions == (50, 25)
    assert second.grid.dimensions == (30, 25)


def test_emperor_dilemma_reset_uses_the_believers_slider(monkeypatch):
    first, second = _open_and_reset(
        monkeypatch,
        "emperor_dilemma",
        "EmperorModel",
        "Fraction True Believers",
        0.5,
    )
    assert first.fraction_true_believers == 0.05
    assert second.fraction_true_believers == 0.5


def test_axelrod_culture_reset_uses_the_features_slider(monkeypatch):
    first, second = _open_and_reset(
        monkeypatch, "axelrod_culture", "AxelrodModel", "Features (F)", 5
    )
    assert first.f == 3
    assert second.f == 5
    assert len(second.agents[0].culture) == 5


def test_conways_game_of_life_reset_uses_the_width_slider(monkeypatch):
    first, second = _open_and_reset(
        monkeypatch, "conways_game_of_life_fast", "GameOfLifeModel", "Width", 20
    )
    assert first.grid.dimensions == (50, 50)
    assert second.grid.dimensions == (20, 50)


def test_virus_antibody_reset_uses_the_antibody_slider(monkeypatch):
    first, second = _open_and_reset(
        monkeypatch, "virus_antibody", "VirusAntibodyModel", "Number of antibodies", 30
    )
    assert first.initial_antibody == 20
    assert second.initial_antibody == 30
