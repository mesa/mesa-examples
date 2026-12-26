import numpy as np
from el_farol.model import ElFarolBar

crowd_threshold = 60


def test_convergence():
    # Testing that the attendance converges to crowd_threshold
    attendances = []
    for seed in range(10):
        model = ElFarolBar(
            num_agents=100,
            crowd_threshold=crowd_threshold,
            memory_size=10,
            rng=seed,
        )
        model.run_for(100)
        attendances.append(model.attendance)
    mean = np.mean(attendances)
    standard_deviation = np.std(attendances)
    deviation = abs(mean - crowd_threshold)
    assert deviation < standard_deviation


def test_seeded_reproducibility():
    model1 = ElFarolBar(rng=42)
    model2 = ElFarolBar(rng=42)
    model1.run_for(30)
    model2.run_for(30)

    assert model1.history == model2.history
