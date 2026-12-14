import os
import requests

from django.core.exceptions import ImproperlyConfigured


GEOAPIFY_BASE_URL = "https://api.geoapify.com/v1"
TIMEOUT = 45


def get_api_key():
    api_key = os.getenv("GEOAPIFY_API_KEY")

    if not api_key:
        raise ImproperlyConfigured(
            "GEOAPIFY_API_KEY is missing from environment."
        )

    return api_key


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


def calculate_route(start, destination):
    start_location = geocode_address(start)
    end_location = geocode_address(destination)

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

    response = requests.post(
        "https://api.geoapify.com/v2/places",
        params={"apiKey": get_api_key()},
        json={
            "categories": ["service.vehicle.fuel"],
            "filter": {
                "type": "polyline",
                "geometry": geometry,
                "buffer": 2000,
            },
            "limit": 500,
        },
        timeout=TIMEOUT,
    )

    response.raise_for_status()

    data = response.json()

    return data.get("features", [])
