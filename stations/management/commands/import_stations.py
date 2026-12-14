import csv

from decimal import Decimal
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from stations.models import FuelStation


class Command(BaseCommand):
    help = "Import fuel stations from a CSV file"

    def add_arguments(self, parser):
        parser.add_argument("csv_file", type=str)

    def handle(self, *args, **options):
        file_path = Path(options["csv_file"])

        if not file_path.exists():
            raise CommandError(f"File not found: {file_path}")

        required_columns = {
            "OPIS Truckstop ID",
            "Truckstop Name",
            "Address",
            "City",
            "State",
            "Rack ID",
            "Retail Price",
        }

        stations = []

      # csv.DictReader reads each CSV row as a Python dictionary.
      
        with open(file_path, newline="", encoding="utf-8-sig") as file:
            reader = csv.DictReader(file)

            if not required_columns.issubset(reader.fieldnames or []):
                raise CommandError("CSV columns do not match the expected format.")

            for row in reader:
                stations.append(
                    FuelStation(
                        opis_id=int(row["OPIS Truckstop ID"]),
                        name=row["Truckstop Name"].strip(),
                        address=row["Address"].strip(),
                        city=row["City"].strip(),
                        state=row["State"].strip(),
                        rack_id=int(row["Rack ID"]),
                        retail_price=Decimal(row["Retail Price"]),
                    )
                )

        with transaction.atomic():
          # inserts multiple model objects efficiently.
            FuelStation.objects.bulk_create(
                stations,
                batch_size=1000,
                ignore_conflicts=True,
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Processed {len(stations)} fuel station records."
            )
        )
