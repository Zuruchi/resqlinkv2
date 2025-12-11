from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL

class ResponderProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="responder_profile")

    class Availability(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        BUSY = "BUSY", "Busy"
        OFFLINE = "OFFLINE", "Offline"

    availability = models.CharField(
        max_length=16,
        choices=Availability.choices,
        default=Availability.OFFLINE,
    )

    unit_name = models.CharField(max_length=255, blank=True, null=True)
    vehicle_type = models.CharField(max_length=255, blank=True, null=True)

    last_latitude = models.FloatField(blank=True, null=True)
    last_longitude = models.FloatField(blank=True, null=True)
    last_location_update = models.DateTimeField(blank=True, null=True)

    @property
    def is_available(self) -> bool:
        """
        Convenience flag for checking if this responder is currently available
        for new assignments (availability == AVAILABLE).
        """
        return self.availability == self.Availability.AVAILABLE

    def set_available(self, save: bool = False):
        """
        Mark this responder as available. If save=True, persist immediately.
        """
        self.availability = self.Availability.AVAILABLE
        if save:
            self.save(update_fields=["availability"])

    def set_busy(self, save: bool = False):
        """
        Mark this responder as busy (typically when handling an active incident).
        """
        self.availability = self.Availability.BUSY
        if save:
            self.save(update_fields=["availability"])

    def set_offline(self, save: bool = False):
        """
        Mark this responder as offline (not accepting new assignments).
        """
        self.availability = self.Availability.OFFLINE
        if save:
            self.save(update_fields=["availability"])

    def __str__(self):
        return f"ResponderProfile({self.user.username})"