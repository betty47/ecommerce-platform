from django.contrib import admin

from .models import Business
from .services import transition_business


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "slug",
        "owner",
        "approval_status",
        "publication_status",
        "created_at",
    )
    list_filter = ("approval_status", "publication_status", "country")
    search_fields = ("name", "slug", "contact_email", "owner__email")
    readonly_fields = (
        "id",
        "slug",
        "submitted_at",
        "reviewed_at",
        "reviewed_by",
        "rejection_reason",
        "suspended_at",
        "suspension_reason",
        "created_at",
        "updated_at",
    )
    actions = ("approve_selected", "reject_selected")

    @admin.action(description="Approve selected pending businesses")
    def approve_selected(self, request, queryset):
        for business in queryset.filter(approval_status=Business.ApprovalStatus.PENDING):
            transition_business(
                reviewer=request.user,
                business=business,
                target_status="approve",
                request=request,
            )

    @admin.action(description="Reject selected pending businesses")
    def reject_selected(self, request, queryset):
        for business in queryset.filter(approval_status=Business.ApprovalStatus.PENDING):
            transition_business(
                reviewer=request.user,
                business=business,
                target_status="reject",
                reason="Rejected from Django Admin",
                request=request,
            )
