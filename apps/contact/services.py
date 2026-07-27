import json
import logging
import os
import time

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone

from .ai_service import AIService
from .models import Contact

logger = logging.getLogger("apps.contact")


class RateLimitError(Exception):
    pass


class RateLimitService:
    def __init__(self, remote_ip: str):
        self.remote_ip = remote_ip
        self.storage_path = settings.BASE_DIR / "runtime" / "rate_limit.json"
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.max_requests = int(os.getenv("RATE_LIMIT_REQUESTS", 5))
        self.window_seconds = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", 60))
        self.data = self._load()

    def _load(self) -> dict:
        if not self.storage_path.exists():
            return {}
        try:
            return json.loads(self.storage_path.read_text())
        except json.JSONDecodeError:
            return {}

    def _save(self) -> None:
        self.storage_path.write_text(json.dumps(self.data, indent=2))

    def check(self) -> None:
        now = int(time.time())
        entries = [int(ts) for ts in self.data.get(self.remote_ip, []) if now - int(ts) < self.window_seconds]
        if len(entries) >= self.max_requests:
            self.data[self.remote_ip] = entries
            self._save()
            raise RateLimitError(
                f"Rate limit exceeded. Maximum {self.max_requests} requests per {self.window_seconds} seconds."
            )
        entries.append(now)
        self.data[self.remote_ip] = entries
        self._save()


class MetricsService:
    def __init__(self):
        self.metrics_path = settings.BASE_DIR / "runtime" / "metrics.json"
        self.metrics_path.parent.mkdir(parents=True, exist_ok=True)
        self.metrics = self._load()

    def _load(self) -> dict:
        if not self.metrics_path.exists():
            return {
                "total_requests": 0,
                "contact_success": 0,
                "contact_failure": 0,
                "rate_limit_hits": 0,
                "ai_fallbacks": 0,
                "last_updated": timezone.now().isoformat(),
            }
        try:
            data = json.loads(self.metrics_path.read_text())
            data.setdefault("total_requests", 0)
            data.setdefault("contact_success", 0)
            data.setdefault("contact_failure", 0)
            data.setdefault("rate_limit_hits", 0)
            data.setdefault("ai_fallbacks", 0)
            data.setdefault("last_updated", timezone.now().isoformat())
            return data
        except json.JSONDecodeError:
            return {
                "total_requests": 0,
                "contact_success": 0,
                "contact_failure": 0,
                "rate_limit_hits": 0,
                "ai_fallbacks": 0,
                "last_updated": timezone.now().isoformat(),
            }

    def _save(self) -> None:
        self.metrics_path.write_text(json.dumps(self.metrics, indent=2))

    def increment(self, key: str, value: int = 1) -> None:
        self.metrics[key] = self.metrics.get(key, 0) + value
        self.metrics["last_updated"] = timezone.now().isoformat()
        self._save()

    def get_metrics(self) -> dict:
        return self.metrics


class EmailService:
    def __init__(self):
        self.owner_email = os.getenv("SITE_OWNER_EMAIL", settings.SITE_OWNER_EMAIL)
        self.from_email = os.getenv("DEFAULT_FROM_EMAIL", settings.DEFAULT_FROM_EMAIL)

    def send_notification(self, contact: Contact) -> None:
        owner_subject = f"New message from {contact.name}"
        owner_body = (
            f"New contact request received:\n\n"
            f"Name: {contact.name}\n"
            f"Email: {contact.email}\n"
            f"Phone: {contact.phone}\n"
            f"Category: {contact.category}\n"
            f"Sentiment: {contact.sentiment}\n\n"
            f"Comment:\n{contact.comment}\n\n"
            f"Suggested reply:\n{contact.auto_response}\n"
        )
        self._send_email(owner_subject, owner_body, [self.owner_email])

        user_subject = f"Thank you for your message, {contact.name}!"
        user_body = (
            f"Hi {contact.name},\n\n"
            f"Thank you for contacting me. I received your message and I will get back to you soon.\n\n"
            f"Suggested response draft:\n{contact.auto_response}\n\n"
            f"Best regards,\nTeam"
        )
        self._send_email(user_subject, user_body, [contact.email], from_email=self.owner_email)

    def _send_email(self, subject: str, body: str, to: list, from_email: str = None) -> None:
        email = EmailMessage(
            subject=subject,
            body=body,
            from_email=from_email or self.from_email,
            to=to,
        )
        email.send(fail_silently=False)


class ContactService:
    def __init__(self):
        self.ai_service = AIService()
        self.metrics = MetricsService()
        self.email_service = EmailService()

    def process(self, validated_data: dict, request) -> Contact:
        remote_ip = request.headers.get("X-Forwarded-For", request.META.get("REMOTE_ADDR", "unknown"))
        rate_limit = RateLimitService(remote_ip)
        try:
            rate_limit.check()
        except RateLimitError:
            self.metrics.increment("rate_limit_hits")
            raise

        self.metrics.increment("total_requests")

        ai_result = self.ai_service.analyze_comment(validated_data["comment"])
        if not ai_result.get("suggested_reply"):
            self.metrics.increment("ai_fallbacks")
            ai_result = self.ai_service.fallback(validated_data["comment"])

        contact = Contact.objects.create(
            name=validated_data["name"],
            email=validated_data["email"],
            phone=validated_data["phone"],
            comment=validated_data["comment"],
            sentiment=ai_result.get("sentiment", "neutral"),
            category=ai_result.get("category", "other"),
            auto_response=ai_result.get("suggested_reply", "Thank you for your message."),
        )

        self.email_service.send_notification(contact)
        self.metrics.increment("contact_success")
        return contact
