# responders/serializers.py
from rest_framework import serializers
from .models import ResponderProfile


class ResponderSerializer(serializers.ModelSerializer):
    user_id = serializers.ReadOnlyField(source="user.id")
    username = serializers.ReadOnlyField(source="user.username")

    class Meta:
        model = ResponderProfile
        fields = [
            "id",
            "user_id",
            "username",
            "availability",
            "unit_name",
            "vehicle_type",
            "last_latitude",
            "last_longitude",
            "last_location_update",
        ]
        # Only include fields that actually exist on the serializer/model
        read_only_fields = [
            "id",
            "user_id",
            "username",
            "last_location_update",
        ]


# Backwards-compat alias if anything still imports ResponderProfileSerializer
ResponderProfileSerializer = ResponderSerializer