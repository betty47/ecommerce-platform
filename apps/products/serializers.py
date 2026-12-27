from decimal import Decimal

from rest_framework import serializers

from .models import Product


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = (
            "id",
            "name",
            "slug",
            "sku",
            "short_description",
            "description",
            "brand",
            "base_price",
            "currency",
            "publication_status",
            "visibility",
            "product_type",
            "metadata",
            "seo_title",
            "seo_description",
            "published_at",
            "archived_at",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "slug",
            "publication_status",
            "published_at",
            "archived_at",
            "created_at",
            "updated_at",
        )

    def validate_name(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError("Product name is too short.")
        return value.strip()

    def validate_base_price(self, value):
        if value < Decimal("0"):
            raise serializers.ValidationError("Base price cannot be negative.")
        return value

    def validate_metadata(self, value):
        if len(str(value)) > 10000:
            raise serializers.ValidationError("Metadata is too large.")
        return value


class ProductCreateSerializer(ProductSerializer):
    class Meta(ProductSerializer.Meta):
        read_only_fields = ProductSerializer.Meta.read_only_fields + ()
