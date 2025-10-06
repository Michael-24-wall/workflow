from django.urls import path
from . import views

urlpatterns = [
    path('', views.NotificationListView.as_view(), name='notification-list'),
    path('<int:pk>/', views.NotificationDetailView.as_view(), name='notification-detail'),
    path('mark-all-read/', views.mark_all_notifications_read, name='mark-all-read'),
    path('unread-count/', views.unread_notifications_count, name='unread-count'),
]