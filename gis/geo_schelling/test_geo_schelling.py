from model import GeoSchelling


def test_full_density_model_can_step_multiple_times():
    model = GeoSchelling(density=1)
    agent, neighbor = list(model.agents)[:2]
    agent.atype = 0
    neighbor.atype = 1

    def get_neighbors(_agent):
        return [neighbor]

    model.space.get_neighbors = get_neighbors

    agent.step()
    assert agent.atype == 0

    for _ in range(3):
        model.step()
