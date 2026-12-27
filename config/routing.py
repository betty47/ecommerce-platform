from django.urls import re_path

from apps.notifications.consumers import NotificationConsumer
from common.health.consumers import HealthConsumer

websocket_urlpatterns = [
    re_path(r"^ws/health/$", HealthConsumer.as_asgi()),
    re_path(r"^ws/notifications/$", NotificationConsumer.as_asgi()),
]
