from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from .models import Document, DocumentWorkflow, Signature
from .serializers import (DocumentSerializer, DocumentWorkflowSerializer, 
                         SignatureSerializer, DocumentDetailSerializer)
from notifications.models import Notification
from accounts.models import User
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi


# swagger
class DocumentListView(generics.ListCreateAPIView):
    serializer_class = DocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['document_type', 'status', 'priority', 'project']
    
    @swagger_auto_schema(
        operation_description="Get list of all documents with filtering",
        manual_parameters=[
            openapi.Parameter('document_type', openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter('status', openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter('priority', openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter('project', openapi.IN_QUERY, type=openapi.TYPE_STRING),
            openapi.Parameter('search', openapi.IN_QUERY, type=openapi.TYPE_STRING),
        ]
    )
    def get(self, request, *args, **kwargs):
        return self.list(request, *args, **kwargs)
    
    @swagger_auto_schema(
        operation_description="Create a new document",
        request_body=DocumentSerializer
    )
    def post(self, request, *args, **kwargs):
        return self.create(request, *args, **kwargs)
    



class DocumentListView(generics.ListCreateAPIView):
    serializer_class = DocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['document_type', 'status', 'priority', 'project']
    
    def get_queryset(self):
        user = self.request.user
        queryset = Document.objects.all()
        
        # Filter based on user role and permissions
        if user.role in ['social_worker', 'assistant']:
            queryset = queryset.filter(Q(created_by=user) | Q(assigned_to=user))
        elif user.role == 'project_manager':
            queryset = queryset.filter(project=user.project)
        
        # Additional query parameters
        search = self.request.query_params.get('search')
        if search:
            queryset = queryset.filter(Q(title__icontains=search) | Q(description__icontains=search))
        
        return queryset.order_by('-created_at')
    
    def perform_create(self, serializer):
        document = serializer.save(created_by=self.request.user)
        
        # Create notification if assigned to someone
        if document.assigned_to and document.assigned_to != self.request.user:
            Notification.objects.create(
                user=document.assigned_to,
                notification_type='document_assigned',
                title='New Document Assigned',
                message=f'You have been assigned a new document: {document.title}',
                related_document=document
            )

class DocumentDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Document.objects.all()
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return DocumentDetailSerializer
        return DocumentSerializer

class DocumentWorkflowView(generics.CreateAPIView):
    serializer_class = DocumentWorkflowSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def create(self, request, *args, **kwargs):
        document_id = request.data.get('document')
        action = request.data.get('action')
        comments = request.data.get('comments', '')
        to_user_id = request.data.get('to_user')
        
        try:
            document = Document.objects.get(id=document_id)
            to_user = User.objects.get(id=to_user_id) if to_user_id else None
            
            # Create workflow step
            workflow = DocumentWorkflow.objects.create(
                document=document,
                from_user=request.user,
                to_user=to_user,
                action=action,
                comments=comments,
                status_before=document.status,
                status_after=request.data.get('status_after', document.status)
            )
            
            # Update document status if provided
            new_status = request.data.get('status_after')
            if new_status:
                document.status = new_status
                document.assigned_to = to_user
                document.save()
            
            # Create notification
            if to_user:
                Notification.objects.create(
                    user=to_user,
                    notification_type='workflow_update',
                    title='Workflow Action Required',
                    message=f'{request.user.get_full_name()} has taken action on document: {document.title}',
                    related_document=document
                )
            
            serializer = self.get_serializer(workflow)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        except (Document.DoesNotExist, User.DoesNotExist) as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

class SignatureView(generics.CreateAPIView):
    serializer_class = SignatureSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def create(self, request, *args, **kwargs):
        document_id = request.data.get('document')
        
        try:
            document = Document.objects.get(id=document_id)
            
            # Check if already signed
            if Signature.objects.filter(document=document, user=request.user).exists():
                return Response({'error': 'Document already signed by you'}, status=status.HTTP_400_BAD_REQUEST)
            
            signature = Signature.objects.create(
                document=document,
                user=request.user,
                signature_image=request.FILES.get('signature_image'),
                ip_address=self.get_client_ip(request)
            )
            
            # Update document status
            document.status = 'signed'
            document.save()
            
            # Create notification for document creator
            if document.created_by != request.user:
                Notification.objects.create(
                    user=document.created_by,
                    notification_type='document_approved',
                    title='Document Signed',
                    message=f'{request.user.get_full_name()} has signed the document: {document.title}',
                    related_document=document
                )
            
            serializer = self.get_serializer(signature)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        except Document.DoesNotExist:
            return Response({'error': 'Document not found'}, status=status.HTTP_404_NOT_FOUND)
    
    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def document_statistics(request):
    user = request.user
    total_documents = Document.objects.filter(created_by=user).count()
    pending_documents = Document.objects.filter(created_by=user, status='pending_review').count()
    approved_documents = Document.objects.filter(created_by=user, status='approved').count()
    assigned_documents = Document.objects.filter(assigned_to=user).count()
    
    return Response({
        'total_documents': total_documents,
        'pending_documents': pending_documents,
        'approved_documents': approved_documents,
        'assigned_documents': assigned_documents
    })