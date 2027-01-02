from mesa.visualization import SolaraViz, SpaceRenderer, make_plot_component
from mesa.visualization.components import AgentPortrayalStyle

try:
    from .cholera_voronoi.agents import INFECTIOUS, Person, Pump
    from .cholera_voronoi.model import Cholera
except ImportError:
    from cholera_voronoi.agents import INFECTIOUS, Person, Pump
    from cholera_voronoi.model import Cholera


def agent_portrayal(agent):
    """Portray pumps and people on the Voronoi grid."""
    if isinstance(agent, Pump):
        if agent.closed:
            return AgentPortrayalStyle(color="black", size=60, marker="X")
        if agent.state == INFECTIOUS:
            return AgentPortrayalStyle(color="tab:orange", size=60, marker="^")
        return AgentPortrayalStyle(color="tab:blue", size=50, marker="^")
    if isinstance(agent, Person):
        return AgentPortrayalStyle(color="tab:gray", size=2)
    return AgentPortrayalStyle(color="black", size=5)


model_params = {
    "pumps_neighbor_contamination_chance": {
        "type": "SliderFloat",
        "label": "Neighbouring pump contamination probability",
        "value": 0.2,
        "min": 0.0,
        "max": 1.0,
        "step": 0.05,
    },
    "pumps_person_contamination_chance": {
        "type": "SliderFloat",
        "label": "Person contamination probability",
        "value": 0.2,
        "min": 0.0,
        "max": 1.0,
        "step": 0.05,
    },
    "recovery_chance": {
        "type": "SliderFloat",
        "label": "Recovery probability",
        "value": 0.2,
        "min": 0.0,
        "max": 1.0,
        "step": 0.05,
    },
    "mortality_chance": {
        "type": "SliderFloat",
        "label": "Mortality probability",
        "value": 0.1,
        "min": 0.0,
        "max": 1.0,
        "step": 0.05,
    },
    "movement_chance": {
        "type": "SliderFloat",
        "label": "Probability of moving to a neighbouring cell",
        "value": 0.1,
        "min": 0.0,
        "max": 1.0,
        "step": 0.05,
    },
    "cases_ratio_to_fix_pump": {
        "type": "SliderFloat",
        "label": "Cases ratio at which a pump is fixed",
        "value": 0.9,
        "min": 0.0,
        "max": 1.0,
        "step": 0.05,
    },
}

model = Cholera(rng=42)

renderer = SpaceRenderer(model, backend="matplotlib").setup_agents(agent_portrayal)
renderer.render()

plot_component = make_plot_component(["Susceptible", "Infectious", "Removed"])

page = SolaraViz(
    model,
    renderer,
    components=[plot_component],
    model_params=model_params,
    name="John Snow Cholera Model on a Voronoi Grid",
)
