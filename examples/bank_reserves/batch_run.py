"""Bank Reserves batch runner using Mesa's experimental scenarios API.

Each row in BankReservesModel_Data.csv represents step-level model metrics
rather than individual agent wealth records.
"""

import itertools

import pandas as pd
from bank_reserves.model import BankReservesModel
from mesa.experimental.scenarios import RunConfiguration, Scenario, run_scenarios


class BankReservesRunConfig(RunConfiguration):
    """Run configuration for BankReservesModel batch sweeps."""

    def __init__(self, max_steps: int = 100):
        super().__init__(
            model_class=BankReservesModel,
            until=max_steps,
            data_recorder_attr_name="datacollector",
        )

    def instantiate_model(self, scenario: Scenario) -> BankReservesModel:
        return BankReservesModel(
            init_people=scenario.init_people,
            rich_threshold=scenario.rich_threshold,
            reserve_percent=scenario.reserve_percent,
            rng=scenario.rng,
        )

    def extract_output(self, model: BankReservesModel) -> dict[str, pd.DataFrame]:
        return {"model_vars": model.datacollector.get_model_vars_dataframe()}


def main() -> None:
    br_params = {
        "init_people": [25, 100],
        "rich_threshold": [5, 10],
        "reserve_percent": [5],
    }
    iterations = 1
    max_steps = 100

    keys = list(br_params.keys())
    rows = [
        dict(zip(keys, values))
        for values in itertools.product(*(br_params[k] for k in keys))
    ]
    param_df = pd.DataFrame(rows)

    scenarios = Scenario.from_dataframe(param_df, replications=iterations)
    config = BankReservesRunConfig(max_steps=max_steps)
    store = run_scenarios(scenarios, config=config)

    frames: list[pd.DataFrame] = []
    for run_id, (run_key, record) in enumerate(store.succeeded().items()):
        outputs = store.retrieve_output(run_key)
        if isinstance(outputs, dict):
            frame = next(
                (v for v in outputs.values() if isinstance(v, pd.DataFrame)),
                pd.DataFrame(),
            )
        else:
            frame = pd.DataFrame(outputs)

        if frame.empty:
            continue

        df = (
            frame.reset_index(names="Step")
            if "Step" not in frame.columns
            else frame.copy()
        )
        df.insert(0, "RunId", run_id)
        df.insert(1, "iteration", getattr(record, "replication_id", 0))
        for k in keys:
            df[k] = getattr(record, k, None)
        frames.append(df)

    br_df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    br_df.to_csv("BankReservesModel_Data.csv", index=False)


if __name__ == "__main__":
    main()
