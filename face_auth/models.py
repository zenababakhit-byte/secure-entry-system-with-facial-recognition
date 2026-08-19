from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name="Telefon")
    face_registered = models.BooleanField(default=False, verbose_name="Yüz Kaydı Tamamlandı")
    face_sample_count = models.IntegerField(default=0, verbose_name="Örnek Yüz Sayısı")
    last_biometric_login = models.DateTimeField(null=True, blank=True, verbose_name="Son Biyometrik Giriş")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Kayıt Tarihi")

    def __str__(self):
        return f"{self.user.username} ({'Yüz Kayıtlı' if self.face_registered else 'Yüz Kayıtsız'})"

    class Meta:
        verbose_name = "Kullanıcı Profili"
        verbose_name_plural = "Kullanıcı Profilleri"

@receiver(post_save, sender=User)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)
    else:
        if hasattr(instance, 'profile'):
            instance.profile.save()

class AccessLog(models.Model):
    STATUS_CHOICES = [
        ('SUCCESS', 'Başarılı Giriş'),
        ('FAILED', 'Başarısız Giriş'),
        ('UNKNOWN_FACE', 'Tanınmayan Yüz'),
        ('NO_FACE', 'Yüz Algılanamadı'),
    ]

    METHOD_CHOICES = [
        ('FACE_BIOMETRIC', 'Biyometrik Yüz Tanıma'),
        ('PASSWORD', 'Kullanıcı Adı / Şifre'),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='access_logs', verbose_name="Kullanıcı")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, verbose_name="Durum")
    auth_method = models.CharField(max_length=20, choices=METHOD_CHOICES, default='FACE_BIOMETRIC', verbose_name="Doğrulama Yöntemi")
    confidence_score = models.FloatField(default=0.0, verbose_name="Güven Oranı (%)")
    distance_metric = models.FloatField(default=0.0, verbose_name="LBPH Mesafe Skoru")
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="IP Adresi")
    snapshot_path = models.CharField(max_length=255, blank=True, null=True, verbose_name="Ekran Görüntüsü Yolu")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Zaman")

    def __str__(self):
        user_display = self.user.username if self.user else "Bilinmeyen Kişi"
        return f"[{self.created_at.strftime('%Y-%m-%d %H:%M:%S')}] {user_display} - {self.get_status_display()} (%{self.confidence_score})"

    class Meta:
        verbose_name = "Erişim Günlüğü"
        verbose_name_plural = "Erişim Günlükleri"
        ordering = ['-created_at']
