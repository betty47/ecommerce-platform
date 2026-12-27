from django.core.cache import cache

from apps.memberships.models import BusinessMembership


def invalidate_business_permissions(user_id, business_id):
    cache.delete(f"biz-permissions:{business_id}:{user_id}")


def has_business_permission(user, business, permission_code):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if not business:
        return False
    cache_key = f"biz-permissions:{business.id}:{user.id}"
    permissions = cache.get(cache_key)
    if permissions is None:
        membership = (
            BusinessMembership.objects.filter(
                user=user,
                business=business,
                status=BusinessMembership.Status.ACTIVE,
            )
            .select_related("role")
            .prefetch_related("role__permissions")
            .first()
        )
        if membership is None:
            permissions = set()
        else:
            permissions = set(membership.role.permissions.values_list("code", flat=True))
        cache.set(cache_key, permissions, timeout=60)
    return permission_code in permissions


def has_platform_permission(user, permission_code):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return user.platform_roles.filter(permissions__code=permission_code).exists()
