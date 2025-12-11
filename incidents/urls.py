from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    IncidentViewSet,
    IncidentAttachmentViewSet,
    IncidentFeedbackView,
    PublicIncidentCreateView,
)

router = DefaultRouter()
router.register(r"", IncidentViewSet, basename="incident")
router.register(r"attachments", IncidentAttachmentViewSet, basename="incident-attachment")

urlpatterns = [
    path("public/", PublicIncidentCreateView.as_view(), name="incident-public-create"),
    path("", include(router.urls)),
    path("<int:incident_id>/feedback/", IncidentFeedbackView.as_view(), name="incident-feedback"),
]