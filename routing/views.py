import traceback
from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .serializers import OptimizeRouteSerializer
from .services import calculate_route, find_fuel_places
from .optimization import (
    get_route_segments,
    get_station_route_position,
    optimize_fuel_stops,
)

from stations.models import FuelStation
from stations.services import match_fuel_station


@api_view(["POST"])
def optimize_route(request):
    serializer = OptimizeRouteSerializer(data=request.data)

    if not serializer.is_valid():
        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST,
        )

    start = serializer.validated_data["start"]
    destination = serializer.validated_data["destination"]

    try:
        route = calculate_route(start, destination)

        segments = get_route_segments(route["geometry"])
        places = find_fuel_places(route)

        # Load fuel stations once instead of querying for every place.
        candidate_stations = list(FuelStation.objects.all())

        matched = {}

        for place in places:
            properties = place["properties"]

            station = match_fuel_station(
                properties,
                candidates=candidate_stations,
            )

            if not station:
                continue

            latitude = properties.get("lat")
            longitude = properties.get("lon")

            if latitude is None or longitude is None:
                continue

            position = get_station_route_position(
                latitude,
                longitude,
                segments,
            )

            candidate = {
                "name": station.name,
                "address": station.address,
                "city": station.city,
                "state": station.state,
                "price": float(station.retail_price),
                "latitude": latitude,
                "longitude": longitude,
                "distance_along_route": position["distance_along_route"],
                "distance_from_route": position["distance_from_route"],
            }

            existing = matched.get(station.id)

            if (
                existing is None
                or candidate["distance_from_route"]
                < existing["distance_from_route"]
            ):
                matched[station.id] = candidate

        stations = list(matched.values())

        optimization = optimize_fuel_stops(
            route_distance=route["distance_miles"],
            stations=[
                {
                    "name": station["name"],
                    "price": station["price"],
                    "distance_along_route": station["distance_along_route"],
                    "distance_from_route": station["distance_from_route"],
                }
                for station in stations
            ],
        )

        distance = route["distance_miles"]
        fuel_used = distance / 10

        # An estimate based on the cheapest matched price.
        cheapest_price = min(
            (station["price"] for station in stations),
            default=None,
        )

        estimated_consumption_cost = (
            round(fuel_used * cheapest_price, 2)
            if cheapest_price is not None
            else None
        )

        return Response({
            "route": {
                "start": route["start"],
                "destination": route["destination"],
                "distance_miles": round(distance, 2),
                "travel_time_seconds": route["travel_time_seconds"],
                "geometry": route["geometry"],
            },
            "fuel": {
                "economy_mpg": 10,
                "maximum_range_miles": 500,
                "estimated_consumption_gallons": round(fuel_used, 2),
                "estimated_consumption_cost": estimated_consumption_cost,
                "cost_estimation_basis": (
                    "Fuel consumed multiplied by the cheapest matched "
                    "station price; this is an estimate, not actual "
                    "purchase expenditure."
                ),
            },
            "stations": stations,
            "optimization": optimization,
        })

    except ValueError as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    except Exception:
        traceback.print_exc()

        return Response(
            {
                "error": (
                    "An external routing or fuel service failed. "
                    "Please try again."
                )
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )

def dashboard(request):
    return render(request, "routing/dashboard.html")