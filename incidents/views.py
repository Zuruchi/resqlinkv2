# incidents/views.py
import logging

import requests
from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status as drf_status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from dispatching.models import Assignment
from .models import (
    Incident,
    IncidentAttachment,
    IncidentFeedback,
    ReporterIdentity,
)
from .serializers import (
    IncidentSerializer,
    IncidentAttachmentSerializer,
    IncidentFeedbackSerializer,
)
from .utils import user_can_access_incident

logger = logging.getLogger(__name__)


class IncidentViewSet(viewsets.ModelViewSet):
    """
    Main viewset for incidents at /api/incidents/.
    Uses user_can_access_incident to restrict which incidents a user can see.
    """
    queryset = Incident.objects.all().order_by("-created_at")
    serializer_class = IncidentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        """
        Base queryset for incidents, with support for simple filtering via
        query params and then enforcing user_can_access_incident.

        Supported query params:
        - status: filter by exact incident status
        - severity: filter by exact severity
        - source: filter by incident source (SELF_REPORT, BYSTANDER_QR, etc.)
        - barangay: filter by barangay name (via incident.barangay__name)
        - from: ISO date (YYYY-MM-DD) for created_at__date__gte
        - to: ISO date (YYYY-MM-DD) for created_at__date__lte
        """
        user = self.request.user
        qs = super().get_queryset()
        params = self.request.query_params

        status_value = params.get("status")
        if status_value:
            qs = qs.filter(status=status_value)

        severity_value = params.get("severity")
        if severity_value:
            qs = qs.filter(severity=severity_value)

        source_value = params.get("source")
        if source_value:
            qs = qs.filter(source=source_value)

        barangay_value = params.get("barangay")
        if barangay_value:
            # Adjust this if your Incident model uses a different relation/field
            qs = qs.filter(barangay__name=barangay_value)

        from_value = params.get("from")
        to_value = params.get("to")
        if from_value:
            qs = qs.filter(created_at__date__gte=from_value)
        if to_value:
            qs = qs.filter(created_at__date__lte=to_value)

        # Keep only incidents the user is allowed to access
        allowed_ids = [
            inc.id for inc in qs
            if user_can_access_incident(user, inc)
        ]
        return qs.filter(id__in=allowed_ids)

    @action(detail=True, methods=["post"], url_path="mark-prank")
    def mark_prank(self, request, pk=None):
        """
        Mark an incident as a prank/false report and update reporter stats.

        Only ADMIN and DISPATCHER roles are allowed to perform this action.
        """
        user = request.user
        if getattr(user, "role", None) not in [User.Roles.ADMIN, User.Roles.DISPATCHER]:
            raise PermissionDenied("You are not allowed to mark incidents as prank.")

        incident = self.get_object()

        # Mark status as PRANK (ensure your Incident.status choices handle this value)
        incident.status = "PRANK"
        incident.save(update_fields=["status"])

        # Increment prank_count on the linked reporter identity, if any
        if getattr(incident, "reporter_identity_id", None):
            ri = incident.reporter_identity
            ri.prank_count += 1
            ri.save(update_fields=["prank_count"])

        serializer = self.get_serializer(incident)
        return Response(serializer.data)

    @action(detail=True, methods=["patch"], url_path="update-status")
    def update_status(self, request, pk=None):
        """
        Custom endpoint to update an incident's status.

        This method deliberately does not use get_queryset()/get_object() for
        the lookup so it won't 404 just because the incident is filtered out
        of the viewset queryset. Instead, it:
        - Looks up the Incident by primary key directly.
        - Returns a clear 404 if the incident truly does not exist.
        - Uses user_can_access_incident() to enforce permissions and returns
          403 with a clear message if the user cannot modify it.
        """
        user = request.user

        try:
            incident = Incident.objects.get(pk=pk)
        except Incident.DoesNotExist:
            return Response(
                {"detail": "Incident not found."},
                status=drf_status.HTTP_404_NOT_FOUND,
            )

        # Permission check: still enforce access rules, but return 403 instead of a silent 404
        if not user_can_access_incident(user, incident):
            return Response(
                {"detail": "You do not have permission to modify this incident."},
                status=drf_status.HTTP_403_FORBIDDEN,
            )

        new_status = request.data.get("status")
        if not new_status:
            return Response(
                {"detail": "Missing 'status' in request body."},
                status=drf_status.HTTP_400_BAD_REQUEST,
            )

        # Optional: validate that the provided status is one of the allowed choices
        allowed_statuses = getattr(getattr(Incident, "Status", None), "values", None)
        if allowed_statuses is not None and new_status not in allowed_statuses:
            return Response(
                {"detail": f"Invalid status '{new_status}'."},
                status=drf_status.HTTP_400_BAD_REQUEST,
            )

        incident.status = new_status
        incident.save(update_fields=["status"])

        serializer = self.get_serializer(incident)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="my-assignments")
    def my_assignments(self, request):
        """
        Return incidents assigned to the logged-in responder.

        If the logged-in user is not a RESPONDER, an empty list is returned.
        """
        user = request.user

        # Only responders have 'my assignments'
        if getattr(user, "role", None) != User.Roles.RESPONDER:
            return Response([], status=drf_status.HTTP_200_OK)

        # Find all assignments for this responder
        assignments_qs = Assignment.objects.filter(responder=user)
        incident_ids = assignments_qs.values_list("incident_id", flat=True)

        # Reuse get_queryset() to enforce user_can_access_incident, then filter by these ids
        qs = self.get_queryset().filter(id__in=incident_ids).distinct()

        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)

class IncidentAttachmentViewSet(viewsets.ModelViewSet):
    """
    Upload and list attachments for incidents.
    Only users who can access an incident can see its attachments.
    """
    queryset = IncidentAttachment.objects.select_related(
        "incident", "uploaded_by"
    ).all().order_by("-uploaded_at")
    serializer_class = IncidentAttachmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = super().get_queryset()

        # Optional filter by incident id
        incident_id = self.request.query_params.get("incident")
        if incident_id:
            qs = qs.filter(incident_id=incident_id)

        # Keep only attachments for incidents the user can access
        incident_ids = {
            att.incident_id
            for att in qs.select_related("incident")
        }
        allowed_ids = [
            iid for iid in incident_ids
            if user_can_access_incident(user, Incident.objects.get(id=iid))
        ]
        return qs.filter(incident_id__in=allowed_ids)

    def perform_create(self, serializer):
        user = self.request.user
        incident = serializer.validated_data["incident"]

        if not user_can_access_incident(user, incident):
            raise PermissionDenied("You are not allowed to add attachments to this incident.")

        serializer.save(uploaded_by=user)

    def perform_destroy(self, instance):
        user = self.request.user
        # Only admin/dispatcher or the uploader can delete
        if not (
            user.role in [User.Roles.ADMIN, User.Roles.DISPATCHER]
            or instance.uploaded_by_id == user.id
        ):
            raise PermissionDenied("You are not allowed to delete this attachment.")
        instance.delete()

class IncidentFeedbackView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, incident_id):
        # Only barangay officials can submit feedback in v1
        if getattr(request.user, "role", None) != User.Roles.BARANGAY_OFFICIAL:
            return Response(
                {"detail": "Forbidden"},
                status=drf_status.HTTP_403_FORBIDDEN,
            )

        incident = get_object_or_404(Incident, pk=incident_id)

        if incident.status != "COMPLETED":
            return Response(
                {"detail": "Incident not completed yet."},
                status=drf_status.HTTP_400_BAD_REQUEST,
            )

        # one feedback per incident
        if hasattr(incident, "feedback"):
            return Response(
                {"detail": "Feedback already submitted."},
                status=drf_status.HTTP_400_BAD_REQUEST,
            )

        serializer = IncidentFeedbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(
            incident=incident,
            barangay_official=request.user,
        )
        return Response(serializer.data, status=drf_status.HTTP_201_CREATED)

    def get(self, request, incident_id):
        incident = get_object_or_404(Incident, pk=incident_id)
        try:
            feedback = incident.feedback
        except IncidentFeedback.DoesNotExist:
            return Response({"detail": "No feedback yet."}, status=404)
        serializer = IncidentFeedbackSerializer(feedback)
        return Response(serializer.data)

class PublicIncidentCreateView(APIView):
    """
    Public endpoint to create incidents (self-report or bystander).

    This is for guest / civilian flows. It allows unauthenticated
    creation of an incident while still capturing basic metadata such
    as IP address and optional device ID.
    """

    permission_classes = [permissions.AllowAny]

    def _fetch_external_resident(self, external_id: str):
        """
        Optional helper to look up a resident from the external Residents API
        using the resident_external_id coming from QR / barangay ID.

        This does not fail the request if the external service is down or
        misconfigured; it simply returns None in that case.
        """
        base_url = getattr(settings, "RESIDENTS_API_BASE_URL", None)
        api_key = getattr(settings, "RESIDENTS_API_KEY", None)

        if not base_url:
            logger.warning(
                "RESIDENTS_API_BASE_URL is not configured; "
                "skipping external resident lookup."
            )
            return None

        url = f"{base_url.rstrip('/')}/residents/{external_id}/"
        headers = {}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"

        try:
            resp = requests.get(url, headers=headers, timeout=5)
        except Exception as exc:  # pragma: no cover - network failures
            logger.exception("Error calling Residents API: %s", exc)
            return None

        if resp.status_code != 200:
            logger.warning(
                "Residents API returned %s for external_id=%s",
                resp.status_code,
                external_id,
            )
            return None

        try:
            data = resp.json()
        except Exception as exc:
            logger.exception("Failed to parse Residents API JSON: %s", exc)
            return None

        return data

    def post(self, request):
        # Derive reporter IP address
        xff = request.META.get("HTTP_X_FORWARDED_FOR")
        if xff:
            reporter_ip = xff.split(",")[0].strip()
        else:
            reporter_ip = request.META.get("REMOTE_ADDR")

        # Optional device ID from header
        device_id = request.headers.get("X-Device-Id")

        serializer = IncidentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        reporter_phone = serializer.validated_data.get("reporter_phone", "")

        # Optional: look up the resident in the external Residents API
        # when a resident_external_id is provided (from QR / barangay ID).
        resident_external_id = serializer.validated_data.get(
            "resident_external_id"
        )
        external_resident = None
        if resident_external_id:
            external_resident = self._fetch_external_resident(
                resident_external_id
            )

        # Link or create a ReporterIdentity for this device/phone
        reporter_identity = None
        if device_id or reporter_phone or reporter_ip:
            reporter_identity, created = ReporterIdentity.objects.get_or_create(
                device_id=device_id or "",
                reporter_phone=reporter_phone,
                defaults={"reporter_ip": reporter_ip},
            )
            # If this identity existed and has no IP yet, backfill it
            if reporter_ip and not reporter_identity.reporter_ip:
                reporter_identity.reporter_ip = reporter_ip
                reporter_identity.save(update_fields=["reporter_ip"])

        # Extract any resolved resident fields if we managed to call the external API
        resolved_name = None
        resolved_barangay = None
        resolved_phone = None
        if external_resident:
            # Adjust these keys based on your actual Residents API response
            resolved_name = (
                external_resident.get("full_name")
                or external_resident.get("name")
            )
            resolved_barangay = (
                external_resident.get("barangay_name")
                or external_resident.get("barangay")
            )
            resolved_phone = (
                external_resident.get("phone")
                or external_resident.get("contact_number")
            )

        incident = serializer.save(
            # If user is authenticated (e.g. logged-in resident), keep link
            reported_by=request.user if request.user.is_authenticated else None,
            # Set anti-prank metadata
            reporter_ip=reporter_ip,
            device_id=device_id or serializer.validated_data.get("device_id", ""),
            reporter_identity=reporter_identity,
            # Snapshot of resident data (will be preferred by the serializer)
            resolved_resident_name=resolved_name,
            resolved_resident_barangay=resolved_barangay,
            resolved_resident_phone=resolved_phone,
            # Keep generic snapshot fields in sync when we have resolved data
            resident_name=resolved_name
            or serializer.validated_data.get("resident_name", None),
            resident_contact=resolved_phone
            or serializer.validated_data.get("resident_contact", None),
        )

        # Bump the incident count for this reporter identity
        if reporter_identity is not None:
            reporter_identity.incidents_count += 1
            reporter_identity.save(update_fields=["incidents_count"])

        output = IncidentSerializer(incident).data

        # Optionally include the external resident payload in the response
        # so clients (e.g. dispatcher UI) can show more details immediately.
        if external_resident is not None:
            output["external_resident"] = external_resident

        return Response(output, status=drf_status.HTTP_201_CREATED)