from django.contrib import admin
from .models import UserProfile, AccessLog

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'face_registered', 'face_sample_count', 'last_biometric_login', 'created_at')
    list_filter = ('face_registered', 'created_at')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'user__email')

@admin.register(AccessLog)
class AccessLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'status', 'auth_method', 'confidence_score', 'distance_metric', 'ip_address')
    list_filter = ('status', 'auth_method', 'created_at')
    search_fields = ('user__username', 'ip_address')
    readonly_fields = ('created_at',)
