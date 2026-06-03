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
            return Response({'error': 'Username and password required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            resp = requests.post(
                f"{settings.USER_MANAGEMENT_URL}/api/internal/validate/",
                json={'username': username, 'password': password},
                headers={'X-Internal-Secret': settings.INTERNAL_SECRET, 'Content-Type': 'application/json'},
                timeout=5
            )
        except requests.exceptions.RequestException as e:
            return Response({'error': f'Internal server error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        if resp.status_code != 200:
            return Response({'error': 'Invalid credentials.'}, status=status.HTTP_401_UNAUTHORIZED)

        user_data = resp.json()
        serializer = CustomTokenObtainPairSerializer()
        token = serializer.get_token(user_data)
        return Response({
            'access': str(token.access_token),
            'refresh': str(token)
        }, status=status.HTTP_200_OK)

class CustomTokenRefreshView(TokenRefreshView):
    permission_classes = []
