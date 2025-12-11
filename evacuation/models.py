from django.db import models

class EvacuationCenter(models.Model):
    name = models.CharField(max_length=255)
    barangay = models.CharField(max_length=255)
    capacity = models.IntegerField(blank=True, null=True)
    current_occupancy = models.IntegerField(default=0)

    latitude = models.FloatField()
    longitude = models.FloatField()
    address = models.CharField(max_length=255, blank=True, null=True)

    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.name} ({self.barangay})"