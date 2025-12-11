from django.db import models
from django.conf import settings
from incidents.models import Incident

User = settings.AUTH_USER_MODEL

class Assignment(models.Model):
    class Status(models.TextChoices):
        ASSIGNED = "ASSIGNED", "Assigned"
        ACCEPTED = "ACCEPTED", "Accepted"
        REJECTED = "REJECTED", "Rejected"
        COMPLETED = "COMPLETED", "Completed"

    incident = models.ForeignKey(Incident, on_delete=models.CASCADE, related_name="assignments")
    responder = models.ForeignKey(User, on_delete=models.CASCADE, related_name="assignments")
    dispatcher = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="dispatched_assignments",
    )

    status = models.CharField(max_length=16, choices=Status.choices, default=Status.ASSIGNED)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Incident {self.incident_id} -> {self.responder.username} ({self.status})"