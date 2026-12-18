from mesa.visualization import SolaraViz, SpaceRenderer, make_plot_component
from mesa.visualization.components import PropertyLayerStyle
from model import GameOfLifeModel


def property_layer_portrayal(layer):
    if layer == "alive":
        return PropertyLayerStyle(
            color="black", alpha=1, colorbar=False, vmin=0, vmax=1
        )
    return None


model_params = {
    "rng": {
        "type": "InputText",
        "value": 42,
        "label": "Random Seed",
    },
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

gol = GameOfLifeModel(width=30, height=30, rng=42)

renderer = (
    SpaceRenderer(gol, backend="matplotlib")
    .setup_structure(alpha=0)
    .setup_property_layer(property_layer_portrayal)
)
renderer.render()

TotalAlivePlot = make_plot_component("Cells alive")

page = SolaraViz(
    gol,
    renderer,
    components=[TotalAlivePlot],
    model_params=model_params,
    name="Game of Life Model",
)
