# chat/models.py
from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL


class Conversation(models.Model):
    """
    Conversation can be:
    - Linked to a specific incident (1 incident = 1 room)
    - Or a general/team conversation (no incident)
    """
    incident = models.ForeignKey(
        "incidents.Incident",
        on_delete=models.CASCADE,
        related_name="conversations",
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=255, blank=True, null=True)

    participants = models.ManyToManyField(
        User,
        related_name="conversations",
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        if self.incident_id:
            return f"Conversation for Incident #{self.incident_id}"
        return self.name or f"Conversation #{self.pk}"


class Message(models.Model):
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Msg #{self.pk} in Conv #{self.conversation_id} by {self.sender}"