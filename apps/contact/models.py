from django.db import models
from django.utils import timezone


class Contact(models.Model):
    name = models.CharField(max_length=150, verbose_name="Name")
    phone = models.CharField(max_length=100, verbose_name="Phone")
    email = models.EmailField(verbose_name="Email")
    comment = models.TextField(verbose_name="Comment")
    sentiment = models.CharField(max_length=50, blank=True, default="neutral")
    category = models.CharField(max_length=100, blank=True, default="other")
    auto_response = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(default=timezone.now, auto_now_add=True)

    def __str__(self):
        return f"{self.name} <{self.email}>"
