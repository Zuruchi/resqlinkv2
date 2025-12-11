from django.urls import path

from .views import AnalyticsOverviewView, MyPerformanceView

urlpatterns = [
    path("overview/", AnalyticsOverviewView.as_view(), name="analytics-overview"),
    path("my-performance/", MyPerformanceView.as_view(), name="my-performance"),
]