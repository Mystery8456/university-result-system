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
