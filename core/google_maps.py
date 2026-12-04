"""Google Places, Routes ve Maps Static servislerine sunucu taraflı erişim."""

from dataclasses import replace
from math import asin, cos, radians, sin, sqrt
import re
import unicodedata

import requests


class MapsError(RuntimeError):
    """API anahtarı veya ham istek metni içermeyen kullanıcı hatası."""


def _post(client, url, key, fields, body, service):
    try:
        response = client.post(
            url,
            headers={"X-Goog-Api-Key": key, "X-Goog-FieldMask": fields},
            json=body,
            timeout=(8, 40),
        )
        response.raise_for_status()
        return response.json()
    except requests.HTTPError:
        raise MapsError(
            f"{service} HTTP {response.status_code} hatası verdi. "
            "Google Cloud'da servis erişimini, anahtar kısıtlarını ve kotayı kontrol edin."
        ) from None
    except (requests.RequestException, ValueError):
        raise MapsError(f"{service} çağrısı tamamlanamadı. Bağlantıyı kontrol edin.") from None


def _normalized(text):
    text = unicodedata.normalize("NFKD", text.casefold().replace("ı", "i"))
    return re.sub(r"[^a-z0-9]+", "", text.encode("ascii", "ignore").decode())


def _straight_line_m(stop, location):
    lat_a, lat_b = radians(stop.latitude), radians(location["latitude"])
    delta_lat = lat_b - lat_a
    delta_lon = radians(location["longitude"] - stop.longitude)
    a = sin(delta_lat / 2) ** 2 + cos(lat_a) * cos(lat_b) * sin(delta_lon / 2) ** 2
    return 12_742_000 * asin(sqrt(min(a, 1)))


def resolve_stops(client, key, stops):
    """Adı ve yakınlığı eşleşen, birbirinden farklı Google Place ID'leri bul."""
    locations = []
    seen = set()
    for stop in stops:
        payload = _post(
            client, "https://places.googleapis.com/v1/places:searchText", key,
            "places.id,places.displayName,places.formattedAddress,places.location",
            {
                "textQuery": stop.query,
                "languageCode": "tr",
                "regionCode": "TR",
                "pageSize": 10,
                "locationBias": {"circle": {
                    "center": {"latitude": stop.latitude, "longitude": stop.longitude},
                    "radius": 1000.0,
                }},
            },
            "Places API",
        )
        matches = []
        for candidate in payload.get("places", []):
            if any(field not in candidate for field in ("id", "location", "formattedAddress")):
                continue
            place_name = candidate.get("displayName", {}).get("text", "")
            address = candidate["formattedAddress"]
            requested = _normalized(stop.name.removesuffix(" Kundu Şube"))
            if requested not in _normalized(place_name) or "muratpasa" not in _normalized(address):
                continue
            distance = _straight_line_m(stop, candidate["location"])
            if candidate["id"] not in seen and distance <= 700:
                matches.append((distance, candidate))
        if not matches:
            raise MapsError(f"{stop.code} ({stop.name}) için yakın ve benzersiz bir Google Places kaydı bulunamadı.")
        _, match = min(matches, key=lambda item: item[0])
        seen.add(match["id"])
        locations.append(replace(
            stop, name=match.get("displayName", {}).get("text") or stop.name,
            address=match["formattedAddress"], latitude=match["location"]["latitude"],
            longitude=match["location"]["longitude"], place_id=match["id"],
        ))
    return locations


def driving_matrix(client, key, stops):
    waypoints = [{"waypoint": {"placeId": stop.place_id}} for stop in stops]
    elements = _post(
        client, "https://routes.googleapis.com/distanceMatrix/v2:computeRouteMatrix", key,
        "originIndex,destinationIndex,status,condition,distanceMeters",
        {
            "origins": waypoints, "destinations": waypoints, "travelMode": "DRIVE",
            "routingPreference": "TRAFFIC_UNAWARE",
        },
        "Routes API mesafe matrisi",
    )
    size = len(stops)
    distances = [[0 if i == j else None for j in range(size)] for i in range(size)]
    for element in elements:
        # Protobuf JSON, varsayılan 0 indekslerini yanıttan çıkarabilir.
        i, j = element.get("originIndex", 0), element.get("destinationIndex", 0)
        if i == j or element.get("status", {}).get("code", 0) != 0:
            continue
        meters = element.get("distanceMeters", 0)
        if element.get("condition") == "ROUTE_EXISTS" and meters > 0:
            distances[i][j] = meters
    missing = [
        f"{stops[i].code} → {stops[j].code}"
        for i, row in enumerate(distances) for j, value in enumerate(row) if value is None
    ]
    if missing:
        raise MapsError(f"{len(missing)} yol mesafesi alınamadı. İlk eksik etap {missing[0]}.")
    return distances


def route_map_url(client, key, browser_key, stops, tour):
    ordered = [stops[index] for index in tour.order]
    waypoints = [{"placeId": stop.place_id} for stop in ordered]
    payload = _post(
        client, "https://routes.googleapis.com/directions/v2:computeRoutes", key,
        "routes.distanceMeters,routes.polyline.encodedPolyline",
        {
            "origin": waypoints[0], "destination": waypoints[-1], "intermediates": waypoints[1:-1],
            "travelMode": "DRIVE", "routingPreference": "TRAFFIC_UNAWARE",
            "polylineQuality": "OVERVIEW", "optimizeWaypointOrder": False,
        },
        "Routes API rota çizimi",
    )
    try:
        route = payload["routes"][0]
        path = route["polyline"]["encodedPolyline"]
        whole_distance = route["distanceMeters"]
    except (KeyError, IndexError):
        raise MapsError("Google Maps tur için bir rota geometrisi döndürmedi.") from None

    params = [
        ("size", "640x390"), ("scale", "2"), ("language", "tr"), ("region", "TR"),
        ("path", f"weight:5|color:0x087F6EFF|enc:{path}"), ("key", browser_key),
    ]
    for i, stop in enumerate(ordered[:-1]):
        label = "D" if i == 0 else "123456789ABCDEFGHIJK"[i - 1]
        color = "0x12352F" if i == 0 else "0x087F6E"
        params.append(("markers", f"color:{color}|label:{label}|{stop.latitude},{stop.longitude}"))
    url = requests.Request("GET", "https://maps.googleapis.com/maps/api/staticmap", params=params).prepare().url
    if len(url) > 16384:
        raise MapsError("Google Maps harita bağlantısı uzunluk sınırını aşıyor.")
    return url, whole_distance
