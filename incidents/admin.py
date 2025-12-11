from django.contrib import admin
from .models import Incident

@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ("id", "type", "status", "reported_by", "created_at")
    list_filter = ("type", "status", "created_at")
    search_fields = ("id", "description", "resident_name", "resident_contact")