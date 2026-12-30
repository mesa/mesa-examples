from mesa.visualization import (
    SolaraViz,
    SpaceRenderer,
    make_plot_component,
)
from mesa.visualization.components import PropertyLayerStyle

try:
    from .model import GameOfLifeModel
except ImportError:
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
    "rng": {
        "type": "InputText",
        "value": 42,
        "label": "Random Seed",
    },
    "width": {
        "type": "SliderInt",
        "value": 50,
        "label": "Width",
        "min": 5,
        "max": 60,
        "step": 1,
    },
    "height": {
        "type": "SliderInt",
        "value": 50,
        "label": "Height",
        "min": 5,
        "max": 60,
        "step": 1,
    },
    "alive_fraction": {
        "type": "SliderFloat",
        "value": 0.2,
        "label": "Cells initially alive",
        "min": 0,
        "max": 1,
        "step": 0.01,
    },
}


def make_renderer(model):
    """Build the renderer for the session's model."""
    renderer = SpaceRenderer(model, backend="matplotlib").setup_property_layer(
        propertylayer_portrayal
    )
    # Only draw the property layer because cells are stored in a grid property
    # layer rather than as individual agents.
    renderer.draw_property_layer()
    renderer.post_process = post_process
    return renderer


TotalAlivePlot = make_plot_component("Cells alive")


# Create the SolaraViz page. This will automatically create a server and display the
# visualization elements in a web browser.
# Display it using the following command in the example directory:
# solara run app.py
# It will automatically update and display any changes made to this file
def make_model(width=50, height=50, alive_fraction=0.2, rng=42):
    """Build the session's model from the values its controls show."""
    return GameOfLifeModel(
        width=width, height=height, alive_fraction=alive_fraction, rng=rng
    )


page = SolaraViz(
    make_model,
    make_renderer,
    components=[TotalAlivePlot],
    model_params=model_params,
    name="Game of Life (Fast)",
)
page  # noqa: B018
