import logging

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import ContactSerializer
from .services import ContactService, RateLimitError

logger = logging.getLogger("apps.contact")


class ContactAPIView(APIView):
    @extend_schema(
        summary="Отправка формы обратной связи",
        request=ContactSerializer,
        responses={
            201: {
                "type": "object",
                "properties": {
                    "detail": {"type": "string"},
                    "sentiment": {"type": "string"},
                    "category": {"type": "string"},
                    "suggested_reply": {"type": "string"},
                },
            },
            400: {"type": "object"},
            429: {"type": "object"},
            500: {"type": "object"},
        },
    )
    def post(self, request):
        serializer = ContactSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        service = ContactService()
        try:
            contact = service.process(serializer.validated_data, request)
        except RateLimitError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        except Exception:
            logger.exception("Unable to process contact request")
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
