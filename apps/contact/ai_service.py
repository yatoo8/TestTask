import json
import logging

from django.conf import settings

logger = logging.getLogger("apps.contact")

try:
    import openai
except ImportError:  # pragma: no cover
    openai = None


class AIError(Exception):
    pass


class AIService:
    def __init__(self):
        self.api_key = getattr(settings, "OPENAI_API_KEY", None)
        self.model = getattr(settings, "OPENAI_MODEL", "gpt-3.5-turbo")
        if openai and self.api_key:
            openai.api_key = self.api_key

    def analyze_comment(self, comment: str) -> dict:
        if not self.api_key or openai is None:
            logger.warning("AI integration is not configured; falling back to local analysis")
            return self.fallback(comment)

        prompt = (
            "Analyze the following customer message and return a strict JSON object with keys:\n"
            "- sentiment: positive, neutral, or negative\n"
            "- category: collaboration, support, feedback, or other\n"
            "- suggested_reply: a short polite reply to the sender\n"
            "Do not include any extra explanation outside the JSON structure.\n"
            f"Comment: \"{comment.strip()}\"\n"
        )

        try:
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You analyze customer comments and produce valid JSON."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.0,
                max_tokens=250,
            )
            text = response.choices[0].message.content.strip()
            return self.parse_response(text)
        except Exception:
            logger.exception("AI request failed; using fallback analysis")
            return self.fallback(comment)

    def parse_response(self, text: str) -> dict:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            logger.warning("Could not parse AI response as JSON: %s", text)
            return self.fallback(text)

    def fallback(self, comment: str) -> dict:
        normalized = comment.strip().lower()
        sentiment = "neutral"
        if any(word in normalized for word in ["thank", "great", "love", "awesome", "happy"]):
            sentiment = "positive"
        elif any(word in normalized for word in ["problem", "error", "issue", "not working", "bad", "sorry"]):
            sentiment = "negative"

        if any(word in normalized for word in ["hire", "collaborate", "project", "work together", "proposal"]):
            category = "collaboration"
        elif any(word in normalized for word in ["help", "support", "issue", "bug", "question"]):
            category = "support"
        elif any(word in normalized for word in ["feedback", "suggestion", "review", "opinion"]):
            category = "feedback"
        else:
            category = "other"

        if sentiment == "negative":
            suggested_reply = (
                "Thank you for your message. I’m sorry you’re experiencing this and I will review it promptly."
            )
        elif category == "collaboration":
            suggested_reply = (
                "Thank you for reaching out. I’m excited to learn more about your project and will reply soon."
            )
        else:
            suggested_reply = (
                "Thank you for your message. I have received your request and will respond as soon as possible."
            )

        return {
            "sentiment": sentiment,
            "category": category,
            "suggested_reply": suggested_reply,
        }
