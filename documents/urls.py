from django.urls import path
from . import views

urlpatterns = [
    path('', views.DocumentListView.as_view(), name='document-list'),
    path('<int:pk>/', views.DocumentDetailView.as_view(), name='document-detail'),
    path('workflow/', views.DocumentWorkflowView.as_view(), name='document-workflow'),
    path('signature/', views.SignatureView.as_view(), name='document-signature'),
    path('statistics/', views.document_statistics, name='document-statistics'),
]