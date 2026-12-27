from django.urls import path

from .views import CouponValidateView, PricingQuoteView

urlpatterns = [
    path("quote/", PricingQuoteView.as_view()),
]
