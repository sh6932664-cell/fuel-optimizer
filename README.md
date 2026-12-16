
# Fuel Optimizer

A Django REST Framework application that calculates driving routes between US locations, discovers fuel stations along those routes, and recommends cost-effective fuel stops based on fuel prices and vehicle range.

The project uses Geoapify for geocoding, route calculation, and fuel station discovery. Discovered stations are matched against the supplied fuel-price dataset.

## Features

- Geocodes US starting and destination addresses.
- Calculates driving routes and route distances.
- Discovers fuel stations along route geometry.
- Matches discovered stations against the supplied fuel-price CSV.
- Rejects ambiguous or unreliable station matches.
- Calculates cost-effective refuelling stops.
- Estimates fuel consumption and purchase costs.
- Returns route geometry, fuel estimates, station details, and optimization results.
- Provides a browser-based dashboard for route optimization results.
- Includes automated tests for API behavior, optimization, and station matching.

## Technology Stack

- Python 3.13
- Django
- Django REST Framework
- SQLite
- Geoapify APIs
- HTML, CSS, and JavaScript

## Requirements

- Python 3.13 or compatible version
- pip
- Geoapify API key

## Installation

Clone the repository:

    git clone https://github.com/sh6932664-cell/fuel-optimizer.git
    cd fuel-optimizer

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

## Running the Application

Start the Django development server:

    python manage.py runserver

The application will be available at:

    http://127.0.0.1:8000/

## Browser Dashboard

Open the dashboard in your browser:

    http://127.0.0.1:8000/api/dashboard/

The dashboard allows users to:

- Enter starting and destination locations.
- Submit route optimization requests.
- View calculated route distance.
- View estimated fuel consumption.
- Review matched fuel stations and their prices.
- View recommended fuel stops.
- Review fuel purchase costs and remaining fuel.

The dashboard communicates with the existing optimization API using JavaScript Fetch requests.

## API Documentation

### Optimize a Route

**Endpoint**

    POST /api/optimize/

**Content-Type**

    application/json

**Request body**

    {
        "start": "New York, NY, USA",
        "destination": "Chicago, IL, USA"
    }

### Response Structure

A successful response contains:

- `route`: Starting location, destination, distance, travel time, and route geometry.
- `fuel`: Fuel economy, maximum range, estimated fuel consumption, and estimated consumption cost.
- `stations`: Matched fuel stations, prices, and positions along the route.
- `optimization`: Recommended fuel stops, additional fuel purchase cost, and remaining fuel.

### Cost Calculation

The estimated consumption cost is calculated by multiplying estimated fuel consumption by the cheapest matched station price.

The additional fuel purchase cost represents the estimated cost of fuel purchased at the recommended stops.

These are different calculations. The consumption estimate is not the actual purchase expenditure.

## Fuel Optimization Assumptions

- Maximum vehicle range: 500 miles.
- Fuel economy: 10 miles per gallon.
- Tank capacity: 50 gallons.
- Initial fuel level: Full tank by default.
- Fuel stations must be within 1 mile of the route.
- Fuel stops are selected to reduce additional fuel expenditure while respecting vehicle range.

## Testing

Run all automated tests:

    python manage.py test

Run Django system checks:

    python manage.py check

Latest verification:

- 13 automated tests passed.
- No Django system-check issues.

## Project Structure

    config/
        settings.py
        urls.py

    routing/
        templates/
            routing/
                dashboard.html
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
    README.md

## External Services

This project uses Geoapify services for:

- Address geocoding
- Route calculation
- Fuel station discovery along route geometry

External service availability and network connectivity may affect live API requests.

## License

Created as a backend engineering assessment project.
