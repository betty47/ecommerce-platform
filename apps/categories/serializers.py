from rest_framework import serializers

from .models import Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = (
            "id",
            "name",
            "slug",
            "parent",
            "description",
            "publication_status",
            "visibility",
            "sort_order",
            "seo_title",
            "seo_description",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "slug", "created_at", "updated_at")

    def validate_name(self, value):
        if len(value.strip()) < 2:
            raise serializers.ValidationError("Category name is too short.")
        return value.strip()
