import logging

from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import ContactSerializer
from .services import ContactService, MetricsService, RateLimitError

logger = logging.getLogger("apps.contact")


class ContactAPIView(APIView):
    def post(self, request):
        serializer = ContactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        service = ContactService()
        try:
            contact = service.process(serializer.validated_data, request)
        except RateLimitError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except Exception as exc:
            logger.exception("Unable to process contact request")
            MetricsService().increment("contact_failure")
            return Response(
                {"detail": "Unable to process contact request at the moment."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        return Response(
            {
                "detail": "Message received successfully.",
                "sentiment": contact.sentiment,
                "category": contact.category,
                "suggested_reply": contact.auto_response,
            },
            status=status.HTTP_201_CREATED,
        )


class HealthAPIView(APIView):
    def get(self, request):
        return Response(
            {
                "status": "ok",
                "timestamp": timezone.now(),
                "openai_configured": bool(settings.OPENAI_API_KEY),
            },
            status=status.HTTP_200_OK,
        )


class MetricsAPIView(APIView):
    def get(self, request):
        metrics = MetricsService().get_metrics()
        return Response(metrics, status=status.HTTP_200_OK)
