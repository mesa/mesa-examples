from hex_snowflake.model import HexSnowflake
from mesa.visualization import SolaraViz, SpaceRenderer
from mesa.visualization.components import AgentPortrayalStyle


def agent_portrayal(agent):
    """Portrayal for the Cell agents: black when alive, white when dead."""
    return AgentPortrayalStyle(color="black" if agent.is_alive else "white")


model = HexSnowflake()
renderer = SpaceRenderer(model, backend="matplotlib").setup_agents(agent_portrayal)
renderer.render()

page = SolaraViz(
    model,
    renderer,
    name="Hex Snowflake",
)
