from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.authorization.services import has_business_permission
from apps.businesses.models import Business
from apps.idempotency.services import complete_idempotency_record, get_or_create_idempotency_record

from .models import Product
from .serializers import ProductCreateSerializer, ProductSerializer
from .services import create_product, set_product_publication, update_product


class BusinessProductListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get_business(self, business_id, request):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "product.view"):
            raise PermissionDenied("Not authorized to view products.")
        return business

    def get(self, request, business_id):
        business = self.get_business(business_id, request)
        queryset = (
            Product.objects.filter(business=business)
            .select_related(
                "created_by",
                "updated_by",
            )
            .order_by("-created_at")
        )
        status_filter = request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(publication_status=status_filter)
        return Response(ProductSerializer(queryset[:100], many=True).data)

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        key = request.headers.get("Idempotency-Key")
        record = (
            get_or_create_idempotency_record(
                request=request,
                business=business,
                key=key,
                payload=request.data,
            )
            if key
            else None
        )
        if record and record.status == "COMPLETED":
            return Response(record.response_body, status=record.response_status)
        serializer = ProductCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        category_ids = request.data.get("category_ids", [])
        product = create_product(
            business=business,
            user=request.user,
            data=serializer.validated_data,
            category_ids=category_ids,
            request=request,
        )
        body = ProductSerializer(product).data
        complete_idempotency_record(record, 201, body)
        return Response(body, status=201)


class BusinessProductDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get_product(self, business_id, product_id, request):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        if not has_business_permission(request.user, business, "product.view"):
            raise PermissionDenied("Not authorized to view products.")
        return business, product

    def get(self, request, business_id, product_id):
        _, product = self.get_product(business_id, product_id, request)
        return Response(ProductSerializer(product).data)

    def patch(self, request, business_id, product_id):
        business, product = self.get_product(business_id, product_id, request)
        serializer = ProductSerializer(product, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        category_ids = request.data.get("category_ids")
        product = update_product(
            business=business,
            user=request.user,
            product=product,
            data=serializer.validated_data,
            category_ids=category_ids,
            request=request,
        )
        return Response(ProductSerializer(product).data)

    def delete(self, request, business_id, product_id):
        business, product = self.get_product(business_id, product_id, request)
        if not has_business_permission(request.user, business, "product.delete"):
            raise PermissionDenied("Not authorized to archive products.")
        set_product_publication(
            business=business,
            user=request.user,
            product=product,
            action="archive",
            request=request,
        )
        return Response(status=204)


class ProductPublicationView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id, product_id, action):
        business = get_object_or_404(Business, pk=business_id)
        product = get_object_or_404(Product, pk=product_id, business=business)
        set_product_publication(
            business=business,
            user=request.user,
            product=product,
            action=action,
            request=request,
        )
        return Response(ProductSerializer(product).data)


class BulkProductCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "product.create"):
            raise PermissionDenied("Not authorized to create products.")
        items = request.data if isinstance(request.data, list) else request.data.get("items")
        if not isinstance(items, list):
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"items": "A list of products is required."})
        if len(items) > 100:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"items": "Maximum batch size is 100."})
        key = request.headers.get("Idempotency-Key")
        record = (
            get_or_create_idempotency_record(
                request=request,
                business=business,
                key=key,
                payload=request.data,
            )
            if key
            else None
        )
        if record and record.status == "COMPLETED":
            return Response(record.response_body, status=record.response_status)
        created = []
        from django.db import transaction

        with transaction.atomic():
            for item in items:
                serializer = ProductCreateSerializer(data=item)
                serializer.is_valid(raise_exception=True)
                created.append(
                    create_product(
                        business=business,
                        user=request.user,
                        data=serializer.validated_data,
                        category_ids=item.get("category_ids", []),
                        request=request,
                    )
                )
        body = ProductSerializer(created, many=True).data
        complete_idempotency_record(record, 201, body)
        return Response(body, status=201)


class BulkProductUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, business_id):
        business = get_object_or_404(Business, pk=business_id)
        if not has_business_permission(request.user, business, "product.update"):
            raise PermissionDenied("Not authorized to update products.")
        key = request.headers.get("Idempotency-Key")
        record = (
            get_or_create_idempotency_record(
                request=request,
                business=business,
                key=key,
                payload=request.data,
            )
            if key
            else None
        )
        if record and record.status == "COMPLETED":
            return Response(record.response_body, status=record.response_status)
        items = request.data if isinstance(request.data, list) else request.data.get("items")
        if not isinstance(items, list):
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"items": "A list of product updates is required."})
        if len(items) > 100:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"items": "Maximum batch size is 100."})
        updated = []
        from django.db import transaction

        with transaction.atomic():
            for item in items:
                product_id = item.get("id")
                product = get_object_or_404(Product, pk=product_id, business=business)
                payload = {key: value for key, value in item.items() if key != "id"}
                serializer = ProductSerializer(product, data=payload, partial=True)
                serializer.is_valid(raise_exception=True)
                updated.append(
                    update_product(
                        business=business,
                        user=request.user,
                        product=product,
                        data=serializer.validated_data,
                        category_ids=payload.get("category_ids"),
                        request=request,
                    )
                )
        body = ProductSerializer(updated, many=True).data
        complete_idempotency_record(record, 200, body)
        return Response(body)
