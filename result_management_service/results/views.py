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
