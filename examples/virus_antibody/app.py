import weakref

from matplotlib.markers import MarkerStyle
from mesa.visualization import (
    Slider,
    SolaraViz,
    SpaceRenderer,
    make_plot_component,
)
from mesa.visualization.components import AgentPortrayalStyle
from virus_antibody.agents import AntibodyAgent, VirusAgent
from virus_antibody.model import VirusAntibodyModel

# Style and portrayals
MARKER_CACHE = {}
MARKER_CACHE["antibody"] = MarkerStyle("o")
MARKER_CACHE["virus"] = MarkerStyle("*")


def agent_portrayal(agent):
    """Portray an agent for visualization."""
    if isinstance(agent, AntibodyAgent):
        if isinstance(agent.target, weakref.ReferenceType):
            target_obj = agent.target()  # dereference the weakref
        else:
            target_obj = agent.target

        if target_obj == agent:
            # gray if ko
            color = "gray"

        elif target_obj is None:
            # Blue if moving
            color = "blue"

        else:
            # Purple if aiming for virus
            color = "purple"

        return AgentPortrayalStyle(
            marker=MARKER_CACHE["antibody"], color=color, size=30
        )

    elif isinstance(agent, VirusAgent):
        return AgentPortrayalStyle(marker=MARKER_CACHE["virus"], color="red", size=50)


# Setup model parameters for the visualization interface
model_params = {
    "rng": {
        "type": "InputText",
        "value": 42,
        "label": "Random Seed",
    },
    "initial_antibody": Slider(
        label="Number of antibodies",
        value=20,
        min=1,
        max=50,
        step=1,
    ),
    "antibody_duplication_rate": Slider(
        label="Rate of duplication for antibodies",
        value=0.01,
        min=0,
        max=0.05,
        step=0.001,
    ),
    "initial_viruses": Slider(
        label="Number of viruses",
        value=20,
        min=1,
        max=50,
        step=1,
    ),
    "virus_duplication_rate": Slider(
        label="Rate of duplication for viruses",
        value=0.01,
        min=0,
        max=0.05,
        step=0.001,
    ),
    "virus_mutation_rate": Slider(
        label="Rate of mutation for viruses",
        value=0.05,
        min=0,
        max=0.3,
        step=0.01,
    ),
}


# Visualization and plots


def post_process_lines(ax):
    ax.legend(loc="center left", bbox_to_anchor=(1, 0.9))


agents_lineplot_component = make_plot_component(
    {"Antibodies": "tab:blue", "Viruses": "tab:red"},
    post_process=post_process_lines,
)


def make_renderer(model):
    """Build the renderer for the session's model."""
    renderer = SpaceRenderer(model, backend="matplotlib").setup_agents(agent_portrayal)
    renderer.render()
    return renderer


def make_model(
    rng=42,
    initial_antibody=20,
    antibody_duplication_rate=0.01,
    initial_viruses=20,
    virus_duplication_rate=0.01,
    virus_mutation_rate=0.05,
):
    """Build the session's model from the values its controls show."""
    return VirusAntibodyModel(
        rng=rng,
        initial_antibody=initial_antibody,
        antibody_duplication_rate=antibody_duplication_rate,
        initial_viruses=initial_viruses,
        virus_duplication_rate=virus_duplication_rate,
        virus_mutation_rate=virus_mutation_rate,
    )


page = SolaraViz(
    make_model,
    make_renderer,
    components=[agents_lineplot_component],
    model_params=model_params,
    name="Virus/Antibody",
)

page  # noqa
