from django.core.mail import send_mail
from django.conf import settings
from django.urls import reverse

def send_verification_email(user, request):
    verification_url = request.build_absolute_uri(
        reverse('verify-email', kwargs={'token': str(user.verification_token)})
    )
    
    subject = 'Verify Your Email Address'
    message = f'''
    Hello {user.first_name},
    
    Please verify your email address by clicking the link below:
    
    {verification_url}
    
    If you didn't create an account, please ignore this email.
    
    Best regards,
    Workflow Team
    '''
    
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
        fail_silently=False,
    )