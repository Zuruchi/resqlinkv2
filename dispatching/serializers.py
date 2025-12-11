# dispatching/serializers.py
from rest_framework import serializers
from .models import Assignment

class AssignmentSerializer(serializers.ModelSerializer):
    incident_id = serializers.ReadOnlyField(source="incident.id")
    incident_status = serializers.ReadOnlyField(source="incident.status")
    responder_username = serializers.ReadOnlyField(source="responder.username")
    dispatcher_username = serializers.ReadOnlyField(source="dispatcher.username")

    class Meta:
        model = Assignment
        fields = [
            "id",
            "incident",
            "incident_id",
            "incident_status",
            "responder",
            "responder_username",
            "dispatcher",
            "dispatcher_username",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["dispatcher", "created_at", "updated_at"]