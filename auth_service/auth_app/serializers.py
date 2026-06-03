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
  