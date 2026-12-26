from pathlib import Path

import geopandas as gpd
import libpysal
import mesa
import mesa_geo as mg

script_directory = Path(__file__).resolve().parent


def get_largest_connected_components(gdf):
    """Get the largest connected component of a GeoDataFrame."""
    # create spatial weights matrix
    w = libpysal.weights.Queen.from_dataframe(
        gdf, use_index=True, silence_warnings=True
    )
    # get component labels
    gdf["component"] = w.component_labels
    # get the largest component
    largest_component = gdf["component"].value_counts().idxmax()
    # subset the GeoDataFrame
    gdf = gdf[gdf["component"] == largest_component]
    return gdf


class SchellingAgent(mg.GeoAgent):
    """Schelling segregation agent."""

    def __init__(self, model, geometry, crs, agent_type=None):
        """Create a new Schelling agent.

        Args:
            unique_id: Unique identifier for the agent.
            agent_type: Indicator for the agent's type (minority=1, majority=0)
        """
        super().__init__(model, geometry, crs)
        self.atype = agent_type

    def step(self):
        """Advance agent one step."""
        similar = 0
        different = 0
        neighbors = self.model.space.get_neighbors(self)
        if neighbors:
            for neighbor in neighbors:
                if neighbor.atype is None:
                    continue
                elif neighbor.atype == self.atype:
                    similar += 1
                else:
                    different += 1

        # Unhappy occupants can move only if there is a vacancy.
        if similar < different:
            empties = [a for a in self.model.space.agents if a.atype is None]
            if not empties:
                return

            new_region = self.random.choice(empties)
            new_region.atype = self.atype
            self.atype = None
        else:
            self.model.happy += 1

    def __repr__(self):
        return "Agent " + str(self.unique_id)


class GeoSchelling(mesa.Model):
    """Model class for the Schelling segregation model."""

    def __init__(self, density=0.6, minority_pc=0.2, export_data=False, rng=None):
        super().__init__(rng=rng)
        self.density = density
        self.minority_pc = minority_pc
        self.export_data = export_data

        self.space = mg.GeoSpace(warn_crs_conversion=False)

        self.happy = 0
        self.datacollector = mesa.DataCollector({"happy": "happy"})

        self.running = True

        # Set up the grid with patches for every NUTS region
        ac = mg.AgentCreator(SchellingAgent, model=self)
        data_path = script_directory / "data/nuts_rg_60M_2013_lvl_2.geojson"
        agents_gdf = gpd.read_file(data_path)
        agents_gdf = get_largest_connected_components(agents_gdf)
        agents = ac.from_GeoDataFrame(agents_gdf)
        self.space.add_agents(agents)

        # Set up agents
        for agent in agents:
            if self.random.random() < self.density:
                if self.random.random() < self.minority_pc:
                    agent.atype = 1
                else:
                    agent.atype = 0

    def export_agents_to_file(self) -> None:
        self.space.get_agents_as_GeoDataFrame(agent_cls=SchellingAgent).to_crs(
            "epsg:4326"
        ).to_file("data/schelling_agents.geojson", driver="GeoJSON")

    def step(self):
        """Run one step and stop if everyone is happy or all regions are occupied."""
        self.happy = 0  # Reset counter of happy agents
        # Only step the regions that are occupied now, so that an agent that moves
        # doesn't act again in its new region during the same step.
        occupied = self.agents.select(lambda agent: agent.atype is not None)
        occupied.shuffle_do("step")
        self.datacollector.collect(self)

        if self.happy == len(occupied) or len(occupied) == len(self.agents):
            self.running = False

        if not self.running and self.export_data:
            self.export_agents_to_file()
