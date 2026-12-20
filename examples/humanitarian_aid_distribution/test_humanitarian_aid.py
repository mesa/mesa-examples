"""Regression tests for humanitarian_aid_distribution critical-days timeout."""

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from humanitarian_aid_distribution.agents import Beneficiary, Truck
from humanitarian_aid_distribution.model import HumanitarianModel


def test_critical_beneficiary_dies_on_day_7():
    """Beneficiary becoming critical on day 1 with threshold=5 dies on day 7."""
    model = HumanitarianModel(
        num_beneficiaries=1,
        num_trucks=0,
        rng=42,
        critical_days_threshold=5,
    )
    beneficiary = next(a for a in model.agents if isinstance(a, Beneficiary))
    beneficiary.water_urgency = 88  # Reaches CRITICAL (90) on step 1
    beneficiary.water_decay = 2
    beneficiary.food_decay = 0

    for _ in range(6):
        model.step()
        assert model.get_total_deaths(model) == 0

    model.step()
    assert model.get_total_deaths(model) == 1


@pytest.mark.parametrize("truck_first", [True, False])
def test_deadline_day_activation_order_through_model_step(truck_first):
    """On day 7, a truck saves the beneficiary only if activated before them."""
    model = HumanitarianModel(
        num_beneficiaries=1,
        num_trucks=1,
        rng=42,
        critical_days_threshold=5,
    )
    beneficiary = next(a for a in model.agents if isinstance(a, Beneficiary))
    truck = next(a for a in model.agents if isinstance(a, Truck))

    beneficiary.cell = model.grid[(19, 19)]
    beneficiary.water_urgency = 88  # Reaches CRITICAL (90) on step 1
    beneficiary.water_decay = 2
    beneficiary.food_decay = 0

    # Advance through day 6 so the critical timeout expires before day 7.
    for _ in range(6):
        model.step()
    assert model.get_total_deaths(model) == 0

    # Place truck on the beneficiary's cell and run day 7 through model.step().
    truck.cell = beneficiary.cell
    truck.target = beneficiary
    beneficiary.claimed_by = truck

    def ordered_shuffle(agents):
        agents.sort(key=lambda a: 0 if isinstance(a, Truck) == truck_first else 1)

    with patch.object(model.random, "shuffle", side_effect=ordered_shuffle):
        model.step()

    if truck_first:
        assert model.get_total_deaths(model) == 0
        assert beneficiary.state != "dead"
    else:
        assert model.get_total_deaths(model) == 1
