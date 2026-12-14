import re

from stations.models import FuelStation


def normalize_name(value):
    if value is None:
        return ""
    value = str(value)
    return "".join(
        char for char in value.casefold()
        if char.isalnum()
    )


def normalize_city(value):
    if value is None:
        return ""
    value = str(value).casefold().strip()
    value = re.sub(r"\s+township$", "", value)
    return normalize_name(value)


def extract_roads(value):
    value = value.upper()
    value = value.replace("NEW JERSEY TURNPIKE", "NJTP")

    patterns = [
        r"\bI\s*[- ]?\s*\d+[A-Z]?\b",
        r"\bUS\s*[- ]?\s*\d+\b",
        r"\bSR\s*[- ]?\s*\d+\b",
        r"\bNJTP\b",
    ]

    roads = set()

    for pattern in patterns:
        for match in re.findall(pattern, value):
            roads.add(re.sub(r"[\s-]", "", match))

    return roads


def match_fuel_station(place, candidates=None):
    name = place.get("name") or ""
    city = place.get("city") or ""
    state = place.get("state_code") or ""
    street = place.get("street") or ""

    if not name or not city or not state:
        return None

    place_name = normalize_name(name)
    place_city = normalize_city(city)
    place_roads = extract_roads(street)

    if candidates is None:
        candidates = FuelStation.objects.filter(
            state__iexact=state
        )

    matches = []

    for station in candidates:
        if str(station.state).casefold() != str(state).casefold():
            continue

        if normalize_city(station.city) != place_city:
            continue

        station_name = normalize_name(station.name)

        if not station_name:
            continue

        exact_name = place_name == station_name

        related_name = (
            len(place_name) >= 2
            and station_name.startswith(place_name)
        )

        if not exact_name and not related_name:
            continue

        station_roads = extract_roads(station.address)

        if place_roads and station_roads:
            if not place_roads.intersection(station_roads):
                continue

        score = 100 if exact_name else 80

        if place_roads and station_roads:
            score += 20

        matches.append((score, station))

    if not matches:
        return None

    highest_score = max(
        score for score, station in matches
    )

    best_matches = [
        station
        for score, station in matches
        if score == highest_score
    ]

    if len(best_matches) != 1:
        return None

    return best_matches[0]
