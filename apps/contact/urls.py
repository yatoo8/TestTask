from django.urls import path
from drf_spectacular.views import SpectacularAPIView

from .views import ContactAPIView

urlpatterns = [
    path("contact", ContactAPIView.as_view(), name="contact"),
    path("schema", SpectacularAPIView.as_view(), name="schema"),
]
