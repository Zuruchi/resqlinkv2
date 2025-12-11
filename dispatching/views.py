# dispatching/views.py
from rest_framework import viewsets, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied

from .models import Assignment
from .serializers import AssignmentSerializer
from accounts.models import User
from incidents.models import Incident
from responders.models import ResponderProfile
from incidents.utils import user_can_access_incident
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin

class AssignmentViewSet(viewsets.ModelViewSet):
    queryset = Assignment.objects.select_related("incident", "responder", "dispatcher").all()
    serializer_class = AssignmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == User.Roles.RESPONDER:
            return self.queryset.filter(responder=user)
        return self.queryset

    def perform_create(self, serializer):
        user = self.request.user
        if user.role not in [User.Roles.ADMIN, User.Roles.DISPATCHER]:
            raise PermissionDenied("Only dispatchers or admins can create assignments.")

        assignment = serializer.save(dispatcher=user)

        #When assignment is created, mark incident as DISPATCHED if still REPORTED
        incident = assignment.incident
        if incident.status == Incident.Status.REPORTED:
            incident.status = Incident.Status.DISPATCHED
            incident.save()

    def perform_update(self, serializer):
        user = self.request.user
        assignment = self.get_object()

        if user.role == User.Roles.RESPONDER and assignment.responder != user:
            raise PermissionDenied("You can only update your own assignments.")

        serializer.save()

class MapSummaryView(APIView):
    """
    Returns a summary of incidents + responders for map display.

    - Dispatcher/Admin:
        All active incidents + all responders with location.
    - Barangay Official:
        Active incidents reported by their barangay
        + responders assigned to those incidents (with location).
    - Responder:
        Active incidents assigned to them + their own location.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user

        # ---- INCIDENTS ----
        incidents_qs = Incident.objects.all()

        # Only "active" incidents for the map by default
        active_statuses = [
            Incident.Status.REPORTED,
            Incident.Status.DISPATCHED,
            Incident.Status.EN_ROUTE,
            Incident.Status.ON_SCENE,
        ]
        incidents_qs = incidents_qs.filter(status__in=active_statuses)

        # Optional filters from query params
        params = request.query_params
        status_value = params.get("status")
        if status_value:
            # If caller passes a specific status, override the active-status set
            incidents_qs = incidents_qs.filter(status=status_value)

        severity_value = params.get("severity")
        if severity_value:
            incidents_qs = incidents_qs.filter(severity=severity_value)

        source_value = params.get("source")
        if source_value:
            incidents_qs = incidents_qs.filter(source=source_value)

        from_value = params.get("from")
        to_value = params.get("to")
        if from_value:
            incidents_qs = incidents_qs.filter(created_at__date__gte=from_value)
        if to_value:
            incidents_qs = incidents_qs.filter(created_at__date__lte=to_value)

        # Role-based filtering for incidents
        if user.role == User.Roles.BARANGAY_OFFICIAL:
            if not user.barangay:
                incidents_qs = incidents_qs.none()
            else:
                incidents_qs = incidents_qs.filter(
                    reported_by__barangay=user.barangay
                )

        elif user.role == User.Roles.RESPONDER:
            assigned_ids = Assignment.objects.filter(
                responder=user
            ).values_list("incident_id", flat=True)
            incidents_qs = incidents_qs.filter(id__in=assigned_ids)

        # Dispatcher/Admin: see all active incidents

        incidents_qs = incidents_qs.select_related("reported_by")

        incidents_data = []
        for inc in incidents_qs:
            if inc.reported_by and getattr(inc.reported_by, "barangay", None):
                # User.barangay is a string field, not a ForeignKey
                reported_by_barangay = inc.reported_by.barangay
            else:
                reported_by_barangay = None

            incidents_data.append({
                "id": inc.id,
                "type": inc.type,
                "severity": inc.severity,
                "status": inc.status,
                "latitude": inc.latitude,
                "longitude": inc.longitude,
                "address": inc.address,
                "resident_name": inc.resident_name,
                "resident_external_id": inc.resident_external_id,
                "reported_by": inc.reported_by.username if inc.reported_by else None,
                "reported_by_barangay": reported_by_barangay,
                "source": inc.source,
                "created_at": inc.created_at,
            })

        # ---- RESPONDERS ----
        responders_qs = ResponderProfile.objects.select_related("user")

        if user.role == User.Roles.RESPONDER:
            # Only this responder
            responders_qs = responders_qs.filter(user=user)

        elif user.role == User.Roles.BARANGAY_OFFICIAL:
            # Extra-strict: only responders assigned to THIS barangay's active incidents
            incident_ids = list(incidents_qs.values_list("id", flat=True))
            if incident_ids:
                assigned_responder_ids = Assignment.objects.filter(
                    incident_id__in=incident_ids
                ).values_list("responder_id", flat=True).distinct()
                responders_qs = responders_qs.filter(user_id__in=assigned_responder_ids)
            else:
                responders_qs = responders_qs.none()

        # Dispatcher/Admin: see all responders

        responders_data = []
        for rp in responders_qs:
            if rp.last_latitude is None or rp.last_longitude is None:
                continue

            responders_data.append({
                "id": rp.id,
                "user_id": rp.user_id,
                "username": rp.user.username,
                "availability": rp.availability,
                "unit_name": rp.unit_name,
                "vehicle_type": rp.vehicle_type,
                "last_latitude": rp.last_latitude,
                "last_longitude": rp.last_longitude,
                "last_location_update": rp.last_location_update,
            })

        return Response({
            "incidents": incidents_data,
            "responders": responders_data,
        })
    
class DispatcherDashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dispatching/dashboard.html"

    def dispatch(self, request, *args, **kwargs):
        # Optionally restrict to dispatcher/admin roles only
        user = request.user
        if user.role not in [User.Roles.ADMIN, User.Roles.DISPATCHER]:
            from django.http import HttpResponseForbidden
            return HttpResponseForbidden("Dispatcher dashboard is only for dispatchers/admins.")
        return super().dispatch(request, *args, **kwargs)