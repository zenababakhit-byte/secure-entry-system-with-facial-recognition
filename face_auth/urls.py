from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('logs/', views.logs_view, name='logs'),
    path('logout/', views.logout_view, name='logout'),
    
    # API Routes
    path('api/face-login/', views.api_face_login, name='api_face_login'),
    path('api/face-register/', views.api_face_register, name='api_face_register'),
    path('api/train-model/', views.api_train_model, name='api_train_model'),
    path('api/detect-face/', views.api_detect_face, name='api_detect_face'),
]
