from django.urls import path

from .views import JobCheckCreateView, JobCheckDetailView

urlpatterns = [
    path("", JobCheckCreateView.as_view(), name="job-check-create"),
    path("<uuid:pk>/", JobCheckDetailView.as_view(), name="job-check-detail"),
]
