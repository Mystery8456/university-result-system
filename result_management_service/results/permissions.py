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
