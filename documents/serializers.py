from rest_framework import serializers
from .models import Document, DocumentWorkflow, Signature
from accounts.serializers import UserSerializer

class DocumentSerializer(serializers.ModelSerializer):
    created_by_details = UserSerializer(source='created_by', read_only=True)
    assigned_to_details = UserSerializer(source='assigned_to', read_only=True)
    file_url = serializers.FileField(source='file', read_only=True)
    
    class Meta:
        model = Document
        fields = '__all__'
        read_only_fields = ('created_by', 'created_at', 'updated_at')

class DocumentWorkflowSerializer(serializers.ModelSerializer):
    from_user_details = UserSerializer(source='from_user', read_only=True)
    to_user_details = UserSerializer(source='to_user', read_only=True)
    
    class Meta:
        model = DocumentWorkflow
        fields = '__all__'
        read_only_fields = ('created_at',)

class SignatureSerializer(serializers.ModelSerializer):
    user_details = UserSerializer(source='user', read_only=True)
    
    class Meta:
        model = Signature
        fields = '__all__'
        read_only_fields = ('signed_at',)

class DocumentDetailSerializer(DocumentSerializer):
    workflow_steps = DocumentWorkflowSerializer(many=True, read_only=True)
    signatures = SignatureSerializer(many=True, read_only=True)