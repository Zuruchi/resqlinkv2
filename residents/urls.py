# residents/urls.py
from django.urls import path
from .views import ResidentSearchView, ResidentDetailProxyView

urlpatterns = [
    path("search/", ResidentSearchView.as_view(), name="resident-search"),
    path("<str:resident_id>/", ResidentDetailProxyView.as_view(), name="resident-detail"),
]