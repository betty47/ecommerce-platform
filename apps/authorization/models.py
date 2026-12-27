import uuid

from django.conf import settings
from django.db import models


class Permission(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=100, unique=True)
    name = models.CharField(max_length=150)
    description = models.CharField(max_length=255, blank=True)
    is_platform_permission = models.BooleanField(default=False)

    class Meta:
        ordering = ("code",)

    def __str__(self):
        return self.code


class Role(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    business = models.ForeignKey(
        "businesses.Business",
        on_delete=models.CASCADE,
        related_name="roles",
    )
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255, blank=True)
    is_system = models.BooleanField(default=False)
    permissions = models.ManyToManyField(Permission, blank=True, related_name="business_roles")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("business", "name"), name="unique_role_name_per_business"
            ),
        ]
        indexes = [models.Index(fields=("business", "name"), name="role_business_name_idx")]

    def __str__(self):
        return f"{self.business_id}:{self.name}"


class PlatformRole(models.Model):
    class Name(models.TextChoices):
        PLATFORM_OWNER = "Platform Owner", "Platform Owner"
        PLATFORM_ADMINISTRATOR = "Platform Administrator", "Platform Administrator"
        BUSINESS_VERIFICATION_OFFICER = (
            "Business Verification Officer",
            "Business Verification Officer",
        )
        PLATFORM_SUPPORT_AGENT = "Platform Support Agent", "Platform Support Agent"
        REGISTERED_USER = "Registered User", "Registered User"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, choices=Name.choices, unique=True)
    description = models.CharField(max_length=255, blank=True)
    permissions = models.ManyToManyField(Permission, blank=True, related_name="platform_roles")
    users = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="platform_roles",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
