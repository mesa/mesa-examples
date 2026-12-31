import importlib

import pytest


@pytest.mark.parametrize("width,height", [(25, 25), (40, 25), (25, 40)])
def test_space_plot_shows_entire_grid(width, height):
    """Post-processing must preserve the renderer's grid bounds after resizing."""
    pytest.importorskip("solara")
    plt = pytest.importorskip("matplotlib.pyplot")
    pytest.importorskip("altair")
    viz = importlib.import_module("mesa.visualization")
    app = importlib.import_module("examples.emperor_dilemma.app")

    model = app.EmperorModel(width=width, height=height, rng=42)
    renderer = viz.SpaceRenderer(model, backend="matplotlib").setup_agents(
        app.emperor_portrayal
    )
    renderer.post_process = app.post_process_space
    renderer.render()
    ax = renderer.canvas
    try:
        renderer.post_process(ax)
        assert ax.get_xlim() == (-0.5, width - 0.5)
        assert ax.get_ylim() == (-0.5, height - 0.5)
    finally:
        plt.close(ax.get_figure())


def test_reset_dimensions_render_in_solara():
    """The renderer copied for Reset must display all configured grid cells."""
    solara = pytest.importorskip("solara")
    plt = pytest.importorskip("matplotlib.pyplot")
    pytest.importorskip("altair")
    viz = importlib.import_module("mesa.visualization.solara_viz")
    app = importlib.import_module("examples.emperor_dilemma.app")

    width, height = app.model_params["width"], app.model_params["height"]
    model = app.EmperorModel(width=width, height=height, rng=42)
    renderer = viz.copy_renderer(app.renderer, model)
    _, context = solara.render(
        viz.SpaceRendererComponent(model, renderer), handle_error=False
    )
    try:
        ax = renderer.canvas
        xmin, xmax = ax.get_xlim()
        ymin, ymax = ax.get_ylim()
        assert xmin <= 0 and xmax >= width - 1
        assert ymin <= 0 and ymax >= height - 1
    finally:
        context.close()
        plt.close(renderer.canvas.get_figure())
