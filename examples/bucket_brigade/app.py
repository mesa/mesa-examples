"""Solara app for the bucket brigade."""

from bisect import bisect_left

import solara
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator, PercentFormatter
from mesa.visualization import Slider, SolaraViz
from mesa.visualization.utils import update_counter

try:
    from .model import BucketBrigade, BucketBrigadeScenario
except ImportError:
    from model import BucketBrigade, BucketBrigadeScenario

WORKER_COLORS = ("#257de0", "#eb6834", "#1baf7a")
MAXIMUM_COLOR = "#666666"
TIME_SHOWN = 60  # units of time; the plot of the finished items can show more

model_params = {
    "speeds": {
        "type": "Select",
        "label": "Speeds, from the start to the end of the line",
        "value": (1, 2, 3),
        "values": [
            (1, 2, 3),
            (1, 3, 2),
            (2, 1, 3),
            (2, 3, 1),
            (3, 1, 2),
            (3, 2, 1),
            (2, 2, 2),
            (1, 1.1, 1.2),
        ],
    },
    "n_stations": Slider("Number of stations", 40, 3, 100, 1),
}


def make_axes(title, xlabel):
    """Return a figure and its axes, styled the same for every plot."""
    fig = Figure(figsize=(7, 4), layout="constrained")
    ax = fig.subplots()
    ax.set_title(title, loc="left")
    ax.set_xlabel(xlabel)
    ax.grid(color="#e7e7e7")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)
    return fig, ax


def set_position_axis(ax):
    """Use the y-axis for the position on the line."""
    ax.set_ylabel("Work done on the item")
    ax.set_ylim(0, 1)
    ax.yaxis.set_major_formatter(PercentFormatter(1))


@solara.component
def PositionPlot(model):
    """Plot the recent path of every worker along the line."""
    update_counter.get()
    fig, ax = make_axes("Where the workers are", "Time")
    start = max(0, model.time - TIME_SHOWN)
    for i, (worker, color) in enumerate(zip(model.workers, WORKER_COLORS), start=1):
        # From the last point before the start, so the line reaches the axis
        first = max(0, bisect_left(worker.path, (start,)) - 1)
        times, positions = zip(*worker.path[first:], (model.time, worker.position))
        label = f"Worker {i} (speed {worker.speed})"
        ax.plot(times, positions, color=color, linewidth=2, label=label)
    ax.set_xlim(start, start + TIME_SHOWN)
    set_position_axis(ax)
    fig.legend(loc="outside lower center", ncols=3, frameon=False)
    solara.FigureMatplotlib(fig)


@solara.component
def TakeoverPlot(model):
    """Plot where every item changed hands, next to the balance points."""
    update_counter.get()
    fig, ax = make_axes("Where items change hands", "Item")
    takers = zip(model.workers[1:], model.balance_points, WORKER_COLORS[1:])
    for i, (worker, balance_point, color) in enumerate(takers, start=2):
        items = range(1, len(worker.takeovers) + 1)
        label = f"Taken over by worker {i}"
        ax.plot(items, worker.takeovers, ".-", color=color, linewidth=1, label=label)
        ax.axhline(balance_point, color=color, linestyle="--", linewidth=1)
    ax.plot([], [], "--", color=MAXIMUM_COLOR, linewidth=1, label="Balance point")
    ax.set_xlim(0, max(10, len(model.finish_times)) + 1)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    set_position_axis(ax)
    fig.legend(loc="outside lower center", ncols=3, frameon=False)
    solara.FigureMatplotlib(fig)


@solara.component
def OutputPlot(model):
    """Plot the number of finished items, next to the maximum."""
    update_counter.get()
    fig, ax = make_axes("Items finished", "Time")
    n_finished = len(model.finish_times)
    time_shown = max(TIME_SHOWN, model.time)
    ax.plot(
        [0, time_shown],
        [0, time_shown * model.max_rate],
        "--",
        color=MAXIMUM_COLOR,
        linewidth=1,
        label="Maximum, if nobody has to wait",
    )
    ax.step(
        [0, *model.finish_times, model.time],
        [*range(n_finished + 1), n_finished],
        where="post",
        color=WORKER_COLORS[0],
        linewidth=2,
        label="This line",
    )
    ax.set_xlim(0, time_shown)
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    fig.legend(loc="outside lower center", ncols=2, frameon=False)
    solara.FigureMatplotlib(fig)


page = SolaraViz(
    BucketBrigade(BucketBrigadeScenario()),
    components=[PositionPlot, TakeoverPlot, OutputPlot],
    model_params=model_params,
    name="Bucket Brigade",
    render_interval=5,
)
page  # noqa: B018
