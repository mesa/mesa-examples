import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, ListedColormap
from mesa.visualization import SolaraViz, SpaceRenderer
from mesa.visualization.components import AgentPortrayalStyle, PropertyLayerStyle

try:
    from .agent import AntState
    from .model import AntForaging
except ImportError:
    from agent import AntState
    from model import AntForaging

plt.rcParams["figure.figsize"] = (10, 10)


def agent_portrayal(agent):
    """
    Portrayal for the Ant agents.
    """
    if agent.state == AntState.FORAGING:
        return AgentPortrayalStyle(color="tab:red", size=19)
    elif agent.state == AntState.RETURNING:
        # Gold color for ants carrying food
        return AgentPortrayalStyle(color="gold", size=17)


def property_portrayal(layer):
    """
    Portrayal for the Environment (PropertyLayers).
    """
    if layer == "food":
        # Dense Food clusters
        return PropertyLayerStyle(
            colormap=ListedColormap(["#00000000", "forestgreen"]),  # Transparent for 0
            vmin=0,
            vmax=1,
            alpha=0.8,
            colorbar=False,
        )

    if layer == "pheromone_food":
        # Greenish trails
        cmap = LinearSegmentedColormap.from_list("pher_food", ["#00000000", "lime"])
        return PropertyLayerStyle(
            colormap=cmap, vmin=0.1, vmax=10.0, alpha=0.5, colorbar=False
        )

    if layer == "pheromone_home":
        # Light blue trails
        cmap = LinearSegmentedColormap.from_list(
            "lightblue_grad", [(0, 0, 0, 0), "lightblue"]
        )
        return PropertyLayerStyle(
            colormap=cmap, vmin=0.01, vmax=10.0, alpha=0.6, colorbar=False
        )

    if layer == "home":
        # Blue nest
        return PropertyLayerStyle(
            colormap=ListedColormap(["#00000000", "darkblue"]),
            vmin=0,
            vmax=1,
            alpha=1.0,
            colorbar=False,
        )

    return None


model = AntForaging()
renderer = (
    SpaceRenderer(model, backend="matplotlib")
    .setup_agents(agent_portrayal)
    .setup_property_layer(property_portrayal)
)
renderer.render()

page = SolaraViz(
    model,
    renderer,
    name="Hexagonal Ant Colony",
)
