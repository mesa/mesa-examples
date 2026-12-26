from bank_reserves.agents import Person
from bank_reserves.model import BankReservesModel
from mesa.visualization import SolaraViz, SpaceRenderer, make_plot_component
from mesa.visualization.components import AgentPortrayalStyle
from mesa.visualization.user_param import Slider

# The colors here are taken from Matplotlib's tab10 palette
# Green
RICH_COLOR = "#2ca02c"
# Red
POOR_COLOR = "#d62728"
# Blue
MID_COLOR = "#1f77b4"


def person_portrayal(agent):
    if not isinstance(agent, Person):
        return None

    # set agent color based on savings and loans
    if agent.savings > agent.model.rich_threshold:
        color = RICH_COLOR
    elif agent.loans > 10:
        color = POOR_COLOR
    else:
        color = MID_COLOR

    return AgentPortrayalStyle(color=color, size=50, marker="o")


def post_process_space(ax):
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])


def post_process_lines(ax):
    ax.legend(loc="center left", bbox_to_anchor=(1, 0.9))


model_params = {
    "init_people": Slider("People", 25, 1, 200),
    "rich_threshold": Slider("Rich Threshold", 10, 1, 20),
    "reserve_percent": Slider("Reserves", 50, 1, 100),
}

# Use the same slider values on first load as SolaraViz uses on Reset.
model = BankReservesModel(
    **{name: slider.value for name, slider in model_params.items()}
)

# Keep the full grid in view even when only a few cells are occupied.
renderer = (
    SpaceRenderer(model, backend="matplotlib")
    .setup_structure(alpha=0)
    .setup_agents(person_portrayal)
)
renderer.render()
renderer.post_process = post_process_space

lineplot_component = make_plot_component(
    {"Rich": RICH_COLOR, "Poor": POOR_COLOR, "Middle Class": MID_COLOR},
    post_process=post_process_lines,
)

page = SolaraViz(
    model,
    renderer,
    components=[lineplot_component],
    model_params=model_params,
    name="Bank Reserves Model",
)
page  # noqa
