"""Interactive view of the campus service desk."""

import solara
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from mesa.visualization import Slider, SolaraViz
from mesa.visualization.utils import update_counter

if __package__:
    from .model import CampusServiceQueue
else:
    from model import CampusServiceQueue


def queue_figure(model):
    """Show the event history, without collecting data at regular ticks."""
    fig = Figure(figsize=(7, 4), layout="constrained")
    ax = fig.subplots()
    times, waiting, served, abandoned = zip(*model.history)
    times = (*times, model.time)
    for values, label, color in (
        (waiting, "Waiting", "#2563eb"),
        (served, "Served", "#15803d"),
        (abandoned, "Left", "#b45309"),
    ):
        ax.step(times, (*values, values[-1]), where="post", label=label, color=color)
    ax.set(
        title="Queue and outcomes",
        xlabel="Time (minutes)",
        ylabel="Students",
        xlim=(0, max(1, model.time)),
    )
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.legend()
    return fig


def patience_figure(model):
    """Display the patience of students currently waiting."""
    fig = Figure(figsize=(7, 3), layout="constrained")
    ax = fig.subplots()
    remaining = [max(0, student.patience.value) for student in model.waiting]
    positions = list(range(1, len(remaining) + 1))
    ax.barh(positions, remaining, color="#2563eb")
    ax.set(
        title="Remaining patience in queue",
        xlabel="Patience units",
        ylabel="Queue position (front = 1)",
        xlim=(0, model.initial_patience),
    )
    ax.set_ylim(max(1, len(positions)) + 0.5, 0.5)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    if not positions:
        ax.text(0.5, 0.5, "No students waiting", transform=ax.transAxes, ha="center")
    return fig


@solara.component
def QueuePlot(model):
    update_counter.get()
    solara.FigureMatplotlib(queue_figure(model))


@solara.component
def PatiencePlot(model):
    update_counter.get()
    solara.FigureMatplotlib(patience_figure(model))


page = SolaraViz(
    CampusServiceQueue(),
    components=[QueuePlot, PatiencePlot],
    model_params={
        "n_students": Slider("Number of students", 40, 10, 100, 5),
        "arrival_interval": Slider("Arrival interval (min)", 1.5, 0.5, 5.0, 0.5),
        "service_time": Slider("Service time (min)", 3.0, 0.5, 6.0, 0.5),
        "initial_patience": Slider("Initial patience", 8.0, 1.0, 20.0, 1.0),
        "impatience": Slider("Extra loss per student ahead", 0.5, 0.0, 2.0, 0.25),
    },
    name="Campus Service Queue",
)
page  # noqa: B018
