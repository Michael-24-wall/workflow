from rest_framework import serializers
from .models import Notification
from documents.serializers import DocumentSerializer

class NotificationSerializer(serializers.ModelSerializer):
    related_document_details = DocumentSerializer(source='related_document', read_only=True)
    
    class Meta:
        model = Notification
        fields = '__all__'