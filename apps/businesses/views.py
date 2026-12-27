from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.audit_logs.services import create_audit_log
from apps.authorization.models import Permission, Role
from apps.authorization.services import has_business_permission, invalidate_business_permissions
from apps.memberships.models import BusinessMembership

from .models import Business
from .serializers import (
    BusinessCreateSerializer,
    BusinessSerializer,
    RoleSerializer,
)
from .services import register_business, set_publication, submit_business


class BusinessListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        businesses = (
            Business.objects.filter(
                memberships__user=request.user,
                memberships__status=BusinessMembership.Status.ACTIVE,
            )
            .distinct()
            .order_by("-created_at")
        )
        return Response(BusinessSerializer(businesses, many=True).data)

    def post(self, request):
        serializer = BusinessCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        business = register_business(
            user=request.user, data=serializer.validated_data, request=request
        )
        return Response(BusinessSerializer(business).data, status=201)


class BusinessSubmitView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "business.update"):
            raise PermissionDenied("Not authorized to submit this business.")
        submit_business(user=request.user, business=business, request=request)
        return Response(BusinessSerializer(business).data)


class BusinessPublishView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        set_publication(user=request.user, business=business, publish=True, request=request)
        return Response(BusinessSerializer(business).data)


class BusinessUnpublishView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        set_publication(user=request.user, business=business, publish=False, request=request)
        return Response(BusinessSerializer(business).data)


class BusinessRoleListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "role.view"):
            raise PermissionDenied("Not authorized to view roles.")
        roles = Role.objects.filter(business=business).prefetch_related("permissions")
        return Response(RoleSerializer(roles, many=True).data)

    @transaction.atomic
    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "role.create"):
            raise PermissionDenied("Not authorized to create roles.")
        serializer = RoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        name = serializer.validated_data["name"]
        if Role.objects.filter(business=business, name__iexact=name).exists():
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"name": "A role with this name already exists."})
        role = Role.objects.create(
            business=business,
            name=name,
            description=serializer.validated_data.get("description", ""),
            is_system=False,
        )
        create_audit_log(
            actor=request.user,
            business=business,
            action="role.created",
            target=role,
            new={"name": role.name},
            request=request,
        )
        return Response(RoleSerializer(role).data, status=201)


class BusinessRoleDetailView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def patch(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system:
            raise PermissionDenied("System roles cannot be modified.")
        if not has_business_permission(request.user, business, "role.update"):
            raise PermissionDenied("Not authorized to update roles.")
        serializer = RoleSerializer(role, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        previous = {"name": role.name, "description": role.description}
        serializer.save()
        invalidate_business_permissions(request.user.id, business.id)
        create_audit_log(
            actor=request.user,
            business=business,
            action="role.updated",
            target=role,
            previous=previous,
            new={"name": role.name, "description": role.description},
            request=request,
        )
        return Response(RoleSerializer(role).data)

    @transaction.atomic
    def delete(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system:
            raise PermissionDenied("System roles cannot be deleted.")
        if role.memberships.exists():
            raise PermissionDenied("Roles assigned to members cannot be deleted.")
        if not has_business_permission(request.user, business, "role.delete"):
            raise PermissionDenied("Not authorized to delete roles.")
        create_audit_log(
            actor=request.user,
            business=business,
            action="role.deleted",
            target=role,
            previous={"name": role.name},
            request=request,
        )
        role.delete()
        return Response(status=204)


class BusinessRolePermissionView(APIView):
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def post(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system:
            raise PermissionDenied("System role permissions cannot be changed.")
        if not has_business_permission(request.user, business, "role.update"):
            raise PermissionDenied("Not authorized to change role permissions.")
        codes = request.data.get("permission_codes", [])
        if not isinstance(codes, list):
            raise PermissionDenied("permission_codes must be a list.")
        permissions = Permission.objects.filter(code__in=codes)
        invalid = set(codes) - set(permissions.values_list("code", flat=True))
        if invalid:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"permission_codes": "Unknown permission code."})
        unauthorized = []
        for permission in permissions:
            if permission.is_platform_permission:
                unauthorized.append(permission.code)
            elif not has_business_permission(request.user, business, permission.code):
                unauthorized.append(permission.code)
        if unauthorized:
            raise PermissionDenied("Cannot delegate permissions you do not hold.")
        role.permissions.add(*permissions)
        invalidate_business_permissions(request.user.id, business.id)
        create_audit_log(
            actor=request.user,
            business=business,
            action="role.permissions.assigned",
            target=role,
            new={"permission_codes": sorted(codes)},
            request=request,
        )
        return Response(RoleSerializer(role).data)

    @transaction.atomic
    def delete(self, request, business_id, role_id):
        business = get_object_or_404(Business, pk=business_id)
        role = get_object_or_404(Role, pk=role_id, business=business)
        if role.is_system:
            raise PermissionDenied("System role permissions cannot be changed.")
        if not has_business_permission(request.user, business, "role.update"):
            raise PermissionDenied("Not authorized to change role permissions.")
        codes = request.data.get("permission_codes", [])
        if not isinstance(codes, list):
            raise PermissionDenied("permission_codes must be a list.")
        permissions = Permission.objects.filter(code__in=codes, is_platform_permission=False)
        role.permissions.remove(*permissions)
        invalidate_business_permissions(request.user.id, business.id)
        create_audit_log(
            actor=request.user,
            business=business,
            action="role.permissions.removed",
            target=role,
            previous={"permission_codes": sorted(codes)},
            request=request,
        )
        return Response(RoleSerializer(role).data)
