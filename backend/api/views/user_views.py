from rest_framework import viewsets, permissions, status, generics
from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from ..serializers.user_serializers import (
    UserSerializer, UserDetailSerializer, UserRegisterSerializer,
    UserUpdateSerializer, UserAdminCreateSerializer
)

User = get_user_model()


from ..permissions import IsCampusAdmin as IsAdminUserType, IsDeveloper, is_campus_admin as is_admin


class IsUserOrAdmin(permissions.BasePermission):
    """
    Custom permission to only allow users to view or edit their own profile,
    or admins to view or edit any profile.

    This used to allow every SAFE method unconditionally, which meant any
    authenticated user could read any other user's profile.
    """
    def has_object_permission(self, request, view, obj):
        return obj == request.user or is_admin(request.user)


class RegisterView(generics.CreateAPIView):
    """
    API view for registering new users
    """
    queryset = User.objects.all()
    serializer_class = UserRegisterSerializer
    permission_classes = [permissions.AllowAny]


class LogoutView(APIView):
    """
    Blacklists the supplied refresh token so it can no longer be exchanged.

    Without this the client could only forget its tokens locally; a stolen
    refresh token stayed valid for its full lifetime.
    """
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get('refresh')
        if not refresh_token:
            return Response({"detail": "A refresh token is required."},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError:
            return Response({"detail": "Token is invalid or already blacklisted."},
                            status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_204_NO_CONTENT)


class UserViewSet(viewsets.ModelViewSet):
    """
    API endpoint for users
    """
    queryset = User.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsUserOrAdmin]
    
    def get_serializer_class(self):
        if self.action == 'retrieve' or self.action == 'me':
            return UserDetailSerializer
        elif self.action == 'create':
            return UserAdminCreateSerializer
        elif self.action in ('update', 'partial_update', 'update_me'):
            return UserUpdateSerializer
        return UserSerializer

    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        """
        if self.action == 'list':
            # Maintainers need the user list to pick students for bulk
            # enrolment and room allocation.
            permission_classes = [permissions.IsAuthenticated, IsAdminUserType]
        elif self.action in ('create', 'destroy'):
            # Accounts and roles belong to developers: a maintainer operates on
            # the people who already exist but does not add or remove them.
            permission_classes = [permissions.IsAuthenticated, IsDeveloper]
        elif self.action in ('me', 'update_me'):
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = [permissions.IsAuthenticated, IsUserOrAdmin]
        return [permission() for permission in permission_classes]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserDetailSerializer(user).data, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """
        Returns the current user's profile
        """
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['put', 'patch'])
    def update_me(self, request):
        """
        Updates the current user's profile
        """
        user = request.user
        serializer = UserUpdateSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(UserDetailSerializer(user).data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)