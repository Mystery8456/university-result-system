from django.urls import path
from .views import (
    RegisterView, ProfileView, UserListView, UserRoleUpdateView,
    InternalValidateView, UserDeleteView
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('profile/', ProfileView.as_view(), name='profile'),
    path('users/', UserListView.as_view(), name='user-list'),
    path('users/<int:id>/role/', UserRoleUpdateView.as_view(), name='user-role-update'),
    path('internal/validate/', InternalValidateView.as_view(), name='internal-validate'),
    path('users/<int:id>/delete/', UserDeleteView.as_view(), name='user-delete'),
]
