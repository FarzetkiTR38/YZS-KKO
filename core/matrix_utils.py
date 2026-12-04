"""Yerel ve canlı kaynakların ortak durak ve mesafe modeli."""

import json
from dataclasses import dataclass
from pathlib import Path


DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "muratpasa.json"


@dataclass(frozen=True)
class Stop:
    code: str
    name: str
    address: str
    query: str
    latitude: float
    longitude: float
    osm: str
    place_id: str = ""


def load_sample():
    with DATA_PATH.open(encoding="utf-8") as file:
        sample = json.load(file)
    stops = [Stop(**stop) for stop in sample["stops"]]
    return stops, sample["distances_m"], sample["map_tour"]


def route_rows(stops, distances, tour):
    previous = None
    total_m = 0
    rows = []
    for step, index in enumerate(tour.order):
        stop = stops[index]
        leg_m = distances[previous][index] if previous is not None else 0
        total_m += leg_m
        rows.append({
            "Sıra": step,
            "Kod": stop.code,
            "Durak": stop.name,
            "Adres": stop.address,
            "Etap (km)": leg_m / 1000,
            "Toplam (km)": total_m / 1000,
        })
        previous = index
    return rows
