# responders/views.py
from rest_framework import viewsets, permissions
from .models import ResponderProfile
from .serializers import ResponderProfileSerializer
from accounts.models import User
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status

class ResponderProfileViewSet(viewsets.ModelViewSet):
    queryset = ResponderProfile.objects.select_related("user").all()
    serializer_class = ResponderProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = self.queryset

        availability = self.request.query_params.get("availability")
        if availability:
            qs = qs.filter(availability=availability)

        if user.role == User.Roles.RESPONDER:
            qs = qs.filter(user=user)

        return qs

    @action(detail=False, methods=["post"], url_path="update-location")
    def update_location(self, request):
        """
        POST /api/responders/profiles/update-location/
        Body: {"latitude": 14.6, "longitude": 120.98}
        Only responders can update their own location.
        """
        user = request.user
        if user.role != User.Roles.RESPONDER:
            return Response(
                {"detail": "Only responders can update their location."},
                status=status.HTTP_403_FORBIDDEN,
            )

        lat = request.data.get("latitude")
        lng = request.data.get("longitude")

        if lat is None or lng is None:
            return Response(
                {"detail": "latitude and longitude are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            profile = ResponderProfile.objects.get(user=user)
        except ResponderProfile.DoesNotExist:
            return Response(
                {"detail": "Responder profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        profile.last_latitude = lat
        profile.last_longitude = lng
        profile.save(update_fields=["last_latitude", "last_longitude", "last_location_update"])

        return Response({"detail": "Location updated."})

    @action(detail=False, methods=["get", "patch"], url_path="me")
    def me(self, request):
        """
        GET /api/responders/profiles/me/
        PATCH /api/responders/profiles/me/

        Returns or updates the profile of the currently logged-in responder.
        If a responder profile does not exist yet, it will be created automatically.
        Non-responders will receive 403.
        """
        user = request.user
        if user.role != User.Roles.RESPONDER:
            return Response(
                {"detail": "Not a responder."},
                status=status.HTTP_403_FORBIDDEN,
            )

        profile, created = ResponderProfile.objects.get_or_create(user=user)

        if request.method == "GET":
            serializer = self.get_serializer(profile)
            return Response(serializer.data)

        # PATCH - allow partial updates (e.g. availability)
        serializer = self.get_serializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)