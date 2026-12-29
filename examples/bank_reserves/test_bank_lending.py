import math
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[2]


def _load_agents_module(example: str):
    example_dir = str(_ROOT / "examples" / example)
    if example_dir not in sys.path:
        sys.path.insert(0, example_dir)
    if example == "bank_reserves":
        from bank_reserves.agents import Bank, Person
    else:
        from charts.agents import Bank, Person
    return Bank, Person


def _make_person(
    Bank, Person, *, deposits=100, reserve_percent=50, savings=60, wallet=-20
):
    from mesa import Model

    model = Model(rng=42)
    bank = Bank(model, reserve_percent=reserve_percent)
    bank.deposits = deposits
    bank.bank_balance()
    if example_uses_moore(Person):
        person = Person(model, True, bank, 10)
    else:
        person = Person(model, bank, 10)
    person.savings = savings
    person.wallet = wallet
    return bank, person


def example_uses_moore(person_cls):
    import inspect

    return "moore" in inspect.signature(person_cls.__init__).parameters


@pytest.mark.parametrize("example", ["bank_reserves", "charts"])
def test_withdraw_refreshes_bank_lending_capacity(example):
    Bank, Person = _load_agents_module(example)
    bank, person = _make_person(
        Bank, Person, deposits=100, reserve_percent=50, savings=60, wallet=-20
    )
    assert bank.bank_to_loan == 50

    person.withdraw_from_savings(60)
    assert bank.deposits == 40
    assert bank.reserves == 20
    assert bank.bank_to_loan == 20


@pytest.mark.parametrize("example", ["bank_reserves", "charts"])
def test_invalid_loans_do_not_modify_state(example):
    Bank, Person = _load_agents_module(example)
    bank, person = _make_person(
        Bank, Person, deposits=100, reserve_percent=50, savings=0, wallet=-20
    )

    for bad in (0, -5, math.nan, math.inf, -math.inf, 51):
        person.take_out_loan(bad)
        assert person.loans == 0
        assert person.wallet == -20
        assert bank.bank_loans == 0
        assert bank.bank_to_loan == 50
