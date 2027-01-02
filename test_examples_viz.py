"""Render the example apps and check they follow their own controls.

These tests need the visualization stack (solara, matplotlib, altair), which the
model tests in test_examples.py do not. They are skipped when it is not
installed, so the plain ``mesa[network]`` jobs keep running the model tests
alone.

Each example is opened once, then either one control is moved before Reset or
Reset is pressed untouched. The assertions only look at the parameters that
differed between the controls and the model before #573, plus the seed the
controls give the model and the absence of an error after Reset.
"""

import runpy
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from collections.abc import Callable

import pytest
from mesa import Model

matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")
pytest.importorskip("altair")
solara = pytest.importorskip("solara")
vw = pytest.importorskip("ipyvuetify")
plt = pytest.importorskip("matplotlib.pyplot")

REPO_ROOT = Path(__file__).resolve().parent
EXAMPLES_ROOT = REPO_ROOT / "examples"


@dataclass(frozen=True)
class ExampleCase:
    """One example app and the parameters its controls must drive."""

    name: str
    model: str
    #: parameters that the model starts with, as read() reports them
    startup: dict[str, Any]
    #: what read() reports about a model, limited to the parameters of #573
    read: Callable[[Any], dict[str, Any]]
    #: the control moved before Reset, and the value it is set to
    control: str
    value: Any
    #: read() values expected after moving the control
    changed: dict[str, Any] = field(default_factory=dict)


CASES = [
    ExampleCase(
        name="deffuant_weisbuch",
        model="DeffuantWeisbuchModel",
        startup={"n": 20, "epsilon": 0.2, "mu": 0.5, "agents": 20},
        read=lambda m: {
            "n": m.n,
            "epsilon": m.epsilon,
            "mu": m.mu,
            "agents": len(m.agents),
        },
        control="Number of agents:",
        value=30,
        changed={"n": 30, "agents": 30},
    ),
    ExampleCase(
        name="aco_tsp",
        model="AcoTspModel",
        startup={
            "num_agents": 100,
            "cities": 100,
            "first_city": (1380.0, 939.0),
            "alphas": {1.0},
        },
        read=lambda m: {
            "num_agents": m.num_agents,
            "cities": m.tsp_graph.num_cities,
            "first_city": m.tsp_graph.pos[1],
            "alphas": {agent.alpha for agent in m.agents},
        },
        control="Alpha: pheromone exponent",
        value=2.0,
        changed={"alphas": {2.0}},
    ),
    ExampleCase(
        name="color_patches",
        model="ColorPatches",
        startup={"dimensions": (50, 25)},
        read=lambda m: {"dimensions": m.grid.dimensions},
        control="Grid Width",
        value=30,
        changed={"dimensions": (30, 25)},
    ),
    ExampleCase(
        name="emperor_dilemma",
        model="EmperorModel",
        startup={
            "width": 40,
            "height": 25,
            "fraction_true_believers": 0.05,
            "k": 0.125,
            "homophily": False,
        },
        read=lambda m: {
            "width": m.width,
            "height": m.height,
            "fraction_true_believers": m.fraction_true_believers,
            "k": m.k,
            "homophily": m.homophily,
        },
        control="Fraction True Believers",
        value=0.5,
        changed={"fraction_true_believers": 0.5},
    ),
    ExampleCase(
        name="axelrod_culture",
        model="AxelrodModel",
        startup={"width": 10, "height": 10, "f": 3, "q": 3, "culture": 3},
        read=lambda m: {
            "width": m.width,
            "height": m.height,
            "f": m.f,
            "q": m.q,
            "culture": len(m.agents[0].culture),
        },
        control="Features (F)",
        value=5,
        changed={"f": 5, "culture": 5},
    ),
    ExampleCase(
        name="conways_game_of_life_fast",
        model="GameOfLifeModel",
        startup={"dimensions": (50, 50)},
        read=lambda m: {"dimensions": m.grid.dimensions},
        control="Width",
        value=20,
        changed={"dimensions": (20, 50)},
    ),
    ExampleCase(
        name="virus_antibody",
        model="VirusAntibodyModel",
        startup={
            "initial_antibody": 20,
            "antibody_duplication_rate": 0.01,
            "initial_viruses": 20,
            "virus_duplication_rate": 0.01,
            "virus_mutation_rate": 0.05,
        },
        read=lambda m: {
            "initial_antibody": m.initial_antibody,
            "antibody_duplication_rate": m.antibody_duplication_rate,
            "initial_viruses": m.initial_viruses,
            "virus_duplication_rate": m.virus_duplication_rate,
            "virus_mutation_rate": m.virus_mutation_rate,
        },
        control="Number of antibodies",
        value=30,
        changed={"initial_antibody": 30},
    ),
]


def _control_value(spec):
    """The value a SolaraViz control starts with."""
    if isinstance(spec, dict) and "value" in spec:
        return spec["value"]
    return spec


def _record_models(monkeypatch):
    """Record every model the app builds, whichever factory builds it."""
    created = []
    original_init = Model.__init__

    def recording_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        created.append(self)

    monkeypatch.setattr(Model, "__init__", recording_init)
    return created


def _button(rc, label):
    return rc.find(vw.Btn, children=[label]).widget


def _set_slider(rc, label, value):
    slider = next(w.widget for w in rc.find(vw.Slider) if w.widget.label == label)
    slider.v_model = value


def _assert_no_error_alert(rc):
    """A renderer that raises shows an error alert and still builds the model."""
    alerts = [w.widget for w in rc.find(vw.Alert)]
    errors = [alert for alert in alerts if getattr(alert, "type", None) == "error"]
    assert not errors, f"the app showed an error: {errors}"


@contextmanager
def _rendered_app(monkeypatch, case):
    """Run an example's app.py as part of the examples package and render its page."""
    directory = EXAMPLES_ROOT / case.name
    monkeypatch.chdir(directory)
    # The run name is package-qualified so the app's relative imports resolve to
    # its own model; nothing has to be left on sys.path or cleaned out of
    # sys.modules afterwards.
    namespace = runpy.run_path(
        str(directory / "app.py"), run_name=f"examples.{case.name}.app"
    )
    assert "page" in namespace, f"{case.name} did not define `page`"
    created = _record_models(monkeypatch)
    _, rc = solara.render(
        solara.AppLayout(children=[namespace["page"]]), handle_error=False
    )
    try:
        yield namespace, created, rc
    finally:
        rc.close()
        plt.close("all")


def _open_and_reset(monkeypatch, case, control=None, value=None):
    """Open the app, optionally move one control, press Reset, return the models."""
    with _rendered_app(monkeypatch, case) as (namespace, created, rc):
        assert len(created) == 1, "opening the page builds one model from the controls"
        if control is not None:
            _set_slider(rc, control, value)
        _button(rc, "Reset").click()
        assert len(created) == 2, "Reset builds a new model"
        assert created[1] is not created[0]
        _assert_no_error_alert(rc)
    return namespace, created[0], created[1]


@pytest.mark.parametrize("case", CASES, ids=[case.name for case in CASES])
def test_reset_uses_the_changed_control(monkeypatch, case):
    _, first, second = _open_and_reset(monkeypatch, case, case.control, case.value)

    assert case.read(first) == case.startup
    assert case.read(second) == {**case.startup, **case.changed}


@pytest.mark.parametrize("case", CASES, ids=[case.name for case in CASES])
def test_untouched_reset_keeps_the_startup_parameters(monkeypatch, case):
    """Reset without changing controls keeps the parameters of #573 (issue #573)."""
    namespace, first, second = _open_and_reset(monkeypatch, case)

    assert case.read(first) == case.startup
    assert case.read(second) == case.startup
    seed = _control_value(namespace["model_params"].get("rng"))
    if seed is not None:
        assert first.scenario.seed_sequence.entropy == seed
        assert second.scenario.seed_sequence.entropy == seed
