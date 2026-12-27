from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.memberships.models import BusinessMembership

from .serializers import ProfileSerializer


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(ProfileSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class AccountBusinessesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        memberships = (
            BusinessMembership.objects.filter(user=request.user)
            .exclude(status=BusinessMembership.Status.REMOVED)
            .select_related("business", "role")
            .order_by("-created_at")
        )
        return Response(
            [
                {
                    "id": str(item.business_id),
                    "name": item.business.name,
                    "slug": item.business.slug,
                    "membership_status": item.status,
                    "role": item.role.name,
                }
                for item in memberships
            ]
        )
