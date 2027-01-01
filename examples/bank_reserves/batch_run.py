"""Bank Reserves batch runner using Mesa's experimental scenarios API.

Each row in ``BankReservesModel_Data.csv`` represents step-level model metrics
for a single ``(scenario, replication)`` run (including the initial step 0),
rather than individual agent wealth records. Columns include:

- ``RunId``: Sequential index for each succeeded run.
- ``iteration``: Replication identifier (``run_key.replication_id``).
- ``Step``: Simulation step from the DataCollector index.
- Model metric columns reported by ``BankReservesModel.datacollector``.
- Sweep parameter columns (``init_people``, ``rich_threshold``,
  ``reserve_percent``).
"""

import itertools
from typing import Any

import pandas as pd
from bank_reserves.model import BankReservesModel
from mesa.experimental.scenarios import RunConfiguration, run_scenarios
from mesa.scenarios import Scenario

DEFAULT_PARAMS: dict[str, list[Any]] = {
    "init_people": [25, 100],
    "rich_threshold": [5, 10],
    "reserve_percent": [5],
}


class BankReservesRunConfig(RunConfiguration):
    """Run configuration for BankReservesModel batch sweeps."""

    def __init__(self, max_steps: int = 100):
        super().__init__(
            model_class=BankReservesModel,
            until=max_steps,
            data_recorder_attr_name="datacollector",
        )

    def instantiate_model(self, scenario: Scenario) -> BankReservesModel:
        return BankReservesModel(rng=scenario.rng, **dict(scenario))

    def extract_output(self, model: BankReservesModel) -> dict[str, pd.DataFrame]:
        return {"model_vars": model.datacollector.get_model_vars_dataframe()}


def run_batch(
    br_params: dict[str, list[Any]] | None = None,
    iterations: int = 1,
    max_steps: int = 100,
) -> pd.DataFrame:
    """Run a parameter sweep and return combined step-level model metrics.

    Raises:
        ValueError: If the parameter sweep produces no scenarios.
        RuntimeError: If any scenario run fails or is aborted.
    """
    params = DEFAULT_PARAMS if br_params is None else br_params
    keys = list(params.keys())
    rows = (
        [
            dict(zip(keys, values))
            for values in itertools.product(*(params[k] for k in keys))
        ]
        if keys
        else []
    )
    if not rows:
        raise ValueError("Parameter sweep must contain at least one scenario.")
    param_df = pd.DataFrame(rows)

    scenarios = Scenario.from_dataframe(param_df, replications=iterations)
    if not scenarios:
        raise ValueError("Parameter sweep must contain at least one scenario.")
    config = BankReservesRunConfig(max_steps=max_steps)
    store = run_scenarios(scenarios, config=config)

    failed = store.failed()
    aborted = store.aborted()
    if failed or aborted:
        details = []
        for run_key, record in (*failed.items(), *aborted.items()):
            if record.failure is not None:
                details.append(
                    f"{run_key}: {record.failure.exception_type}: "
                    f"{record.failure.message}"
                )
            else:
                details.append(f"{run_key}: {record.status.value}")
        raise RuntimeError(
            f"Batch run incomplete ({len(failed)} failed, "
            f"{len(aborted)} aborted): " + "; ".join(details)
        )

    frames: list[pd.DataFrame] = []
    for run_id, (run_key, record) in enumerate(store.succeeded().items()):
        frame = store.retrieve_output(run_key)["model_vars"]
        if frame.empty:
            continue

        df = frame.reset_index(names="Step")
        df.insert(0, "RunId", run_id)
        df.insert(1, "iteration", run_key.replication_id)
        for k in keys:
            df[k] = getattr(record.scenario, k)
        frames.append(df)

    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def main() -> None:
    br_df = run_batch()
    br_df.to_csv("BankReservesModel_Data.csv", index=False)


if __name__ == "__main__":
    main()
