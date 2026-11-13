from django.contrib.auth.models import User
from django.db import models


class Profile(models.Model):
    ROLE_CHOICES = [
        ("customer", "Customer"),
        ("owner", "Owner"),
        ("wholesaler", "Wholesaler"),
        ("loader", "Loading agent"),
        ("driver", "Delivery agent"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="customer")

    def __str__(self):
        return f"{self.user.username} ({self.role})"