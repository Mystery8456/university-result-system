from rest_framework.views import APIView
from rest_framework.response import Response
import logging

logger = logging.getLogger(__name__)

class NotificationView(APIView):
    permission_classes = []
    def post(self, request):
        logger.info("Notification triggered: %s", request.data)
        return Response({"message": "Notification sent (simulated)"})
