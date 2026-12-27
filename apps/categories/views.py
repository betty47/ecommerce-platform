from django.shortcuts import get_object_or_404
from django.utils.text import slugify
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business

from .models import Category
from .serializers import CategorySerializer


class CategoryListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "category.view"):
            raise PermissionDenied("Not authorized to view categories.")
        return Response(
            CategorySerializer(Category.objects.filter(business=business), many=True).data
        )

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "category.create"):
            raise PermissionDenied("Not authorized to create categories.")
        serializer = CategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        parent = serializer.validated_data.get("parent")
        if parent and parent.business_id != business.id:
            raise ValidationError({"parent": "Category parent must belong to this business."})
        base_slug = slugify(serializer.validated_data["name"])
        candidate = base_slug
        suffix = 2
        while Category.objects.filter(business=business, slug=candidate).exists():
            candidate = f"{base_slug}-{suffix}"
            suffix += 1
        category = Category.objects.create(
            business=business, slug=candidate, **serializer.validated_data
        )
        return Response(CategorySerializer(category).data, status=201)


class CategoryDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, business_id, category_id):
        business = get_object_or_404(Business, pk=business_id)
        category = get_object_or_404(Category, pk=category_id, business=business)
        if not has_business_permission(request.user, business, "category.update"):
            raise PermissionDenied("Not authorized to update categories.")
        serializer = CategorySerializer(category, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        parent = serializer.validated_data.get("parent")
        if parent and (parent.pk == category.pk or parent.business_id != business.id):
            raise ValidationError({"parent": "Invalid category parent."})
        if parent:
            current = parent
            depth = 0
            while current.parent_id:
                depth += 1
                if depth >= 8:
                    raise ValidationError({"parent": "Maximum category depth is 8."})
                current = current.parent
                if current.pk == category.pk:
                    raise ValidationError(
                        {"parent": "Circular category relationships are not allowed."}
                    )
        serializer.save()
        return Response(CategorySerializer(category).data)

    def delete(self, request, business_id, category_id):
        business = get_object_or_404(Business, pk=business_id)
        category = get_object_or_404(Category, pk=category_id, business=business)
        if not has_business_permission(request.user, business, "category.delete"):
            raise PermissionDenied("Not authorized to delete categories.")
        if category.children.exists() or category.product_links.exists():
            raise ValidationError(
                {"detail": "Categories with children or products cannot be deleted."}
            )
        category.delete()
        return Response(status=204)


class CategoryTreeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "category.view"):
            raise PermissionDenied("Not authorized to view categories.")
        categories = Category.objects.filter(business=business).values(
            "id", "name", "slug", "parent_id", "sort_order"
        )
        return Response(list(categories))
