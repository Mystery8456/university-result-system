import logging
from django.conf import settings
from django.contrib.auth import authenticate
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework import status, generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import CustomUser
from .serializers import UserSerializer, ProfileSerializer, RoleUpdateSerializer
from .permissions import IsAdmin, IsAdminOrSelf
import sys
from django.http import Http404
from rest_framework.generics import DestroyAPIView

class UserDeleteView(DestroyAPIView):
    queryset = CustomUser.objects.all()
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    lookup_field = 'id'

class RegisterView(generics.CreateAPIView):
    queryset = CustomUser.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role != 'Admin':
            request.data['role'] = 'Student'
        return super().create(request, *args, **kwargs)

class ProfileView(generics.RetrieveAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

class UserListView(generics.ListAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    queryset = CustomUser.objects.all()

class UserRoleUpdateView(generics.UpdateAPIView):
    queryset = CustomUser.objects.all()
    serializer_class = RoleUpdateSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]
    lookup_field = 'id'
    http_method_names = ['patch']

@method_decorator(csrf_exempt, name='dispatch')
class InternalValidateView(APIView):
    permission_classes = []

    def post(self, request):
        sys.stderr.write(f"=== InternalValidateView called ===\n")
        sys.stderr.write(f"Headers: {dict(request.headers)}\n")
        sys.stderr.write(f"Data: {request.data}\n")
        secret = request.headers.get('X-Internal-Secret')
        sys.stderr.write(f"Secret from header: {secret}\n")
        sys.stderr.write(f"Settings.INTERNAL_SECRET: {settings.INTERNAL_SECRET}\n")
        if secret != settings.INTERNAL_SECRET:
            return Response({'error': 'Unauthorized'}, status=status.HTTP_403_FORBIDDEN)

        username = request.data.get('username')
        password = request.data.get('password')
        sys.stderr.write(f"Username: {username}, Password: {password}\n")
        if not username or not password:
            return Response({'error': 'Missing credentials'}, status=status.HTTP_400_BAD_REQUEST)

        user = authenticate(username=username, password=password)
        if user is None:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

        return Response({
            'user_id': user.id,
            'role': user.role,
            'email': user.email,
            'username': user.username
        }, status=status.HTTP_200_OK)
