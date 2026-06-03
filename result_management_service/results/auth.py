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
