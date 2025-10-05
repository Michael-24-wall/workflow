from django.db import models
from accounts.models import User

class Notification(models.Model):
    NOTIFICATION_TYPES = (
        ('document_assigned', 'Document Assigned'),
        ('document_approved', 'Document Approved'),
        ('document_rejected', 'Document Rejected'),
        ('signature_required', 'Signature Required'),
        ('deadline_approaching', 'Deadline Approaching'),
        ('deadline_passed', 'Deadline Passed'),
        ('workflow_update', 'Workflow Update'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=255)
    message = models.TextField()
    related_document = models.ForeignKey('documents.Document', on_delete=models.CASCADE, null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.notification_type}"