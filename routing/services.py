import os
import json
from functools import lru_cache
from concurrent.futures import ThreadPoolExecutor

import requests
from django.core.exceptions import ImproperlyConfigured


GEOAPIFY_BASE_URL = "https://api.geoapify.com/v1"
TIMEOUT = 45
PLACES_GEOMETRY_LIMIT = 90000


def get_api_key():
    api_key = os.getenv("GEOAPIFY_API_KEY")

    if not api_key:
        raise ImproperlyConfigured(
            "GEOAPIFY_API_KEY is missing from environment."
        )

    return api_key


@lru_cache(maxsize=256)
def geocode_address(address):
    response = requests.get(
        f"{GEOAPIFY_BASE_URL}/geocode/search",
        params={
            "text": address,
            "filter": "countrycode:us",
            "format": "json",
            "apiKey": get_api_key(),
        },
        timeout=TIMEOUT,
    )

    response.raise_for_status()
    data = response.json()

    results = data.get("results", [])

    if not results:
        raise ValueError(f"Could not locate address: {address}")

    result = results[0]

    if result.get("country_code") != "us":
        raise ValueError("Only USA locations are supported.")

    return {
        "latitude": result["lat"],
        "longitude": result["lon"],
        "formatted": result.get("formatted", address),
    }


def point_segment_distance_squared(point, start, end):
    x, y = point[:2]
    x1, y1 = start[:2]
    x2, y2 = end[:2]

    dx = x2 - x1
    dy = y2 - y1

    if dx == 0 and dy == 0:
        return (x - x1) ** 2 + (y - y1) ** 2

    t = ((x - x1) * dx + (y - y1) * dy) / (
        dx * dx + dy * dy
    )

    t = max(0, min(1, t))

    nearest_x = x1 + t * dx
    nearest_y = y1 + t * dy

    return (
        (x - nearest_x) ** 2
        + (y - nearest_y) ** 2
    )


def simplify_line(coordinates, tolerance):
    if len(coordinates) <= 2:
        return coordinates

    tolerance_squared = tolerance * tolerance

    keep = {0, len(coordinates) - 1}
    stack = [(0, len(coordinates) - 1)]

    while stack:
        start_index, end_index = stack.pop()

        maximum_distance = tolerance_squared
        maximum_index = None

        for index in range(start_index + 1, end_index):
            distance = point_segment_distance_squared(
                coordinates[index],
                coordinates[start_index],
                coordinates[end_index],
            )

            if distance > maximum_distance:
                maximum_distance = distance
                maximum_index = index

        if maximum_index is not None:
            keep.add(maximum_index)

            stack.append((start_index, maximum_index))
            stack.append((maximum_index, end_index))

    return [
        coordinates[index]
        for index in sorted(keep)
    ]


def simplify_route_geometry(geometry):
    geometry_type = geometry.get("type")

    if geometry_type not in ("LineString", "MultiLineString"):
        raise ValueError("Unsupported route geometry.")

    original_size = len(
        json.dumps(geometry, separators=(",", ":")).encode("utf-8")
    )

    if original_size <= PLACES_GEOMETRY_LIMIT:
        return geometry

    tolerance = 0.00005

    while tolerance <= 1:
        if geometry_type == "LineString":
            simplified = {
                "type": "LineString",
                "coordinates": simplify_line(
                    geometry["coordinates"],
                    tolerance,
                ),
            }
        else:
            simplified = {
                "type": "MultiLineString",
                "coordinates": [
                    simplify_line(line, tolerance)
                    for line in geometry["coordinates"]
                ],
            }

        simplified_size = len(
            json.dumps(
                simplified,
                separators=(",", ":"),
            ).encode("utf-8")
        )

        if simplified_size <= PLACES_GEOMETRY_LIMIT:
            return simplified

        tolerance *= 2

    raise ValueError(
        "Route geometry is too large for the Geoapify Places API."
    )


@lru_cache(maxsize=256)
def calculate_route(start, destination):
    # Geocode both locations simultaneously.
    with ThreadPoolExecutor(max_workers=2) as executor:
        start_future = executor.submit(geocode_address, start)
        destination_future = executor.submit(
            geocode_address,
            destination,
        )

        start_location = start_future.result()
        end_location = destination_future.result()

    waypoints = (
        f"{start_location['latitude']},{start_location['longitude']}"
        f"|{end_location['latitude']},{end_location['longitude']}"
    )

    response = requests.get(
        f"{GEOAPIFY_BASE_URL}/routing",
        params={
            "waypoints": waypoints,
            "mode": "drive",
            "units": "imperial",
            "format": "geojson",
            "apiKey": get_api_key(),
        },
        timeout=TIMEOUT,
    )

    response.raise_for_status()
    data = response.json()

    features = data.get("features", [])

    if not features:
        raise ValueError("No driving route found.")

    route = features[0]
    properties = route.get("properties", {})

    return {
        "start": start_location,
        "destination": end_location,
        "distance_miles": properties.get("distance"),
        "travel_time_seconds": properties.get("time"),
        "geometry": route.get("geometry"),
    }


def find_fuel_places(route):
    geometry = route.get("geometry")

    if not geometry:
        raise ValueError("Route geometry is missing.")

    if geometry.get("type") not in ("LineString", "MultiLineString"):
        raise ValueError("Unsupported route geometry.")

    places_geometry = simplify_route_geometry(geometry)

    response = requests.post(
        "https://api.geoapify.com/v2/places",
        params={"apiKey": get_api_key()},
        json={
            "categories": ["service.vehicle.fuel"],
            "filter": {
                "type": "polyline",
                "geometry": places_geometry,
                "buffer": 2000,
            },
            "limit": 500,
        },
        timeout=TIMEOUT,
    )

    if not response.ok:
        raise ValueError(
            f"Geoapify Places API returned {response.status_code}: "
            f"{response.text[:500]}"
        )

    data = response.json()

    return data.get("features", [])
