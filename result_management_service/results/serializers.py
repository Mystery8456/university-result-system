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
