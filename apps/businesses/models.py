import uuid

from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Business(models.Model):
    class ApprovalStatus(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        SUSPENDED = "SUSPENDED", "Suspended"

    class PublicationStatus(models.TextChoices):
        UNPUBLISHED = "UNPUBLISHED", "Unpublished"
        PUBLISHED = "PUBLISHED", "Published"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="owned_businesses",
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    description = models.CharField(max_length=2000, blank=True)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=32, blank=True)
    country = models.CharField(max_length=100)
    city = models.CharField(max_length=100)
    address = models.CharField(max_length=255, blank=True)
    approval_status = models.CharField(
        max_length=16,
        choices=ApprovalStatus.choices,
        default=ApprovalStatus.DRAFT,
    )
    publication_status = models.CharField(
        max_length=16,
        choices=PublicationStatus.choices,
        default=PublicationStatus.UNPUBLISHED,
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reviewed_businesses",
    )
    rejection_reason = models.CharField(max_length=1000, blank=True)
    suspended_at = models.DateTimeField(null=True, blank=True)
    suspension_reason = models.CharField(max_length=1000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=("owner",), name="business_owner_idx"),
            models.Index(
                fields=("approval_status", "publication_status"), name="business_visibility_idx"
            ),
            models.Index(fields=("slug",), name="business_slug_idx"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=~models.Q(publication_status="PUBLISHED")
                | models.Q(approval_status="APPROVED"),
                name="published_business_must_be_approved",
            ),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @classmethod
    def public_queryset(cls):
        return cls.objects.filter(
            approval_status=cls.ApprovalStatus.APPROVED,
            publication_status=cls.PublicationStatus.PUBLISHED,
        )

    @property
    def is_publicly_eligible(self):
        return (
            self.approval_status == self.ApprovalStatus.APPROVED
            and self.publication_status == self.PublicationStatus.PUBLISHED
        )
