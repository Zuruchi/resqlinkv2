# dispatching/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AssignmentViewSet, MapSummaryView, DispatcherDashboardView

router = DefaultRouter()
router.register(r"assignments", AssignmentViewSet, basename="assignment")

urlpatterns = [
    path("map-summary/", MapSummaryView.as_view(), name="map-summary"),
    path("dashboard/", DispatcherDashboardView.as_view(), name="dispatcher-dashboard"),  # 👈 new
    path("", include(router.urls)),
]