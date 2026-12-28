from mesa.visualization import SolaraViz, SpaceRenderer, make_plot_component
from mesa.visualization.components import PropertyLayerStyle
from model import GameOfLifeModel


def propertylayer_portrayal(layer):
    return PropertyLayerStyle(
        color="black",
        alpha=1.0,
        colorbar=False,
        vmin=0,
        vmax=1,
    )


def post_process(ax):
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])


model_params = {
    "width": {
        "type": "SliderInt",
        "value": 30,
        "label": "Width",
        "min": 5,
        "max": 60,
        "step": 1,
    },
    "height": {
        "type": "SliderInt",
        "value": 30,
        "label": "Height",
        "min": 5,
        "max": 60,
        "step": 1,
    },
    "alive_fraction": {
        "type": "SliderFloat",
        "value": 0.2,
        "label": "Cells alive",
        "min": 0,
        "max": 1,
        "step": 0.01,
    },
}

gol = GameOfLifeModel(
    width=model_params["width"]["value"],
    height=model_params["height"]["value"],
    alive_fraction=model_params["alive_fraction"]["value"],
)

renderer = SpaceRenderer(gol, backend="matplotlib").setup_propertylayer(
    propertylayer_portrayal
)
renderer.draw_propertylayer()
renderer.post_process = post_process

TotalAlivePlot = make_plot_component("Cells alive")

page = SolaraViz(
    gol,
    renderer,
    components=[TotalAlivePlot],
    model_params=model_params,
    name="Game of Life Model",
)
page  # noqa: B018
