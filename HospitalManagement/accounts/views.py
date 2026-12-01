
from django.contrib.auth import authenticate
from django.contrib.auth.models import User, Group

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token

from .serializers import LoginSerializer, StaffRegisterSerializer


class LoginAPIView(APIView):

    permission_classes = [AllowAny]

    def post(self, request):

        serializer = LoginSerializer(data=request.data)

        if serializer.is_valid():

            username = serializer.validated_data['username']
            password = serializer.validated_data['password']

            user = authenticate(
                username=username,
                password=password
            )

            if user is not None:

                token, created = Token.objects.get_or_create(
                    user=user
                )

                role = get_user_role(user)

                return Response({
                    "message": "Login successful",
                    "token": token.key,
                    "username": user.username,
                    "role": role
                })

            return Response({
                "error": "Invalid username or password"
            }, status=status.HTTP_401_UNAUTHORIZED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class StaffRegisterAPIView(APIView):

    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAdminUser]

    def post(self, request):

        serializer = StaffRegisterSerializer(data=request.data)

        if serializer.is_valid():

            username = serializer.validated_data['username']
            email = serializer.validated_data['email']
            password = serializer.validated_data['password']
            role = serializer.validated_data['role']

            user = User.objects.create_user(
                username=username,
                email=email,
                password=password
            )

            group, created = Group.objects.get_or_create(
                name=role
            )

            user.groups.add(group)

            return Response({
                "message": "Staff account created successfully",
                "username": user.username,
                "email": user.email,
                "role": role
            }, status=status.HTTP_201_CREATED)

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


# ----------------------------------------------------------------------
# Phase 1 additions: logout / token refresh / me  (login code upar waisa hi hai)
# ----------------------------------------------------------------------
from rest_framework.permissions import IsAuthenticated


def get_user_role(user):
    """Admin = superuser. Doctor = group 'Doctor'. Baqi = pehla group ya 'User'."""
    if user.is_superuser:
        return "Admin"
    names = list(user.groups.values_list("name", flat=True))
    if "Doctor" in names:
        return "Doctor"
    return names[0] if names else "User"


class LogoutAPIView(APIView):
    """POST /api/auth/logout/  -> current token delete (revoke)"""

    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.auth.delete()
        return Response({"message": "Logged out successfully. Token revoked."})


class RefreshTokenAPIView(APIView):
    """POST /api/auth/refresh/  -> purana token delete, naya token do"""

    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        request.auth.delete()
        token = Token.objects.create(user=request.user)
        return Response({"message": "Token refreshed", "token": token.key})


class MeAPIView(APIView):
    """GET /api/auth/me/  -> logged-in user ki info"""

    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        u = request.user
        return Response({
            "id": u.id, "username": u.username, "email": u.email,
            "first_name": u.first_name, "last_name": u.last_name,
            "role": get_user_role(u),
        })
