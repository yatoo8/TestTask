from rest_framework import serializers
from apps.contact.models import Contact


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = (
            "name",
            "email",
            "phone",
            "comment",
        )

    def validate_name(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError("Name is too short.")
        return value.strip()

    def validate_phone(self, value):
        normalized = value.strip()
        if len(normalized) < 8:
            raise serializers.ValidationError("Invalid phone number.")
        return normalized

    def validate_email(self, value):
        return value.strip().lower()

    def validate_comment(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Comment is too short.")
        return value.strip()
