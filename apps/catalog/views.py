from django.core.cache import cache
from django.shortcuts import get_object_or_404
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.businesses.models import Business
from apps.categories.models import Category
from apps.products.models import Product
from apps.products.serializers import ProductSerializer


class PublicCatalogProductListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        cache_key = "catalog:public:products:v1"
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)
        products = (
            Product.objects.filter(
                publication_status=Product.PublicationStatus.PUBLISHED,
                visibility=Product.Visibility.PUBLIC,
                business__approval_status=Business.ApprovalStatus.APPROVED,
                business__publication_status=Business.PublicationStatus.PUBLISHED,
            )
            .select_related("business")
            .order_by("-published_at")[:100]
        )
        data = ProductSerializer(products, many=True).data
        cache.set(cache_key, data, timeout=60)
        return Response(data)


class PublicCatalogProductDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, product_id):
        cache_key = f"catalog:public:product:{product_id}:v1"
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)
        product = get_object_or_404(
            Product.objects.select_related("business"),
            pk=product_id,
            publication_status=Product.PublicationStatus.PUBLISHED,
            visibility=Product.Visibility.PUBLIC,
            business__approval_status=Business.ApprovalStatus.APPROVED,
            business__publication_status=Business.PublicationStatus.PUBLISHED,
        )
        data = ProductSerializer(product).data
        cache.set(cache_key, data, timeout=60)
        return Response(data)


class PublicCatalogCategoryListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        cache_key = "catalog:public:categories:v1"
        cached = cache.get(cache_key)
        if cached is not None:
            return Response(cached)
        categories = Category.objects.filter(
            publication_status=Category.PublicationStatus.PUBLISHED,
            visibility=Category.Visibility.PUBLIC,
            business__approval_status=Business.ApprovalStatus.APPROVED,
            business__publication_status=Business.PublicationStatus.PUBLISHED,
        ).values("id", "name", "slug", "parent_id", "sort_order")
        data = list(categories)
        cache.set(cache_key, data, timeout=60)
        return Response(data)


class PublicBusinessCatalogView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, business_id):
        business = get_object_or_404(
            Business,
            pk=business_id,
            approval_status=Business.ApprovalStatus.APPROVED,
            publication_status=Business.PublicationStatus.PUBLISHED,
        )
        products = Product.objects.filter(
            business=business,
            publication_status=Product.PublicationStatus.PUBLISHED,
            visibility=Product.Visibility.PUBLIC,
        ).order_by("-published_at")[:100]
        return Response(ProductSerializer(products, many=True).data)
