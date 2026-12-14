# Fuel Optimizer API

A Django REST Framework API that calculates routes between US locations and identifies cost-effective fuel stops along the route.

The application uses Geoapify for geocoding, routing, and fuel station discovery, and matches discovered stations against the supplied fuel-price dataset.

## Features

- Geocodes US starting and destination addresses.
- Calculates driving routes and route distances.
- Finds fuel stations along the route.
- Matches discovered stations against the supplied fuel-price CSV.
- Rejects ambiguous or unreliable station matches.
- Calculates cost-effective refuelling stops.
- Returns route geometry, fuel estimates, station details, and optimization results.
- Includes automated tests for optimization, API behavior, and station matching.

## Technology Stack

- Python
- Django
- Django REST Framework
- SQLite
- Geoapify APIs

## Requirements

- Python 3.13 or compatible version
- pip
- Geoapify API key

## Installation

Clone the repository:

    git clone https://github.com/sh6932664-cell/fuel-optimizer.git
    cd fuel_optimizer

Create and activate a virtual environment:

    python -m venv venv
    source venv/bin/activate

Install dependencies:

    pip install -r requirements.txt

## Configuration

Create a `.env` file in the project root:

    GEOAPIFY_API_KEY=your_geoapify_api_key

Obtain an API key from:

https://www.geoapify.com/

Do not commit your `.env` file or expose your API key.

## Database Setup

Apply database migrations:

    python manage.py migrate

Import the supplied fuel station dataset:

    python manage.py import_stations fuel-prices-for-be-assessment.csv

## Run the API

    python manage.py runserver

The API will be available at:

    http://127.0.0.1:8000/

## API Usage

### Optimize a Route

**Endpoint**

    POST /api/optimize/

**Content-Type**

    application/json

**Request body**

    {
        "start": "New York, NY, USA",
        "destination": "Philadelphia, PA, USA"
    }

### Response

The successful response contains:

- `route`: start, destination, distance, travel time, and route geometry.
- `fuel`: fuel economy, maximum range, estimated fuel consumption, and estimated consumption cost.
- `stations`: matched fuel stations, prices, and positions along the route.
- `optimization`: recommended fuel stops, additional fuel expenditure, and remaining fuel.

The estimated consumption cost is calculated using the cheapest matched station price. It is an estimate, not the actual cost of purchasing fuel.

## Fuel Optimization Assumptions

- Maximum vehicle range: 500 miles.
- Fuel economy: 10 miles per gallon.
- Tank capacity: 50 gallons.
- Initial fuel level: full tank by default.
- Fuel stations must be within 1 mile of the route.
- Fuel stops are selected to reduce additional fuel expenditure while respecting vehicle range.

## Running Tests

Run the routing and fuel optimization tests:

    python manage.py test routing

Run Django system checks:

    python manage.py check

## Project Structure

    config/
        settings.py
        urls.py

    routing/
        optimization.py
        serializers.py
        services.py
        tests.py
        urls.py
        views.py

    stations/
        management/
        migrations/
        models.py
        services.py

    fuel-prices-for-be-assessment.csv
    manage.py
    requirements.txt

## External Services

This project uses Geoapify services for:

- Address geocoding
- Route calculation
- Fuel station discovery along route geometry

## License

Created as a backend engineering assessment project.
