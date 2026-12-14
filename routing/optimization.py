from math import radians, sin, cos, sqrt, atan2


EARTH_RADIUS_MILES = 3958.8


def haversine(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(
        radians, [lat1, lon1, lat2, lon2]
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    )

    return 2 * EARTH_RADIUS_MILES * atan2(
        sqrt(a), sqrt(1 - a)
    )


def get_route_segments(geometry):
    geometry_type = geometry["type"]
    coordinates = geometry["coordinates"]

    if geometry_type == "LineString":
        lines = [coordinates]
    elif geometry_type == "MultiLineString":
        lines = coordinates
    else:
        raise ValueError("Unsupported route geometry.")

    segments = []
    cumulative_distance = 0

    for line in lines:
        for i in range(len(line) - 1):
            lon1, lat1 = line[i]
            lon2, lat2 = line[i + 1]

            length = haversine(lat1, lon1, lat2, lon2)

            segments.append({
                "start": (lat1, lon1),
                "end": (lat2, lon2),
                "start_distance": cumulative_distance,
                "length": length,
            })

            cumulative_distance += length

    return segments


def get_station_route_position(latitude, longitude, segments):
    best_distance = float("inf")
    best_position = None

    for segment in segments:
        lat1, lon1 = segment["start"]
        lat2, lon2 = segment["end"]

        reference_lat = radians((lat1 + lat2) / 2)

        x1 = radians(lon1) * cos(reference_lat)
        y1 = radians(lat1)

        x2 = radians(lon2) * cos(reference_lat)
        y2 = radians(lat2)

        px = radians(longitude) * cos(reference_lat)
        py = radians(latitude)

        dx = x2 - x1
        dy = y2 - y1

        denominator = dx * dx + dy * dy

        if denominator == 0:
            ratio = 0
        else:
            ratio = (
                (px - x1) * dx + (py - y1) * dy
            ) / denominator

        ratio = max(0, min(1, ratio))

        nearest_lat = lat1 + ratio * (lat2 - lat1)
        nearest_lon = lon1 + ratio * (lon2 - lon1)

        distance = haversine(
            latitude,
            longitude,
            nearest_lat,
            nearest_lon,
        )

        if distance < best_distance:
            best_distance = distance
            best_position = (
                segment["start_distance"]
                + ratio * segment["length"]
            )

    return {
        "distance_from_route": best_distance,
        "distance_along_route": best_position,
    }

  

MAX_RANGE_MILES = 500
FUEL_ECONOMY_MPG = 10
TANK_CAPACITY_GALLONS = MAX_RANGE_MILES / FUEL_ECONOMY_MPG



def optimize_fuel_stops(
    route_distance,
    stations,
    initial_fuel_gallons=TANK_CAPACITY_GALLONS,
):
    if route_distance < 0:
        raise ValueError("Route distance cannot be negative.")

    if not 0 <= initial_fuel_gallons <= TANK_CAPACITY_GALLONS:
        raise ValueError("Invalid initial fuel level.")

    stations = sorted(
        [
            s for s in stations
            if 0 < s["distance_along_route"] < route_distance
            and 0 <= s["distance_from_route"] <= 1
            and s["price"] > 0
        ],
        key=lambda s: s["distance_along_route"],
    )

    position = 0.0
    fuel = float(initial_fuel_gallons)
    total_cost = 0.0
    stops = []
    current_station = None

    def purchase_fuel(station, gallons):
        nonlocal fuel, total_cost

        if gallons <= 0:
            return

        price = float(station["price"])
        cost = gallons * price

        fuel += gallons
        total_cost += cost

        stops.append({
            "station": station["name"],
            "distance_along_route": round(position, 2),
            "price_per_gallon": price,
            "gallons_purchased": round(gallons, 2),
            "cost": round(cost, 2),
        })

    while position < route_distance:

        remaining = route_distance - position

        # Finish if current fuel is sufficient.
        if fuel * FUEL_ECONOMY_MPG >= remaining:
            fuel -= remaining / FUEL_ECONOMY_MPG
            position = route_distance
            break

        # Choose the cheapest station reachable
        # using the fuel available at departure.
        if current_station is None:

            reachable = [
                s for s in stations
                if position < s["distance_along_route"]
                <= position + fuel * FUEL_ECONOMY_MPG
            ]

            if not reachable:
                raise ValueError(
                    "No matched fuel station is reachable."
                )

            target = min(
                reachable,
                key=lambda s: (
                    float(s["price"]),
                    s["distance_along_route"],
                ),
            )

        else:

            # Find the first cheaper station within
            # the vehicle's maximum range.
            cheaper = next(
                (
                    s for s in stations
                    if position < s["distance_along_route"]
                    <= position + MAX_RANGE_MILES
                    and float(s["price"])
                    < float(current_station["price"])
                ),
                None,
            )

            if cheaper is not None:

                target = cheaper

                distance = (
                    target["distance_along_route"] - position
                )

                required_fuel = distance / FUEL_ECONOMY_MPG

                purchase = max(0, required_fuel - fuel)

                purchase_fuel(current_station, purchase)

            else:

                # If the destination is reachable with
                # a full tank, purchase only what is needed.
                if remaining <= MAX_RANGE_MILES:

                    required_fuel = (
                        remaining / FUEL_ECONOMY_MPG
                    )

                    purchase = max(0, required_fuel - fuel)

                    purchase_fuel(current_station, purchase)

                    fuel -= required_fuel
                    position = route_distance
                    break

                # Otherwise fill the tank.
                purchase = TANK_CAPACITY_GALLONS - fuel

                purchase_fuel(current_station, purchase)

                reachable = [
                    s for s in stations
                    if position < s["distance_along_route"]
                    <= position + MAX_RANGE_MILES
                ]

                if not reachable:
                    raise ValueError(
                        "No matched fuel station is reachable."
                    )

                target = reachable[-1]

        distance = target["distance_along_route"] - position

        fuel -= distance / FUEL_ECONOMY_MPG
        position = target["distance_along_route"]
        current_station = target

    return {
        "stops": stops,
        "additional_fuel_cost": round(total_cost, 2),
        "fuel_remaining_gallons": round(max(0, fuel), 2),
    }

