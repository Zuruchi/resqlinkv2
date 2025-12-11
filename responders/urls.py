# responders/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ResponderProfileViewSet

router = DefaultRouter()
router.register(r"profiles", ResponderProfileViewSet, basename="responder-profile")

urlpatterns = [
    path("", include(router.urls)),
]