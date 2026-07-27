from django.contrib import admin

from .models import Contact


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "phone", "category", "sentiment", "created_at")
    search_fields = ("name", "email", "phone", "comment", "category")
    readonly_fields = ("created_at", "sentiment", "category", "auto_response")
