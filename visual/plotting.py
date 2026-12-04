"""Rota ve ACO yakınsaması için görselleştirmeler."""

from html import escape

import altair as alt
import folium
import pandas as pd


GREEN = "#087F6E"
DARK = "#12352F"


def maps_marker(step):
    return "D" if step == 0 else "123456789ABCDEFGHIJK"[step - 1]


def route_map(stops, order, geometry):
    trip = folium.Map(
        tiles=None, control_scale=True, prefer_canvas=True, zoom_snap=0.25, zoom_delta=0.5,
    )
    folium.TileLayer(
        tiles="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        attr='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap katkıcıları</a>',
        max_zoom=19,
    ).add_to(trip)
    folium.GeoJson(
        geometry,
        style_function=lambda _: {"color": GREEN, "weight": 4.5, "opacity": 0.9},
    ).add_to(trip)
    bounds = []
    for step, stop_index in enumerate(order[:-1]):
        stop = stops[stop_index]
        coord = (stop.latitude, stop.longitude)
        label = str(step) if step else "D"
        color = GREEN if step else DARK
        icon = folium.DivIcon(
            html=f'<div style="display:grid;place-items:center;width:27px;height:27px;border-radius:50%;'
                 f'background:{color};border:2px solid white;color:white;font:700 12px system-ui;'
                 f'box-shadow:0 1px 4px #0005">{label}</div>',
            icon_size=(27, 27), icon_anchor=(13, 13),
            class_name="stop-marker",
        )
        title = f"{step}. {stop.name}" if step else f"Depo · {stop.name}"
        folium.Marker(
            coord, icon=icon,
            tooltip=escape(title),
            popup=folium.Popup(f"<strong>{escape(stop.name)}</strong><br>{escape(stop.address)}", max_width=240),
            z_index_offset=1000 if step == 0 else 0,
        ).add_to(trip)
        bounds.append(coord)
    trip.fit_bounds(bounds, padding=(28, 28))
    return trip


def route_chart(stops, order, geometry):
    """Yol geometrisini harita karoları veya harici JavaScript olmadan çiz."""
    road = pd.DataFrame([
        (segment, vertex, longitude, latitude)
        for segment, coordinates in enumerate(geometry["coordinates"])
        for vertex, (longitude, latitude) in enumerate(coordinates)
    ], columns=["Etap", "Nokta", "Boylam", "Enlem"])
    visits = pd.DataFrame([
        (str(step) if step else "D", stop.name, stop.address, stop.longitude, stop.latitude)
        for step, index in enumerate(order[:-1])
        for stop in [stops[index]]
    ], columns=["Sıra", "Durak", "Adres", "Boylam", "Enlem"])

    position = {
        "x": alt.X("Boylam:Q", scale=alt.Scale(zero=False, padding=24), axis=alt.Axis(format=".3f")),
        "y": alt.Y("Enlem:Q", scale=alt.Scale(zero=False, padding=24), axis=alt.Axis(format=".3f")),
    }
    line = alt.Chart(road).mark_line(color=GREEN, strokeWidth=3).encode(
        **position, detail="Etap:N", order="Nokta:Q",
    )
    markers = alt.Chart(visits).encode(
        **position,
        tooltip=["Sıra:N", "Durak:N", "Adres:N"],
    )
    dots = markers.mark_circle(size=292, opacity=1, stroke="white", strokeWidth=1.5).encode(
        color=alt.condition(alt.datum["Sıra"] == "D", alt.value(DARK), alt.value(GREEN)),
    )
    labels = markers.mark_text(color="white", fontSize=9, fontWeight="bold").encode(text="Sıra:N")
    return (line + dots + labels).properties(height=403).interactive().configure_view(strokeWidth=0)


def convergence_chart(history):
    progress = pd.DataFrame({
        "İterasyon": list(range(1, len(history) + 1)),
        "Mesafe (km)": [meters / 1000 for meters in history],
    })
    chart = alt.Chart(progress).encode(
        x=alt.X("İterasyon:Q", axis=alt.Axis(tickMinStep=1, grid=False)),
        y=alt.Y("Mesafe (km):Q", scale=alt.Scale(zero=False)),
        tooltip=[
            alt.Tooltip("İterasyon:Q", format="d"),
            alt.Tooltip("Mesafe (km):Q", format=".3f"),
        ],
    )
    line = chart.mark_line(color=GREEN, strokeWidth=2.8, interpolate="step-after")
    # Tek iterasyonda da gözlemlenebilir bir nokta göster.
    endpoints = chart.transform_filter(
        (alt.datum["İterasyon"] == 1) | (alt.datum["İterasyon"] == len(history))
    ).mark_point(color=GREEN, size=45, filled=True)
    return (line + endpoints).properties(height=218).configure_view(strokeWidth=0)
