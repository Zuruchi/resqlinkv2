from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Roles(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        DISPATCHER = "DISPATCHER", "Dispatcher"
        RESPONDER = "RESPONDER", "Responder"
        BARANGAY_OFFICIAL = "BARANGAY_OFFICIAL", "Barangay Official"

    role = models.CharField(
        max_length=32,
        choices=Roles.choices,
        default=Roles.BARANGAY_OFFICIAL,
    )

    barangay = models.CharField(max_length=255, blank=True, null=True)
    contact_number = models.CharField(max_length=50, blank=True, null=True)

    def is_admin(self):
        return self.role == self.Roles.ADMIN

    def is_dispatcher(self):
        return self.role == self.Roles.DISPATCHER

    def is_responder(self):
        return self.role == self.Roles.RESPONDER

    def is_barangay_official(self):
        return self.role == self.Roles.BARANGAY_OFFICIAL