# chat/views.py
from rest_framework import viewsets, permissions
from rest_framework.exceptions import PermissionDenied
from .models import Conversation, Message
from .serializers import ConversationSerializer, MessageSerializer
from incidents.models import Incident
from incidents.utils import user_can_access_incident


class ConversationViewSet(viewsets.ModelViewSet):
    """
    Conversations that the current user participates in.
    Optionally filtered by incident id: ?incident=<id>
    """
    serializer_class = ConversationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Conversation.objects.filter(
            participants=user
        ).order_by("-created_at")

        incident_id = self.request.query_params.get("incident")
        if incident_id:
            qs = qs.filter(incident_id=incident_id)

        return qs.distinct()

    def perform_create(self, serializer):
        user = self.request.user
        incident = serializer.validated_data.get("incident")

        # If conversation is tied to an incident, check access
        if incident and not user_can_access_incident(user, incident):
            raise PermissionDenied("You are not allowed to create a conversation for this incident.")

        conv = serializer.save()
        # Ensure current user is a participant
        conv.participants.add(user)


class MessageViewSet(viewsets.ModelViewSet):
    """
    Messages inside conversations the user is part of.
    - List:   /api/chat/messages/?conversation=<id>
    - Create: POST with conversation + content
    """
    serializer_class = MessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Message.objects.filter(
            conversation__participants=user
        ).select_related(
            "conversation", "sender"
        ).order_by("created_at")

        conversation_id = self.request.query_params.get("conversation")
        if conversation_id:
            qs = qs.filter(conversation_id=conversation_id)

        return qs

    def perform_create(self, serializer):
        conversation = serializer.validated_data["conversation"]
        user = self.request.user

        # Ensure user is participant of this conversation
        if not conversation.participants.filter(id=user.id).exists():
            raise PermissionDenied("You are not a participant of this conversation.")

        serializer.save(sender=user)