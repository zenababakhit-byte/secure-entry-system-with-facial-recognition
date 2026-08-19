import json
import os
import cv2
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from django.conf import settings

from .models import UserProfile, AccessLog
from . import face_engine

def get_client_ip(request):
    """Kullanıcının IP adresini alır."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def login_view(request):
    """Ana sayfa ve Yüzle/Şifreyle Giriş ekranı."""
    if request.user.is_authenticated:
        return redirect('dashboard')
        
    error_message = None
    if request.method == 'POST' and 'password_login' in request.POST:
        u_name = request.POST.get('username')
        p_word = request.POST.get('password')
        user = authenticate(request, username=u_name, password=p_word)
        if user is not None:
            login(request, user)
            AccessLog.objects.create(
                user=user,
                status='SUCCESS',
                auth_method='PASSWORD',
                confidence_score=100.0,
                ip_address=get_client_ip(request)
            )
            return redirect('dashboard')
        else:
            error_message = "Kullanıcı adı veya şifre hatalı."
            AccessLog.objects.create(
                status='FAILED',
                auth_method='PASSWORD',
                confidence_score=0.0,
                ip_address=get_client_ip(request)
            )
            
    return render(request, 'login.html', {'error_message': error_message})

def register_view(request):
    """Yeni Kullanıcı ve Yüz Kaydı ekranı."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'register.html')

@login_required
def dashboard_view(request):
    """Kullanıcı Biyometrik Kontrol Paneli."""
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    recent_logs = AccessLog.objects.filter(user=request.user)[:10]
    total_users_count = User.objects.count()
    trained_model_exists = os.path.exists(face_engine.get_trained_model_path())
    
    context = {
        'profile': profile,
        'recent_logs': recent_logs,
        'total_users': total_users_count,
        'trained_model_exists': trained_model_exists,
    }
    return render(request, 'dashboard.html', context)

@login_required
def logs_view(request):
    """Sistem Biyometrik Erişim Günlüğü."""
    all_logs = AccessLog.objects.all()[:50]
    return render(request, 'logs.html', {'logs': all_logs})

def logout_view(request):
    """Oturumu kapatır."""
    logout(request)
    return redirect('login')

# ==========================================
# REST API ENDPOINTS
# ==========================================

@csrf_exempt
def api_face_login(request):
    """
    Kameradan gelen anlık kareyi OpenCV LBPH ile test eder.
    Eşleşirse Django oturumunu açar.
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Sadece POST istekleri kabul edilir.'}, status=405)
        
    try:
        data = json.loads(request.body.decode('utf-8'))
        image_b64 = data.get('image')
        if not image_b64:
            return JsonResponse({'success': False, 'message': 'Görüntü verisi alınamadı.'}, status=400)
            
        # OpenCV BGR formatına dönüştür
        image_bgr = face_engine.decode_base64_image(image_b64)
        if image_bgr is None:
            return JsonResponse({'success': False, 'message': 'Geçersiz görüntü formatı.'}, status=400)
            
        ip = get_client_ip(request)
        result = face_engine.predict_face_from_image(image_bgr)
        
        if result['status'] == 'matched' and result['user_id']:
            try:
                user = User.objects.get(id=result['user_id'])
                # Kullanıcıyı oturuma al
                login(request, user)
                
                # Profil güncelle
                profile, _ = UserProfile.objects.get_or_create(user=user)
                profile.last_biometric_login = timezone.now()
                profile.save()
                
                # Başarılı log kaydet
                AccessLog.objects.create(
                    user=user,
                    status='SUCCESS',
                    auth_method='FACE_BIOMETRIC',
                    confidence_score=result['confidence'],
                    distance_metric=result.get('distance', 0.0),
                    ip_address=ip
                )
                
                full_name = f"{user.first_name} {user.last_name}".strip() or user.username
                return JsonResponse({
                    'success': True,
                    'status': 'matched',
                    'message': f'Hoş geldiniz, {full_name}!',
                    'user': {
                        'id': user.id,
                        'username': user.username,
                        'full_name': full_name,
                    },
                    'confidence': result['confidence'],
                    'distance': result.get('distance', 0.0),
                    'box': result.get('box'),
                    'redirect_url': '/dashboard/'
                })
            except User.DoesNotExist:
                return JsonResponse({
                    'success': False,
                    'status': 'user_not_found',
                    'message': 'Eşleşen kullanıcı veritabanında bulunamadı.',
                    'confidence': result.get('confidence', 0),
                    'box': result.get('box')
                })
                
        elif result['status'] == 'unknown':
            AccessLog.objects.create(
                status='UNKNOWN_FACE',
                auth_method='FACE_BIOMETRIC',
                confidence_score=result['confidence'],
                distance_metric=result.get('distance', 0.0),
                ip_address=ip
            )
            return JsonResponse({
                'success': False,
                'status': 'unknown',
                'message': 'Tanınmayan yüz! Kimlik doğrulanamadı.',
                'confidence': result['confidence'],
                'distance': result.get('distance', 0.0),
                'box': result.get('box')
            })
            
        elif result['status'] == 'no_face':
            return JsonResponse({
                'success': False,
                'status': 'no_face',
                'message': 'Kadrajda yüz tespit edilemedi. Lütfen kameraya bakın.',
                'confidence': 0,
                'box': None
            })
            
        elif result['status'] == 'no_model':
            return JsonResponse({
                'success': False,
                'status': 'no_model',
                'message': result['message'],
                'confidence': 0,
                'box': None
            })
            
        else:
            return JsonResponse({
                'success': False,
                'status': 'error',
                'message': result.get('message', 'Bilinmeyen bir hata oluştu.'),
                'confidence': 0,
                'box': None
            })
            
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Sunucu hatası: {str(e)}'}, status=500)

@csrf_exempt
def api_face_register(request):
    """
    Yeni kullanıcı bilgilerini ve kameradan alınan 20+ yüz karesini kaydeder,
    ardından LBPH modelini otomatik eğitir.
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Sadece POST istekleri kabul edilir.'}, status=405)
        
    try:
        data = json.loads(request.body.decode('utf-8'))
        username = data.get('username', '').strip()
        first_name = data.get('first_name', '').strip()
        last_name = data.get('last_name', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()
        phone = data.get('phone', '').strip()
        images = data.get('images', [])
        
        if not username or not password:
            return JsonResponse({'success': False, 'message': 'Kullanıcı adı ve şifre zorunludur.'}, status=400)
            
        if len(images) < 5:
            return JsonResponse({'success': False, 'message': 'Yüz modelinin eğitimi için en az 5 adet yüz karesi gereklidir.'}, status=400)
            
        if User.objects.filter(username=username).exists():
            return JsonResponse({'success': False, 'message': f"'{username}' kullanıcı adı zaten kullanılıyor. Lütfen başka bir kullanıcı adı seçin."}, status=400)
            
        # Kullanıcıyı oluştur
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )
        
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.phone = phone
        
        # Yüz örneklerini kaydet
        saved_count = face_engine.save_face_samples(user.id, images)
        profile.face_sample_count = saved_count
        profile.face_registered = (saved_count > 0)
        profile.save()
        
        # Modeli hemen yeniden eğit
        train_success, train_msg = face_engine.train_face_recognizer()
        
        # Kullanıcıyı otomatik giriş yaptır
        login(request, user)
        
        return JsonResponse({
            'success': True,
            'message': f"Kullanıcı başarıyla kaydedildi! {saved_count} yüz örneği kaydedildi. {train_msg}",
            'user_id': user.id,
            'train_success': train_success,
            'redirect_url': '/dashboard/'
        })
        
    except Exception as e:
        return JsonResponse({'success': False, 'message': f'Kayıt sırasında hata oluştu: {str(e)}'}, status=500)

@csrf_exempt
def api_train_model(request):
    """
    Mevcut dataset üzerinden modeli yeniden eğitir.
    """
    if request.method != 'POST':
        return JsonResponse({'success': False, 'message': 'Sadece POST desteklenir.'}, status=405)
        
    success, message = face_engine.train_face_recognizer()
    return JsonResponse({
        'success': success,
        'message': message
    })

@csrf_exempt
def api_detect_face(request):
    """
    Canlı kamerada yüz tespit edilip edilmediğini kontrol eden hafif API.
    """
    if request.method != 'POST':
        return JsonResponse({'success': False}, status=405)
        
    try:
        data = json.loads(request.body.decode('utf-8'))
        image_b64 = data.get('image')
        if not image_b64:
            return JsonResponse({'detected': False})
            
        image_bgr = face_engine.decode_base64_image(image_b64)
        if image_bgr is None:
            return JsonResponse({'detected': False})
            
        _, faces = face_engine.detect_faces(image_bgr)
        if len(faces) > 0:
            x, y, w, h = max(faces, key=lambda b: b[2] * b[3])
            return JsonResponse({
                'detected': True,
                'count': len(faces),
                'box': [int(x), int(y), int(w), int(h)]
            })
        return JsonResponse({'detected': False, 'count': 0})
    except Exception:
        return JsonResponse({'detected': False})
