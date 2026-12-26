# Bank Reserves Model

## Summary

This model represents a simplified economy with one bank. People move randomly around a grid. When people share a cell, each person who can pay or borrow has a 50% chance of trading with another person in that cell. A trade transfers either $5 or $2, with equal probability.

People deposit positive balances as savings. To cover a shortfall, they withdraw savings first, then borrow from the bank if it has money to lend.

The **Reserves** slider sets the percentage of deposits the bank must keep in reserve. The amount the bank can lend depends on its deposits, reserves and outstanding loans.

The model demonstrates the following Mesa features:

- `Person` agents that inherit from `CellAgent` and share cells on an `OrthogonalMooreGrid`
- `DataCollector` for tracking savings, loans and population counts
- `Slider` for adjusting initial model parameters
- `SolaraViz` with `SpaceRenderer` and `AgentPortrayalStyle` for drawing people on the grid
- Running parameter sweeps with `batch_run.py`

## Installation

With Python 3.12 or later, install the dependencies from this directory:

```bash
pip install -r requirements.txt
```

## Interactive Model Run

```bash
solara run app.py
```

Open [http://localhost:8765/](http://localhost:8765/) and press **▶** to start with the displayed settings. After changing a model parameter, press **Reset** to apply the new values.

The **People** slider sets the initial population (25 by default). Several people can share a cell, so their circles may overlap. A circle is green when savings exceed the **Rich Threshold**, red when loans exceed $10, and blue otherwise.

## Batch Run

To run the model as a batch run to collect data on multiple combinations of model parameters, run "batch_run.py" in this directory.

```
    $ python batch_run.py
```
A progress status bar will display.

To update the parameters to test other parameter sweeps, edit the list of parameters in the dictionary named "br_params" in "batch_run.py".

## Files

* ``app.py``: Launches visualization on Solara. Customize the visualization here.
* ``bank_reserves/agents.py``: Defines the `Person` and `Bank` classes.
* ``bank_reserves/model.py``: Defines the Bank Reserves model and the DataCollector functions.
* ``batch_run.py``: Runs a parameter sweep and writes the results to `BankReservesModel_Data.csv`.

## Further Reading

This model is a Mesa implementation of the Bank Reserves model from NetLogo:

Wilensky, U. (1998). NetLogo Bank Reserves model. http://ccl.northwestern.edu/netlogo/models/BankReserves. Center for Connected Learning and Computer-Based Modeling, Northwestern University, Evanston, IL.

