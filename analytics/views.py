# analytics/views.py
from datetime import datetime, timedelta

from django.utils import timezone
from django.db.models import Avg, Count, F, ExpressionWrapper, DurationField

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions

from incidents.models import Incident, IncidentFeedback


def _parse_date_param(value: str | None):
  """
  Accepts 'YYYY-MM-DD' (what the frontend sends).
  Returns a date or None; never raises.
  """
  if not value:
      return None
  try:
      return datetime.strptime(value, "%Y-%m-%d").date()
  except Exception:
      return None


class AnalyticsOverviewView(APIView):
    """
    Admin overview: incidents + prank stats + source stats +
    feedback metrics + avg completion time.
    """

    # Use authenticated + manual role check instead of IsAdminUser
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        # Enforce your custom role-based admin
        if getattr(request.user, "role", None) != "ADMIN":
            return Response(
                {"detail": "You do not have permission to perform this action."},
                status=403,
            )

        params = request.query_params
        from_param = params.get("from")
        to_param = params.get("to")

        qs = Incident.objects.all()

        # Date range filter on created_at (date part only)
        from_date = _parse_date_param(from_param)
        to_date = _parse_date_param(to_param)

        if from_date:
            qs = qs.filter(created_at__date__gte=from_date)
        if to_date:
            qs = qs.filter(created_at__date__lte=to_date)

        total_incidents = qs.count()

        # Incidents by status / type / severity
        status_stats = list(
            qs.values("status")
            .annotate(count=Count("id"))
            .order_by("status")
        )

        type_stats = list(
            qs.values("type")
            .annotate(count=Count("id"))
            .order_by("type")
        )

        severity_stats = list(
            qs.values("severity")
            .annotate(count=Count("id"))
            .order_by("severity")
        )

        # Prank vs non-prank
        prank_qs = qs.filter(status="PRANK")
        non_prank_qs = qs.exclude(status="PRANK")

        prank_stats = {
            "total_prank": prank_qs.count(),
            "total_non_prank": non_prank_qs.count(),
        }

        # Source stats (if Incident.source exists)
        if hasattr(Incident, "source"):
            source_stats = list(
                qs.values("source")
                .annotate(count=Count("id"))
                .order_by("source")
            )
        else:
            source_stats = []

        # Feedback metrics
        fb_qs = IncidentFeedback.objects.filter(incident__in=qs)
        feedback_stats = {
            "count": fb_qs.count(),
            "avg_rating": fb_qs.aggregate(avg=Avg("rating"))["avg"],
        }

        # Average completion time in seconds (only completed incidents)
        avg_completion_seconds = None
        if hasattr(Incident, "completed_at"):
            completed_qs = qs.filter(
                created_at__isnull=False,
                completed_at__isnull=False,
                status="COMPLETED",
            )
            completion_expr = ExpressionWrapper(
                F("completed_at") - F("created_at"),
                output_field=DurationField(),
            )
            completed_qs = completed_qs.annotate(
                completion_time=completion_expr
            )
            avg_delta = completed_qs.aggregate(
                avg=Avg("completion_time")
            )["avg"]
            if avg_delta is not None:
                avg_completion_seconds = avg_delta.total_seconds()

        data = {
            "total_incidents": total_incidents,
            "status_stats": status_stats,
            "type_stats": type_stats,
            "severity_stats": severity_stats,
            "prank_stats": prank_stats,
            "source_stats": source_stats,
            "feedback_stats": feedback_stats,
            "avg_completion_seconds": avg_completion_seconds,
        }
        return Response(data)


class MyPerformanceView(APIView):
    """
    GET /api/analytics/my-performance/

    Super-defensive responder performance endpoint.

    Returns a stable structure with zeros/None so the frontend can
    always render without 500s or TypeErrors.
    """

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        # Optional: still enforce role check, but keep it graceful
        if getattr(request.user, "role", None) != "RESPONDER":
            return Response(
                {"detail": "Only responders can view this endpoint."},
                status=403,
            )

        # Base payload – match the keys your frontend expects
        base_payload = {
            "total_assignments": 0,
            "completed_assignments": 0,
            # This is the IMPORTANT one for your .toFixed() call
            "avg_completion_time_minutes": None,
            "avg_rating": None,
            # Frontend expects an array here: perf.recent_feedback.length
            "recent_feedback": [],
        }

        try:
            # In the future you can compute real metrics here,
            # but keep the same keys/shape.
            return Response(base_payload)
        except Exception as exc:
            # Extra safety: never 500 from here
            safe_fallback = {
                **base_payload,
                "error": str(exc),
            }
            return Response(safe_fallback)