from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User, UserProfile
from .serializers import (UserRegistrationSerializer, UserSerializer, 
                         ChangePasswordSerializer, UserProfileSerializer)
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
import uuid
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


@swagger_auto_schema(
    method='post',
    operation_description="User login to get JWT tokens",
    request_body=openapi.Schema(
        type=openapi.TYPE_OBJECT,
        required=['email', 'password'],
        properties={
            'email': openapi.Schema(type=openapi.TYPE_STRING),
            'password': openapi.Schema(type=openapi.TYPE_STRING),
        }
    ),
    responses={200: "Login successful", 401: "Invalid credentials"}
)
@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def login_view(request):
    email = request.data.get('email')
    password = request.data.get('password')
     

    #  login authentication
    user = authenticate(email=email, password=password)
    
    if user:
        if not user.is_verified:
            return Response({
                'error': 'Please verify your email address before logging in.'
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        refresh = RefreshToken.for_user(user)
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': UserSerializer(user).data
        })
    
    return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)


@swagger_auto_schema(
    method='post',
    operation_description="User registration with role-based access",
    request_body=UserRegistrationSerializer,
    responses={
        201: UserRegistrationSerializer,
        400: "Bad Request"
    }
)
@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def register_view(request):

    # registration view
    serializer = UserRegistrationSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        
        # Send verification email
        send_verification_email(user, request)
        
        return Response({
            'message': 'User registered successfully. Please check your email for verification.',
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def verify_email(request, token):
    try:
        user = User.objects.get(verification_token=token)
        if not user.is_verified:
            user.is_verified = True
            user.verification_token = uuid.uuid4()  # Generate new token
            user.save()
            return Response({
                'message': 'Email verified successfully. You can now login.'
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'message': 'Email already verified.'
            }, status=status.HTTP_200_OK)
    except User.DoesNotExist:
        return Response({
            'error': 'Invalid verification token.'
        }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def resend_verification_email(request):
    user = request.user
    if user.is_verified:
        return Response({
            'message': 'Email already verified.'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    send_verification_email(user, request)
    return Response({
        'message': 'Verification email sent successfully.'
    }, status=status.HTTP_200_OK)


class UserRegistrationView(generics.CreateAPIView):
    queryset = User.objects.all()
    permission_classes = [permissions.AllowAny]
    serializer_class = UserRegistrationSerializer

class UserProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user

class ChangePasswordView(generics.UpdateAPIView):
    serializer_class = ChangePasswordSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user
    
    def update(self, request, *args, **kwargs):
        user = self.get_object()
        serializer = self.get_serializer(data=request.data)
        
        if serializer.is_valid():
            if not user.check_password(serializer.validated_data['old_password']):
                return Response({"old_password": ["Wrong password."]}, status=status.HTTP_400_BAD_REQUEST)
            
            user.set_password(serializer.validated_data['new_password'])
            user.save()
            return Response({"message": "Password updated successfully"})
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class UserListView(generics.ListAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = User.objects.all()
        role = self.request.query_params.get('role')
        project = self.request.query_params.get('project')
        
        if role:
            queryset = queryset.filter(role=role)
        if project:
            queryset = queryset.filter(project=project)
        
        return queryset


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def api_routes(request):
    routes = {
        'authentication': { 
            'login': 'POST /api/auth/login/',
            'register': 'POST /api/auth/register/',
            'verify-email': 'GET /api/auth/verify-email/{token}/',
            'resend-verification': 'POST /api/auth/resend-verification/',
            'profile': 'GET /api/auth/profile/',
        },
        'documents': {
            'list_create': 'GET/POST /api/documents/',
            'detail': 'GET/PUT/DELETE /api/documents/{id}/',
            'workflow': 'POST /api/documents/workflow/',
            'signature': 'POST /api/documents/signature/',
        },
        'notifications': {
            'list': 'GET /api/notifications/',
            'mark_read': 'POST /api/notifications/mark-all-read/',
        }
    }
    return Response(routes)