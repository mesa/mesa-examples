"""Watch the predator hunt and compare shy and bold prey."""

from matplotlib.lines import Line2D
from mesa.visualization import Slider, SolaraViz, SpaceRenderer, make_plot_component
from mesa.visualization.components import AgentPortrayalStyle

if __package__:
    from .model import PredatorStalking
else:
    from model import PredatorStalking

COLORS = {
    "Rest": "#646879",
    "Stalk": "#7c3caa",
    "Chase": "#c53224",
    "Graze": "#13775c",
    "Flee": "#e79008",
}


def agent_portrayal(agent):
    """Use shape for temperament and color for the current action."""
    predator = agent is agent.model.predator
    x, y = agent.position_now
    return AgentPortrayalStyle(
        x=x,
        y=y,
        marker="^" if predator else ("o" if agent.shy else "s"),
        color=COLORS.get(agent.action_name, COLORS["Rest"]),
        size=150 if predator else 55,
        zorder=2 if predator else 1,
    )


def field_legend(ax):
    ax.set_title("Predator (triangle)    Shy (circle)    Bold (square)")
    handles = [
        Line2D([], [], color=color, label=name, linewidth=4)
        for name, color in COLORS.items()
    ]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1, 1))


model = PredatorStalking(rng=42)
renderer = SpaceRenderer(model, backend="matplotlib").setup_agents(agent_portrayal)
renderer.post_process = field_legend
renderer.render()

model_params = {
    "n_prey": Slider("Initial prey", 16, 1, 40, 1),
    "shy_fraction": Slider("Fraction shy", 0.5, 0.0, 1.0, 0.1),
    "max_sprints": Slider("Sprints per chase", 4, 1, 8, 1),
    "rng": Slider("Random seed", 42, 0, 100, 1),
}
outcomes = make_plot_component({"Catches": COLORS["Chase"], "Give-ups": "#3368a3"})

page = SolaraViz(
    model,
    renderer,
    components=[outcomes],
    model_params=model_params,
    name="Predator Stalking",
)
