# incidents/serializers.py
from rest_framework import serializers
from .models import Incident, IncidentAttachment, IncidentFeedback


class IncidentSerializer(serializers.ModelSerializer):
    reported_by_username = serializers.ReadOnlyField(source="reported_by.username")
    reporter_identity_prank_count = serializers.SerializerMethodField()
    reporter_identity_incidents_count = serializers.SerializerMethodField()
    resident_name = serializers.SerializerMethodField()
    resident_contact = serializers.SerializerMethodField()
    barangay_name = serializers.SerializerMethodField()

    class Meta:
        model = Incident
        fields = [
            "id",
            "type",
            "severity",
            "description",

            "reporter_type",
            "is_reporter_the_patient",

            "resident_external_id",
            "resident_name",
            "resident_contact",
            "barangay_name",

            "latitude",
            "longitude",
            "address",

            "status",
            "reported_by",
            "reported_by_username",
            "created_at",
            "updated_at",

            "source",
            "reporter_phone",
            "victim_name",
            "device_id",
            "reporter_ip",
            "reporter_identity_prank_count",
            "reporter_identity_incidents_count",
        ]
        read_only_fields = ["reported_by", "status", "created_at", "updated_at", "reporter_ip"]

    def get_resident_name(self, obj):
        """
        Prefer the resolved name from the external Residents API if present,
        otherwise fall back to the generic snapshot field.
        """
        resolved = getattr(obj, "resolved_resident_name", None)
        if resolved:
            return resolved
        return getattr(obj, "resident_name", None)

    def get_resident_contact(self, obj):
        """
        Prefer the resolved phone from the external Residents API if present,
        otherwise fall back to the generic snapshot field, then reporter_phone.
        """
        resolved_phone = getattr(obj, "resolved_resident_phone", None)
        if resolved_phone:
            return resolved_phone

        snapshot_contact = getattr(obj, "resident_contact", None)
        if snapshot_contact:
            return snapshot_contact

        # As a last resort, expose the reporter phone as the contact point
        return getattr(obj, "reporter_phone", None)

    def get_barangay_name(self, obj):
        """
        Return the name of the barangay associated with this incident, if any.

        We first try a direct 'barangay.name' attribute; if not present, we
        fall back to stringifying the related object. If there is no barangay
        relation at all, return None.
        """
        barangay = getattr(obj, "barangay", None)
        if not barangay:
            return None

        name = getattr(barangay, "name", None)
        if name:
            return name

        # Fallback: use the string representation
        return str(barangay)

    def get_reporter_identity_prank_count(self, obj):
        if getattr(obj, "reporter_identity_id", None):
            return obj.reporter_identity.prank_count
        return 0

    def get_reporter_identity_incidents_count(self, obj):
        if getattr(obj, "reporter_identity_id", None):
            return obj.reporter_identity.incidents_count
        return 0


class IncidentAttachmentSerializer(serializers.ModelSerializer):
    uploaded_by_username = serializers.ReadOnlyField(source="uploaded_by.username")
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = IncidentAttachment
        fields = [
            "id",
            "incident",
            "file",
            "file_url",
            "caption",
            "uploaded_by",
            "uploaded_by_username",
            "uploaded_at",
        ]
        read_only_fields = ["uploaded_by", "uploaded_by_username", "uploaded_at", "file_url"]

    def get_file_url(self, obj):
        request = self.context.get("request")
        if obj.file and hasattr(obj.file, "url"):
            if request:
                return request.build_absolute_uri(obj.file.url)
            return obj.file.url
        return None

class IncidentFeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = IncidentFeedback
        fields = ["id", "incident", "rating", "comment", "created_at"]
        read_only_fields = ["id", "incident", "created_at"]