from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from accounts.models import UserProfile
from accounts.serializers import RegisterSerializer, UserSerializer, ConsentSerializer
from notifications.utils import notify_family


class RegisterAPIView(generics.CreateAPIView):
    """POST /api/v1/accounts/register/ - public endpoint."""
    permission_classes = [permissions.AllowAny]
    throttle_classes = [AnonRateThrottle]
    serializer_class = RegisterSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


class MeAPIView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/v1/accounts/me/ - the authenticated user's own profile."""
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = UserSerializer

    def get_object(self):
        return self.request.user


class ConsentAPIView(APIView):
    """
    POST /api/v1/accounts/consent/  {"consent": true|false}

    The single choke-point that toggles GPS-sharing consent. All location
    write endpoints check UserProfile.location_consent before persisting
    anything, so this endpoint is the authoritative on/off switch.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ConsentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        profile: UserProfile = request.user.profile
        consent = serializer.validated_data['consent']

        if consent and not profile.location_consent:
            profile.grant_location_consent()
            notify_family(request.user, 'location_enabled',
                           f'{request.user.get_full_name() or request.user.username} enabled location sharing.')
        elif not consent and profile.location_consent:
            profile.revoke_location_consent()
            notify_family(request.user, 'location_disabled',
                           f'{request.user.get_full_name() or request.user.username} disabled location sharing.')

        return Response({
            'location_consent': profile.location_consent,
            'location_consent_given_at': profile.location_consent_given_at,
            'location_consent_revoked_at': profile.location_consent_revoked_at,
        })
