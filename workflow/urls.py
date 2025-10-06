from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

# Schema view for Swagger 
schema_view = get_schema_view(
    openapi.Info(
        title="Workflow Management System API",
        default_version='v1',
        description="Digital workflow system for Kenyan companies with multiple projects",
        terms_of_service="https://www.google.com/policies/terms/",
        contact=openapi.Contact(email="admin@workflow.co.ke"),
        license=openapi.License(name="BSD License"),
    ),
    public=True,
    permission_classes=(permissions.AllowAny,),
)

# Home view
def home(request):
    return JsonResponse({
        'message': 'Workflow Management System API - Kenya',
        'version': '1.0.0',
        'documentation': '/swagger/',
        'endpoints': {
            'authentication': '/api/auth/',
            'documents': '/api/documents/',
            'notifications': '/api/notifications/'
        }
    })

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    
    # Swagger Documentation 
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    path('swagger.json', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    
    # API endpoints
    path('api/auth/', include('accounts.urls')),
    path('api/documents/', include('documents.urls')),
    path('api/notifications/', include('notifications.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)