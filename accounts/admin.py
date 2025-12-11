from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (
        ("Role & Extra Info", {"fields": ("role", "barangay", "contact_number")}),
    )
    list_display = ("username", "email", "role", "barangay", "is_staff")
    list_filter = ("role", "barangay", "is_staff")