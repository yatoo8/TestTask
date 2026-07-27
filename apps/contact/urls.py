from django.urls import path
from rest_framework.schemas import get_schema_view

from .views import ContactAPIView, HealthAPIView, MetricsAPIView

schema_view = get_schema_view(
    title="Landing Presentation API",
    description="API for developer landing page contact form and service health.",
    version="1.0.0",
)

urlpatterns = [
    path("contact", ContactAPIView.as_view(), name="contact"),
    path("health", HealthAPIView.as_view(), name="health"),
    path("metrics", MetricsAPIView.as_view(), name="metrics"),
    path("schema", schema_view, name="openapi-schema"),
]
