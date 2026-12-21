from mesa.visualization import SolaraViz, SpaceRenderer, make_plot_component
from mesa.visualization.components import AgentPortrayalStyle
from pathogen_outbreak.model import PathogenModel


def make_agent(agent):
    color_map = {
        "healthy": "tab:green",
        "infected": "tab:orange",
        "immune": "tab:blue",
        "dead": "tab:red",
    }
    return AgentPortrayalStyle(
        color=color_map.get(agent.state, "black"),
        size=20,
        marker="s" if not agent.compliant else "o",
    )


# Even the smallest grid must fit 300 citizens, and the smallest population
# must allow 20 initial infections.
model_params = {
    "spread_chance": {
        "type": "SliderFloat",
        "value": 0.6,
        "label": "Transmission probability per exposed turn",
        "min": 0.0,
        "max": 1.0,
        "step": 0.05,
    },
    "death_chance": {
        "type": "SliderFloat",
        "value": 0.1,
        "label": "Death probability per infection",
        "min": 0.0,
        "max": 1.0,
        "step": 0.05,
    },
    "compliance": {
        "type": "SliderFloat",
        "value": 0.7,
        "label": "Quarantine Compliance Rate",
        "min": 0.0,
        "max": 1.0,
        "step": 0.1,
    },
    "n": {
        "type": "SliderInt",
        "value": 100,
        "label": "Citizens",
        "min": 20,
        "max": 300,
        "step": 10,
    },
    "infn": {
        "type": "SliderInt",
        "value": 5,
        "label": "Infected",
        "min": 1,
        "max": 20,
        "step": 1,
    },
    "width": {"type": "SliderInt", "value": 20, "label": "Width", "min": 18, "max": 50},
    "height": {
        "type": "SliderInt",
        "value": 20,
        "label": "Height",
        "min": 18,
        "max": 50,
    },
}

model = PathogenModel(
    **{key: param["value"] for key, param in model_params.items()}, rng=42
)

renderer = SpaceRenderer(model, backend="matplotlib").setup_agents(make_agent)
renderer.render()

graph_ot = make_plot_component(["healthy", "infected", "immune", "dead", "quarantine"])

page = SolaraViz(
    model,
    renderer,
    components=[graph_ot],
    model_params=model_params,
    name="Compliance/Quarantine during Outbreak Model",
)
