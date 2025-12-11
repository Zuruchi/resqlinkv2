# core/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/accounts/", include("accounts.urls")),
    path("api/incidents/", include("incidents.urls")),
    path("api/responders/", include("responders.urls")),
    path("api/dispatch/", include("dispatching.urls")),
    path("api/chat/", include("chat.urls")),
    path("api/evacuation/", include("evacuation.urls")),
    path("api/residents/", include("residents.urls")),
    path("api/analytics/", include("analytics.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)