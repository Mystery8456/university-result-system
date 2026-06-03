# PowerShell script to generate the complete project (run as: .\build.ps1)

# Ensure inside the desired root folder (manually create if needed)
# New-Item -ItemType Directory -Force university-result-system
# cd university-result-system

# Helper: create directory if not exists, then write file
function Create-File {
    param($Path, $Content)
    $dir = Split-Path $Path -Parent
    if ($dir -and -not (Test-Path $dir)) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
    }
    Set-Content -Path $Path -Value $Content -Encoding UTF8
}

# ==================== NGINX ====================
Create-File "nginx/Dockerfile" @'
FROM nginx:alpine
COPY nginx.conf /etc/nginx/nginx.conf
'@

Create-File "nginx/nginx.conf" @'
worker_processes 1;
events { worker_connections 1024; }

http {
    upstream auth_upstream { server auth_service:8000; }
    upstream user_upstream { server user_management:8000; }
    upstream result_upstream { server result_management:8000; }
    upstream notify_upstream { server notification:8000; }

    server {
        listen 80;

        location /api/login/ {
            proxy_pass http://auth_upstream;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
        location /api/token/refresh/ {
            proxy_pass http://auth_upstream;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
        location /api/register/ {
            proxy_pass http://user_upstream;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
        location /api/profile/ {
            proxy_pass http://user_upstream;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
        location /api/users/ {
            proxy_pass http://user_upstream;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
        location /api/results/ {
            proxy_pass http://result_upstream;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
        location /api/notify/ {
            proxy_pass http://notify_upstream;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
        }
    }
}
'@

# ==================== AUTH SERVICE ====================
Create-File "auth_service/Dockerfile" @'
FROM python:3.10-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["gunicorn", "auth_project.wsgi:application", "--bind", "0.0.0.0:8000"]
'@

Create-File "auth_service/requirements.txt" @'
django>=4.2,<5.0
djangorestframework>=3.14,<4.0
djangorestframework-simplejwt>=5.3
requests>=2.31
gunicorn>=20.1
'@

Create-File "auth_service/manage.py" @'
#!/usr/bin/env python
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "auth_project.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
'@

Create-File "auth_service/auth_project/__init__.py" ""

Create-File "auth_service/auth_project/settings.py" @'
import os
from datetime import timedelta

SECRET_KEY = os.environ.get("JWT_SECRET", "very-secret-key-change-in-production")
DEBUG = False
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    'django.contrib.contenttypes',
    'rest_framework',
    'rest_framework_simplejwt',
    'auth_app',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.common.CommonMiddleware',
]

ROOT_URLCONF = 'auth_project.urls'
WSGI_APPLICATION = 'auth_project.wsgi.application'

DATABASES = {}

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': False,
    'BLACKLIST_AFTER_ROTATION': False,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

USER_MANAGEMENT_URL = os.environ.get("USER_MANAGEMENT_URL", "http://user_management:8000")
INTERNAL_SECRET = os.environ.get("INTERNAL_SECRET", "internal-secret-key")
'@

Create-File "auth_service/auth_project/urls.py" @'
from django.urls import path, include

urlpatterns = [
    path('api/', include('auth_app.urls')),
]
'@

Create-File "auth_service/auth_project/wsgi.py" @'
import os
from django.core.wsgi import get_wsgi_application
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'auth_project.settings')
application = get_wsgi_application()
'@

Create-File "auth_service/auth_app/__init__.py" ""

Create-File "auth_service/auth_app/serializers.py" @'
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework import serializers

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user_data):
        token = super().get_token(user_data)
        token['user_id'] = user_data['user_id']
        token['role'] = user_data['role']
        token['email'] = user_data['email']
        return token
'@

Create-File "auth_service/auth_app/views.py" @'
import requests
from django.conf import settings
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenRefreshView
from .serializers import CustomTokenObtainPairSerializer

class LoginView(APIView):
    permission_classes = []

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        if not username or not password:
            return Response({"error": "Username and password required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            resp = requests.post(
                f"{settings.USER_MANAGEMENT_URL}/internal/validate/",
                json={"username": username, "password": password},
                headers={"X-Internal-Secret": settings.INTERNAL_SECRET},
                timeout=5
            )
        except requests.exceptions.RequestException:
            return Response({"error": "Internal server error."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        if resp.status_code != 200:
            return Response({"error": "Invalid credentials."}, status=status.HTTP_401_UNAUTHORIZED)

        user_data = resp.json()
        serializer = CustomTokenObtainPairSerializer()
        token = serializer.get_token(user_data)
        return Response({
            "access": str(token.access_token),
            "refresh": str(token)
        }, status=status.HTTP_200_OK)

class CustomTokenRefreshView(TokenRefreshView):
    permission_classes = []
'@

Create-File "auth_service/auth_app/urls.py" @'
from django.urls import path
from .views import LoginView, CustomTokenRefreshView

urlpatterns = [
    path('login/', LoginView.as_view(), name='login'),
    path('token/refresh/', CustomTokenRefreshView.as_view(), name='token_refresh'),
]
'@

# ==================== USER MANAGEMENT SERVICE ====================
Create-File "user_management_service/Dockerfile" @'
FROM python:3.10-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["gunicorn", "user_management.wsgi:application", "--bind", "0.0.0.0:8000"]
'@

Create-File "user_management_service/requirements.txt" @'
django>=4.2,<5.0
djangorestframework>=3.14,<4.0
djangorestframework-simplejwt>=5.3
psycopg2-binary>=2.9
gunicorn>=20.1
'@

Create-File "user_management_service/manage.py" @'
#!/usr/bin/env python
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "user_management.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
'@

Create-File "user_management_service/user_management/__init__.py" ""

Create-File "user_management_service/user_management/settings.py" @'
import os
from datetime import timedelta

SECRET_KEY = os.environ.get("JWT_SECRET", "very-secret-key-change-in-production")
DEBUG = False
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    'django.contrib.contenttypes',
    'django.contrib.auth',
    'rest_framework',
    'users',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.common.CommonMiddleware',
]

ROOT_URLCONF = 'user_management.urls'
WSGI_APPLICATION = 'user_management.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB', 'user_db'),
        'USER': os.environ.get('POSTGRES_USER', 'postgres'),
        'PASSWORD': os.environ.get('POSTGRES_PASSWORD', 'postgres'),
        'HOST': os.environ.get('POSTGRES_HOST', 'user_db'),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
    }
}

AUTH_USER_MODEL = 'users.CustomUser'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
}

INTERNAL_SECRET = os.environ.get("INTERNAL_SECRET", "internal-secret-key")
'@

Create-File "user_management_service/user_management/urls.py" @'
from django.urls import path, include

urlpatterns = [
    path('api/', include('users.urls')),
]
'@

Create-File "user_management_service/user_management/wsgi.py" @'
import os
from django.core.wsgi import get_wsgi_application
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'user_management.settings')
application = get_wsgi_application()
'@

Create-File "user_management_service/users/__init__.py" ""

Create-File "user_management_service/users/models.py" @'
from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    ROLE_CHOICES = (
        ('Student', 'Student'),
        ('Lecturer', 'Lecturer'),
        ('Admin', 'Admin'),
    )
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='Student')

    def __str__(self):
        return self.username
'@

Create-File "user_management_service/users/serializers.py" @'
from rest_framework import serializers
from .models import CustomUser

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'email', 'role', 'password')

    def create(self, validated_data):
        password = validated_data.pop('password')
        user = CustomUser(**validated_data)
        user.set_password(password)
        user.save()
        return user

class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'email', 'role')
        read_only_fields = fields

class RoleUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ('role',)
'@

Create-File "user_management_service/users/permissions.py" @'
from rest_framework.permissions import BasePermission

class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'Admin'

class IsAdminOrSelf(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.user.role == 'Admin' or obj == request.user
'@

Create-File "user_management_service/users/views.py" @'
from django.conf import settings
from django.contrib.auth import authenticate
from rest_framework import status, viewsets, generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import CustomUser
from .serializers import UserSerializer, ProfileSerializer, RoleUpdateSerializer
from .permissions import IsAdmin, IsAdminOrSelf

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

class InternalValidateView(APIView):
    permission_classes = []

    def post(self, request):
        secret = request.headers.get('X-Internal-Secret')
        if secret != settings.INTERNAL_SECRET:
            return Response({"error": "Unauthorized"}, status=status.HTTP_403_FORBIDDEN)

        username = request.data.get('username')
        password = request.data.get('password')
        if not username or not password:
            return Response({"error": "Missing credentials"}, status=status.HTTP_400_BAD_REQUEST)

        user = authenticate(username=username, password=password)
        if user is None:
            return Response({"error": "Invalid credentials"}, status=status.HTTP_401_UNAUTHORIZED)

        return Response({
            "user_id": user.id,
            "role": user.role,
            "email": user.email,
            "username": user.username
        }, status=status.HTTP_200_OK)
'@

Create-File "user_management_service/users/urls.py" @'
from django.urls import path
from .views import (
    RegisterView, ProfileView, UserListView, UserRoleUpdateView, InternalValidateView
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('users/', UserListView.as_view(), name='user-list'),
    path('users/<int:id>/role/', UserRoleUpdateView.as_view(), name='user-role-update'),
    path('internal/validate/', InternalValidateView.as_view(), name='internal-validate'),
]
'@

# ==================== RESULT MANAGEMENT SERVICE ====================
Create-File "result_management_service/Dockerfile" @'
FROM python:3.10-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["gunicorn", "result_management.wsgi:application", "--bind", "0.0.0.0:8000"]
'@

Create-File "result_management_service/requirements.txt" @'
django>=4.2,<5.0
djangorestframework>=3.14,<4.0
pyjwt>=2.8
psycopg2-binary>=2.9
gunicorn>=20.1
'@

Create-File "result_management_service/manage.py" @'
#!/usr/bin/env python
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "result_management.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
'@

Create-File "result_management_service/result_management/__init__.py" ""

Create-File "result_management_service/result_management/settings.py" @'
import os
from datetime import timedelta

SECRET_KEY = os.environ.get("JWT_SECRET", "very-secret-key-change-in-production")
DEBUG = False
ALLOWED_HOSTS = ["*"]

INSTALLED_APPS = [
    'django.contrib.contenttypes',
    'rest_framework',
    'results',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.common.CommonMiddleware',
]

ROOT_URLCONF = 'result_management.urls'
WSGI_APPLICATION = 'result_management.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB', 'result_db'),
        'USER': os.environ.get('POSTGRES_USER', 'postgres'),
        'PASSWORD': os.environ.get('POSTGRES_PASSWORD', 'postgres'),
        'HOST': os.environ.get('POSTGRES_HOST', 'result_db'),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
    }
}

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'results.auth.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}

JWT_SECRET = SECRET_KEY
JWT_ALGORITHM = 'HS256'
'@

Create-File "result_management_service/result_management/urls.py" @'
from django.urls import path, include

urlpatterns = [
    path('api/', include('results.urls')),
]
'@

Create-File "result_management_service/result_management/wsgi.py" @'
import os
from django.core.wsgi import get_wsgi_application
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'result_management.settings')
application = get_wsgi_application()
'@

Create-File "result_management_service/results/__init__.py" ""

Create-File "result_management_service/results/models.py" @'
from django.db import models

class Result(models.Model):
    student_id = models.IntegerField()
    student_name = models.CharField(max_length=100)
    subject = models.CharField(max_length=100)
    marks = models.FloatField()
    uploaded_by = models.IntegerField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.student_name} - {self.subject} - {self.marks}"
'@

Create-File "result_management_service/results/serializers.py" @'
from rest_framework import serializers
from .models import Result

class ResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = Result
        fields = ['id', 'student_id', 'student_name', 'subject', 'marks', 'uploaded_by', 'created_at', 'updated_at']
        read_only_fields = ['uploaded_by']

class ResultCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Result
        fields = ['student_id', 'student_name', 'subject', 'marks']
'@

Create-File "result_management_service/results/permissions.py" @'
from rest_framework.permissions import BasePermission

class IsLecturerOrAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.role in ('Lecturer', 'Admin')

class IsOwnerOrLecturerOrAdmin(BasePermission):
    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == 'Admin':
            return True
        if user.role == 'Lecturer':
            return obj.uploaded_by == user.user_id
        if user.role == 'Student':
            return obj.student_id == user.user_id
        return False
'@

Create-File "result_management_service/results/auth.py" @'
import jwt
from django.conf import settings
from rest_framework import authentication, exceptions

class TokenUser:
    def __init__(self, payload):
        self.user_id = payload.get('user_id')
        self.role = payload.get('role')
        self.email = payload.get('email')
        self.is_authenticated = True

    def __str__(self):
        return f"TokenUser(id={self.user_id}, role={self.role})"

class JWTAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.META.get('HTTP_AUTHORIZATION', '')
        if not auth_header.startswith('Bearer '):
            return None
        token = auth_header.split(' ')[1]

        try:
            payload = jwt.decode(
                token,
                settings.JWT_SECRET,
                algorithms=[settings.JWT_ALGORITHM]
            )
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed('Token expired.')
        except jwt.InvalidTokenError:
            raise exceptions.AuthenticationFailed('Invalid token.')

        user = TokenUser(payload)
        return (user, token)
'@

Create-File "result_management_service/results/views.py" @'
from rest_framework import viewsets, status
from rest_framework.response import Response
from .models import Result
from .serializers import ResultSerializer, ResultCreateSerializer
from .permissions import IsLecturerOrAdmin, IsOwnerOrLecturerOrAdmin

class ResultViewSet(viewsets.ModelViewSet):
    queryset = Result.objects.all()
    serializer_class = ResultSerializer

    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [IsLecturerOrAdmin]
        elif self.action in ['update', 'partial_update', 'destroy']:
            permission_classes = [IsLecturerOrAdmin, IsOwnerOrLecturerOrAdmin]
        else:
            permission_classes = []
        return [permission() for permission in permission_classes]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'Student':
            return Result.objects.filter(student_id=user.user_id)
        elif user.role == 'Lecturer':
            return Result.objects.filter(uploaded_by=user.user_id)
        else:  # Admin
            return Result.objects.all()

    def get_serializer_class(self):
        if self.action == 'create':
            return ResultCreateSerializer
        return ResultSerializer

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user.user_id)

    def update(self, request, *args, **kwargs):
        instance = self.get_object()
        if request.user.role == 'Lecturer' and instance.uploaded_by != request.user.user_id:
            return Response({"detail": "Not allowed."}, status=status.HTTP_403_FORBIDDEN)
        return super().update(request, *args, **kwargs)
'@

Create-File "result_management_service/results/urls.py" @'
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ResultViewSet

router = DefaultRouter()
router.register(r'results', ResultViewSet)

urlpatterns = [
    path('', include(router.urls)),
]
'@

# ==================== NOTIFICATION SERVICE ====================
Create-File "notification_service/Dockerfile" @'
FROM python:3.10-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["gunicorn", "notification_project.wsgi:application", "--bind", "0.0.0.0:8000"]
'@

Create-File "notification_service/requirements.txt" @'
django>=4.2,<5.0
djangorestframework>=3.14,<4.0
gunicorn>=20.1
'@

Create-File "notification_service/manage.py" @'
#!/usr/bin/env python
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "notification_project.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
'@

Create-File "notification_service/notification_project/__init__.py" ""

Create-File "notification_service/notification_project/settings.py" @'
import os
SECRET_KEY = 'dummy'
DEBUG = False
ALLOWED_HOSTS = ["*"]
INSTALLED_APPS = ['rest_framework', 'notify']
ROOT_URLCONF = 'notification_project.urls'
WSGI_APPLICATION = 'notification_project.wsgi.application'
DATABASES = {}
'@

Create-File "notification_service/notification_project/urls.py" @'
from django.urls import path, include
urlpatterns = [path('api/', include('notify.urls'))]
'@

Create-File "notification_service/notification_project/wsgi.py" @'
import os
from django.core.wsgi import get_wsgi_application
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'notification_project.settings')
application = get_wsgi_application()
'@

Create-File "notification_service/notify/__init__.py" ""

Create-File "notification_service/notify/views.py" @'
from rest_framework.views import APIView
from rest_framework.response import Response
import logging

logger = logging.getLogger(__name__)

class NotificationView(APIView):
    permission_classes = []
    def post(self, request):
        logger.info("Notification triggered: %s", request.data)
        return Response({"message": "Notification sent (simulated)"})
'@

Create-File "notification_service/notify/urls.py" @'
from django.urls import path
from .views import NotificationView

urlpatterns = [
    path('notify/', NotificationView.as_view(), name='notify'),
]
'@

# ==================== DOCKER-COMPOSE ====================
Create-File "docker-compose.yml" @'
version: "3.8"

services:
  nginx:
    build: ./nginx
    ports:
      - "80:80"
    depends_on:
      - auth_service
      - user_management
      - result_management
      - notification
    networks:
      - backend

  auth_service:
    build: ./auth_service
    environment:
      - JWT_SECRET=SuperSecretSharedKeyChangeMe
      - INTERNAL_SECRET=internal_secret_change_me
      - USER_MANAGEMENT_URL=http://user_management:8000
    networks:
      - backend
    depends_on:
      - user_management

  user_management:
    build: ./user_management_service
    environment:
      - JWT_SECRET=SuperSecretSharedKeyChangeMe
      - INTERNAL_SECRET=internal_secret_change_me
      - POSTGRES_DB=user_db
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_HOST=user_db
      - POSTGRES_PORT=5432
    depends_on:
      - user_db
    networks:
      - backend

  user_db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=user_db
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
    volumes:
      - user_db_data:/var/lib/postgresql/data
    networks:
      - backend

  result_management:
    build: ./result_management_service
    environment:
      - JWT_SECRET=SuperSecretSharedKeyChangeMe
      - POSTGRES_DB=result_db
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
      - POSTGRES_HOST=result_db
      - POSTGRES_PORT=5432
    depends_on:
      - result_db
    networks:
      - backend

  result_db:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=result_db
      - POSTGRES_USER=postgres
      - POSTGRES_PASSWORD=postgres
    volumes:
      - result_db_data:/var/lib/postgresql/data
    networks:
      - backend

  notification:
    build: ./notification_service
    networks:
      - backend

volumes:
  user_db_data:
  result_db_data:

networks:
  backend:
'@

Write-Host "Project structure created successfully in $(Get-Location)."