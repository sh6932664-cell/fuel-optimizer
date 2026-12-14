from django.test import TestCase
from django.test import SimpleTestCase
from routing.optimization import optimize_fuel_stops
from unittest.mock import patch
from rest_framework.test import APIClient
from stations.models import FuelStation
from stations.services import match_fuel_station

class FuelOptimizationTests(SimpleTestCase):

    def test_short_trip_requires_no_refueling(self):
        result = optimize_fuel_stops(
        route_distance=100,
        stations=[],
        )
        

        self.assertEqual(result["stops"], [])
        self.assertEqual(result["additional_fuel_cost"], 0)
        self.assertAlmostEqual(
            result["fuel_remaining_gallons"], 40
        )

    def test_long_trip_requires_refueling(self):
        stations = [
            {
                "name": "Station A",
                "price": 3.50,
                "distance_along_route": 300,
                "distance_from_route": 0.1,
            },
            {
                "name": "Station B",
                "price": 3.00,
                "distance_along_route": 450,
                "distance_from_route": 0.1,
            },
            {
                "name": "Station C",
                "price": 3.80,
                "distance_along_route": 700,
                "distance_from_route": 0.1,
            },
        ]

        result = optimize_fuel_stops(
            route_distance=700,
            stations=stations,
        )

        self.assertEqual(len(result["stops"]), 1)
        self.assertEqual(
            result["stops"][0]["station"], "Station B"
        )
        self.assertAlmostEqual(
            result["additional_fuel_cost"], 60
        )

    def test_multiple_refueling_stops(self):
        stations = [
            {
                "name": "Station A",
                "price": 3.50,
                "distance_along_route": 300,
                "distance_from_route": 0.1,
            },
            {
                "name": "Station B",
                "price": 3.00,
                "distance_along_route": 450,
                "distance_from_route": 0.1,
            },
            {
                "name": "Station C",
                "price": 3.80,
                "distance_along_route": 700,
                "distance_from_route": 0.1,
            },
            {
                "name": "Station D",
                "price": 3.20,
                "distance_along_route": 900,
                "distance_from_route": 0.1,
            },
        ]

        result = optimize_fuel_stops(
            route_distance=1400,
            stations=stations,
        )

        self.assertEqual(len(result["stops"]), 2)
        self.assertEqual(
            [stop["station"] for stop in result["stops"]],
            ["Station B", "Station D"],
        )
        self.assertAlmostEqual(
            result["additional_fuel_cost"], 279
        )

    def test_half_tank_starting_fuel(self):
        stations = [
            {
                "name": "Station A",
                "price": 3.00,
                "distance_along_route": 200,
                "distance_from_route": 0.1,
            },
            {
                "name": "Station B",
                "price": 3.50,
                "distance_along_route": 400,
                "distance_from_route": 0.1,
            },
        ]

        result = optimize_fuel_stops(
            route_distance=600,
            stations=stations,
            initial_fuel_gallons=25,
        )

        self.assertEqual(
            result["stops"][0]["station"], "Station A"
        )
        self.assertAlmostEqual(
            result["additional_fuel_cost"], 105
        )
        self.assertAlmostEqual(
            result["fuel_remaining_gallons"], 0
        )

    def test_no_reachable_station_raises_error(self):
        stations = [
            {
                "name": "Station A",
                "price": 3.50,
                "distance_along_route": 600,
                "distance_from_route": 0.1,
            },
        ]

        with self.assertRaisesMessage(
            ValueError,
            "No matched fuel station is reachable.",
        ):
            optimize_fuel_stops(
                route_distance=700,
                stations=stations,
            )

    def test_rejects_station_too_far_from_route(self):
        stations = [
            {
                "name": "Station A",
                "price": 3.00,
                "distance_along_route": 100,
                "distance_from_route": 5,
            },
        ]

        with self.assertRaisesMessage(
            ValueError,
            "No matched fuel station is reachable.",
        ):
            optimize_fuel_stops(
                route_distance=700,
                stations=stations,
            )

class OptimizeRouteAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

    @patch("routing.views.find_fuel_places")
    @patch("routing.views.calculate_route")
    def test_successful_route_request(
        self,
        mock_calculate_route,
        mock_find_fuel_places,
    ):
        mock_calculate_route.return_value = {
            "start": "New York, NY, USA",
            "destination": "Philadelphia, PA, USA",
            "distance_miles": 100,
            "travel_time_seconds": 6000,
            "geometry": {
                "type": "LineString",
                "coordinates": [
                    [-74.0, 40.0],
                    [-75.0, 39.0],
                ],
            },
        }

        mock_find_fuel_places.return_value = []

        response = self.client.post(
            "/api/optimize/",
            {
                "start": "New York, NY, USA",
                "destination": "Philadelphia, PA, USA",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["route"]["distance_miles"],
            100,
        )
        self.assertEqual(response.data["stations"], [])
        self.assertEqual(
            response.data["optimization"]["additional_fuel_cost"],
            0,
        )

        mock_calculate_route.assert_called_once()
        mock_find_fuel_places.assert_called_once()

    def test_invalid_request(self):
        response = self.client.post(
            "/api/optimize/",
            {"start": "New York, NY, USA"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    @patch("routing.views.calculate_route")
    def test_route_service_error(self, mock_calculate_route):
        mock_calculate_route.side_effect = ValueError(
            "Could not find the requested location."
        )

        response = self.client.post(
            "/api/optimize/",
            {
                "start": "Invalid Location",
                "destination": "Philadelphia, PA, USA",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.data)

class FuelStationMatchingTests(TestCase):

    def setUp(self):
        self.station = FuelStation.objects.create(
            opis_id=1001,
            name="SUNOCO",
            address="I-95 Exit 10",
            city="Jersey City",
            state="NJ",
            rack_id=1,
            retail_price=3.500000,
        )

    def test_exact_station_match(self):
        place = {
            "name": "SUNOCO",
            "city": "Jersey City",
            "state_code": "NJ",
            "street": "I-95 Exit 10",
        }

        result = match_fuel_station(place)

        self.assertEqual(result, self.station)

    def test_reject_wrong_city(self):
        place = {
            "name": "SUNOCO",
            "city": "Newark",
            "state_code": "NJ",
            "street": "I-95 Exit 10",
        }

        result = match_fuel_station(place)

        self.assertIsNone(result)

    def test_reject_conflicting_road(self):
        place = {
            "name": "SUNOCO",
            "city": "Jersey City",
            "state_code": "NJ",
            "street": "I-80 Exit 10",
        }

        result = match_fuel_station(place)

        self.assertIsNone(result)

class RouteCachingTests(SimpleTestCase):
    def setUp(self):
        from routing.services import calculate_route
        self.calculate_route = calculate_route
        self.calculate_route.cache_clear()

    def tearDown(self):
        self.calculate_route.cache_clear()

    @patch("routing.services.requests.get")
    @patch("routing.services.geocode_address")
    def test_repeated_route_uses_cache(
        self, mock_geocode, mock_request
    ):
        mock_geocode.side_effect = [
            {"latitude": 40.7128, "longitude": -74.0060},
            {"latitude": 39.9526, "longitude": -75.1652},
        ]

        mock_response = mock_request.return_value
        mock_response.json.return_value = {
            "features": [{
                "properties": {
                    "distance": 100,
                    "time": 6000,
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": [
                        [-74.0060, 40.7128],
                        [-75.1652, 39.9526],
                    ],
                },
            }]
        }

        first_result = self.calculate_route(
            "New York, NY, USA",
            "Philadelphia, PA, USA",
        )

        second_result = self.calculate_route(
            "New York, NY, USA",
            "Philadelphia, PA, USA",
        )

        self.assertEqual(first_result, second_result)
        mock_request.assert_called_once()
        mock_geocode.assert_called()
