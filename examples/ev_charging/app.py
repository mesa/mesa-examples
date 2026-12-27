"""Interactive SolaraViz dashboard for the event-driven EV Charging model."""

import altair as alt
import pandas as pd
import solara
from mesa.visualization import SolaraViz, make_plot_component
from mesa.visualization.utils import update_counter

try:
    from .agents import ChargingStation, EVDriver
    from .model import EVChargingModel, EVChargingScenario
except ImportError:
    from agents import ChargingStation, EVDriver
    from model import EVChargingModel, EVChargingScenario

alt.data_transformers.disable_max_rows()

MODE_COLORS = {
    "driving": "#2ca02c",
    "seeking": "#e6b800",
    "queued": "#ff7f0e",
    "charging": "#1f77b4",
    "stranded": "#d62728",
}


@solara.component
def plot_city(model: EVChargingModel):
    """Render stations, live interpolated EV positions, and seeking routes."""
    update_counter.get()

    station_rows = [
        {
            "id": station.unique_id,
            "x": station.pos[0],
            "y": station.pos[1],
            "ports": f"{station.available_ports}/{station.capacity}",
            "queue": len(station.queue),
            "price": round(station.current_price, 2),
            "status": (
                "Full"
                if station.available_ports == 0
                else ("Busy" if station.available_ports < station.capacity else "Free")
            ),
        }
        for station in model.agents_by_type.get(ChargingStation, ())
    ]

    ev_rows = []
    route_rows = []
    for ev in model.agents_by_type.get(EVDriver, ()):
        x, y = ev.position
        ev_rows.append(
            {
                "id": ev.unique_id,
                "x": x,
                "y": y,
                "mode": ev.mode,
                "battery": round(ev.battery.value, 1),
            }
        )
        if ev.mode == "seeking" and ev.target_station is not None:
            route_rows.append(
                {
                    "x": x,
                    "y": y,
                    "x2": ev.target_station.pos[0],
                    "y2": ev.target_station.pos[1],
                }
            )

    x_enc = alt.X("x:Q", scale=alt.Scale(domain=[0, model.scenario.width]), title="x")
    y_enc = alt.Y("y:Q", scale=alt.Scale(domain=[0, model.scenario.height]), title="y")

    routes_df = pd.DataFrame(route_rows, columns=["x", "y", "x2", "y2"])
    routes_layer = (
        alt.Chart(routes_df)
        .mark_rule(color="#e6b800", strokeDash=[4, 4], opacity=0.6)
        .encode(x=x_enc, y=y_enc, x2="x2:Q", y2="y2:Q")
    )

    stations_df = pd.DataFrame(
        station_rows,
        columns=["id", "x", "y", "ports", "queue", "price", "status"],
    )
    stations_layer = (
        alt.Chart(stations_df)
        .mark_square(size=220, stroke="black", strokeWidth=1.2)
        .encode(
            x=x_enc,
            y=y_enc,
            color=alt.Color(
                "status:N",
                scale=alt.Scale(
                    domain=["Free", "Busy", "Full"],
                    range=["#1f77b4", "#ff7f0e", "#d62728"],
                ),
                legend=alt.Legend(title="Station", symbolType="square"),
            ),
            tooltip=["id:N", "status:N", "ports:N", "queue:Q", "price:Q"],
        )
    )

    evs_df = pd.DataFrame(ev_rows, columns=["id", "x", "y", "mode", "battery"])
    evs_layer = (
        alt.Chart(evs_df)
        .mark_point(filled=True, size=85, opacity=0.9)
        .encode(
            x=x_enc,
            y=y_enc,
            color=alt.Color(
                "mode:N",
                scale=alt.Scale(
                    domain=list(MODE_COLORS),
                    range=list(MODE_COLORS.values()),
                ),
                legend=alt.Legend(title="EV Mode"),
            ),
            shape=alt.Shape(
                "mode:N",
                scale=alt.Scale(
                    domain=list(MODE_COLORS),
                    range=["circle", "circle", "circle", "circle", "cross"],
                ),
                legend=None,
            ),
            tooltip=["id:N", "mode:N", "battery:Q"],
        )
    )

    title = f"t={model.time:.1f} | Rush Hour: {'ON (1.5x drain)' if model.rush_hour else 'OFF'}"
    chart = (
        alt.layer(routes_layer, stations_layer, evs_layer)
        .resolve_scale(color="independent")
        .properties(width=340, height=280, title=title)
        .interactive()
    )
    solara.FigureAltair(chart)


def _size_plot(chart):
    return chart.properties(width=340, height=240)


model_params = {
    "rng": {"type": "InputText", "value": 42, "label": "Random Seed"},
    "n_evs": {
        "type": "SliderInt",
        "value": 25,
        "label": "Number of EVs",
        "min": 5,
        "max": 60,
        "step": 1,
    },
    "n_stations": {
        "type": "SliderInt",
        "value": 4,
        "label": "Charging Stations",
        "min": 1,
        "max": 10,
        "step": 1,
    },
    "station_capacity": {
        "type": "SliderInt",
        "value": 2,
        "label": "Ports per Station",
        "min": 1,
        "max": 5,
        "step": 1,
    },
    "drain_rate": {
        "type": "SliderFloat",
        "value": 4.0,
        "label": "Drain Rate (%/time)",
        "min": 1.0,
        "max": 10.0,
        "step": 0.5,
    },
    "charge_rate": {
        "type": "SliderFloat",
        "value": 16.0,
        "label": "Charge Rate (%/time)",
        "min": 5.0,
        "max": 40.0,
        "step": 1.0,
    },
    "rush_hour_interval": {
        "type": "SliderFloat",
        "value": 20.0,
        "label": "Rush Hour Interval",
        "min": 5.0,
        "max": 50.0,
        "step": 5.0,
    },
}

StatePlot = make_plot_component(
    {
        "Driving": MODE_COLORS["driving"],
        "Seeking": MODE_COLORS["seeking"],
        "Queued": MODE_COLORS["queued"],
        "Charging": MODE_COLORS["charging"],
        "Stranded": MODE_COLORS["stranded"],
    },
    backend="altair",
    post_process=_size_plot,
)
PricePlot = make_plot_component("Avg Price", backend="altair", post_process=_size_plot)
WaitPlot = make_plot_component("Avg Wait", backend="altair", post_process=_size_plot)

model = EVChargingModel(scenario=EVChargingScenario(rng=42))

page = SolaraViz(
    model,
    components=[plot_city, StatePlot, PricePlot, WaitPlot],
    model_params=model_params,
    name="Event-Driven EV Charging Network",
)
page  # noqa
