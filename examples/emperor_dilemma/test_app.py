import importlib

import pytest


@pytest.mark.parametrize("width,height", [(40, 25), (25, 40)])
def test_post_process_space_preserves_axis_limits(width, height):
    """Post-processing must not clip a rectangular grid."""
    pytest.importorskip("solara")
    plt = pytest.importorskip("matplotlib.pyplot")
    pytest.importorskip("altair")
    app = importlib.import_module("examples.emperor_dilemma.app")

    fig, ax = plt.subplots()
    try:
        ax.set_xlim(-0.5, width - 0.5)
        ax.set_ylim(-0.5, height - 0.5)
        xlim, ylim = ax.get_xlim(), ax.get_ylim()

        app.post_process_space(ax)

        assert ax.get_xlim() == xlim
        assert ax.get_ylim() == ylim
    finally:
        plt.close(fig)
