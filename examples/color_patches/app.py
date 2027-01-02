"""handles the definition of the canvas parameters and
the drawing of the model representation on the canvas
"""

# import webbrowser
try:
    from .color_patches.model import ColorPatches
except ImportError:
    from color_patches.model import ColorPatches
from mesa.visualization import (
    SolaraViz,
    SpaceRenderer,
)
from mesa.visualization.components import AgentPortrayalStyle
from mesa.visualization.user_param import (
    Slider,
)

_COLORS = [
    "Aqua",
    "Blue",
    "Fuchsia",
    "Gray",
    "Green",
    "Lime",
    "Maroon",
    "Navy",
    "Olive",
    "Orange",
    "Purple",
    "Red",
    "Silver",
    "Teal",
    "White",
    "Yellow",
]


grid_rows = 50
grid_cols = 25
cell_size = 10
canvas_width = grid_rows * cell_size
canvas_height = grid_cols * cell_size


def color_patch_draw(cell):
    """This function is registered with the visualization server to be called
    each tick to indicate how to draw the cell in its current state.

    :param cell:  the cell in the simulation

    :return: the portrayal style.
    """
    if cell is None:
        return
    return AgentPortrayalStyle(color=_COLORS[cell.state], size=100)


def make_renderer(model):
    """Build the renderer for the session's model."""
    # The old space drawer took draw_grid=False; hide the grid lines the renderer draws instead.
    renderer = (
        SpaceRenderer(model, backend="matplotlib")
        .setup_structure(alpha=0)
        .setup_agents(color_patch_draw)
    )
    renderer.render()
    return renderer


model_params = {
    "width": Slider(
        "Grid Width",
        grid_rows,
        5,
        100,
    ),
    "height": Slider(
        "Grid Height",
        grid_cols,
        5,
        100,
    ),
}


def make_model(**params):
    """Build the session's model from the values its controls show."""
    return ColorPatches(**params)


page = SolaraViz(
    make_model,
    make_renderer,
    model_params=model_params,
    name="Color Patches",
)
