# chat/serializers.py
from rest_framework import serializers
from .models import Conversation, Message


class ConversationSerializer(serializers.ModelSerializer):
    participants_usernames = serializers.SlugRelatedField(
        many=True,
        read_only=True,
        slug_field="username",
        source="participants",
    )

    class Meta:
        model = Conversation
        fields = [
            "id",
            "incident",
            "name",
            "participants",
            "participants_usernames",
            "created_at",
        ]
        read_only_fields = ["created_at"]


class MessageSerializer(serializers.ModelSerializer):
    sender_username = serializers.ReadOnlyField(source="sender.username")

    class Meta:
        model = Message
        fields = [
            "id",
            "conversation",
            "sender",
            "sender_username",
            "content",
            "created_at",
        ]
        read_only_fields = ["sender", "sender_username", "created_at"]