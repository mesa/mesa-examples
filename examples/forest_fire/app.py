from forest_fire.model import ForestFire
from mesa.visualization import (
    SolaraViz,
    SpaceRenderer,
    make_plot_component,
)
from mesa.visualization.components import AgentPortrayalStyle
from mesa.visualization.user_param import (
    Slider,
)

COLORS = {"Fine": "#00AA00", "On Fire": "#880000", "Burned Out": "#000000"}


def forest_fire_portrayal(tree):
    if tree is None:
        return
    # One cell is 4.75 pixels wide at the app's default figure: Figure() with
    # constrained_layout is 6.4x4.8 inches at 100 dpi, and set_aspect("equal")
    # fits the 100x100 grid into the 471 pixel square that is left over. The side
    # of a square marker is sqrt(size) points, so 14 comes to 5.2 pixels, which
    # covers the cell with about 10% to spare. That margin keeps neighbouring
    # trees touching when the layout shifts a little; at 10.5 the squares left
    # 8% of the grid showing as white lines. A different grid or figure size
    # needs its own number.
    return AgentPortrayalStyle(
        color=COLORS[tree.condition], marker="s", size=14, linewidths=0
    )


def post_process_space(ax):
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])


def post_process_lines(ax):
    ax.legend(loc="center left", bbox_to_anchor=(1, 0.9))


lineplot_component = make_plot_component(
    COLORS,
    post_process=post_process_lines,
)

model = ForestFire()
# The old space drawer took draw_grid=False; hide the grid lines the renderer draws instead.
renderer = (
    SpaceRenderer(model, backend="matplotlib")
    .setup_structure(alpha=0)
    .setup_agents(forest_fire_portrayal)
)
renderer.render()
renderer.post_process = post_process_space
model_params = {
    "height": 100,
    "width": 100,
    "density": Slider("Tree density", 0.65, 0.01, 1.0, 0.01),
}
page = SolaraViz(
    model,
    renderer,
    components=[lineplot_component],
    model_params=model_params,
    name="Forest Fire",
)
