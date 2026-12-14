from django.db import models

# First the model will be created according to CSV file.

class FuelStation(models.Model):
    opis_id = models.IntegerField(db_index=True)
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=2, db_index=True)
    rack_id = models.IntegerField()
    retail_price = models.DecimalField(
        max_digits=10,
        decimal_places=6
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "opis_id",
                    "name",
                    "address",
                    "city",
                    "state",
                    "rack_id",
                    "retail_price",
                ],
                name="unique_fuel_station_record",
            )
        ]


  # I know these variables are not mentioned but both latitude & longitude will store station coordinates after geocoding.
  
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True
    )

    def __str__(self):
        return f"{self.name} - {self.city}, {self.state}"
