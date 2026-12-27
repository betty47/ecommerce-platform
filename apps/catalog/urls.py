from django.urls import path

from .views import (
    PublicBusinessCatalogView,
    PublicCatalogCategoryListView,
    PublicCatalogProductDetailView,
    PublicCatalogProductListView,
)

urlpatterns = [
    path("products/", PublicCatalogProductListView.as_view()),
    path("products/<uuid:product_id>/", PublicCatalogProductDetailView.as_view()),
    path("categories/", PublicCatalogCategoryListView.as_view()),
    path("businesses/<uuid:business_id>/products/", PublicBusinessCatalogView.as_view()),
]
