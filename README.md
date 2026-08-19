# FaceID Guard - Yüz Tanıma ile Güvenli Giriş Sistemi (Django & OpenCV)

**FaceID Guard**, OpenCV ve Django tabanlı, gerçek zamanlı yapay zeka biyometrik yüz tanıma ve kullanıcı kimlik doğrulama sistemidir.

---

## 🌟 Özellikler

1. **Görüntü İşleme & Biyometri (OpenCV)**:
   - **Haar Cascade** algoritması ile anlık yüz tespiti (`haarcascade_frontalface_default.xml`).
   - Histogram Eşitleme (**CLAHE**) ile farklı ışık koşullarında ışık dengesizliklerini giderme.
   - **LBPH (Local Binary Patterns Histograms)** yüz tanıma modeli ile hızlı, hafif ve yüksek doğruluklu yüz eşleştirme.

2. **Backend & Güvenlik (Django 6.1)**:
   - Django Auth sistemi ile tam entegre biyometrik oturum yönetimi (`login()`, `logout()`).
   - Çoklu kullanıcı desteği ve otomatik model eğitimi.
   - **Erişim Günlüğü (Access Logs)**: Başarılı, başarısız ve tanınmayan giriş denemelerinin IP, zaman ve güven skoru ile kaydedilmesi.

3. **Modern Arayüz (Glassmorphism & Cyberpunk Theme)**:
   - Canlı tarayıcı kamerası (`HTML5 getUserMedia`) akışı.
   - Gerçek zamanlı HUD hedefleme ve tarama animasyonları.
   - Yüzle Giriş, Şifreyle Giriş ve Canlı Yüz Kaydı (20 kare toplama + otomatik eğitim).
   - Kullanıcı kontrol paneli ve güvenlik logları sayfası.

---

## 📁 Proje Dizin Yapısı

```
YTP/
├── dataset/                  # Kullanıcılara ait 200x200 kırpılmış yüz örnekleri
├── trained_models/           # Eğitilmiş OpenCV LBPH model dosyası (.yml)
├── face_auth_project/        # Django proje ayarları (settings.py, urls.py, wsgi.py)
├── face_auth/                # Django Biyometrik uygulaması
│   ├── cascades/             # OpenCV Haar Cascade XML dosyaları
│   ├── face_engine.py        # OpenCV yüz tespiti, ön işleme, LBPH eğitimi ve tahmini
│   ├── models.py             # UserProfile ve AccessLog veritabanı modelleri
│   ├── views.py              # Web sayfaları ve REST API uç noktaları
│   ├── urls.py               # Rota yönlendirmeleri
│   └── admin.py              # Django Yönetim paneli entegrasyonu
├── templates/                # HTML5 Şablonları (base, login, register, dashboard, logs)
├── static/
│   ├── css/style.css         # Modern cam efektli (Glassmorphism) stil dosyası
│   └── js/camera.js          # Web kamerası, tarama ve API iletişim modülü
├── db.sqlite3                # SQLite veritabanı
├── manage.py                 # Django yönetim scripti
└── requirements.txt          # Bağımlılıklar
```

---

## 🚀 Kurulum ve Çalıştırma

### 1. Bağımlılıkları Yükleyin:
```bash
pip install -r requirements.txt
```

### 2. Veritabanı Göçlerini Çalıştırın (İlk Kurulum):
```bash
python manage.py migrate
```

### 3. (İsteğe Bağlı) Yönetici (Admin) Hesabı Oluşturun:
```bash
python manage.py createsuperuser
```

### 4. Sunucuyu Başlatın:
```bash
python manage.py runserver
```

Tarayıcınızdan **`http://127.0.0.1:8000/`** adresine gidin.

---

## 🔍 Adım Adım Kullanım

1. **Yeni Yüz Kaydı Oluşturma**:
   - Üst menüden **"Yeni Yüz Kaydı"** butonuna tıklayın.
   - Bilgilerinizi (Kullanıcı adı, Ad, Soyad, Şifre vb.) girin.
   - Kameranın karşısına geçip **"Yüz Örneklerini Topla"** butonuna basın.
   - Sistem ekrandaki yönlendirmelerle 20 adet örnek kare çekecektir (Düz, Sağa, Sola, Gülümseyerek).
   - **"Kaydı Tamamla & Modeli Eğit"** butonuna basarak kullanıcıyı ve modeli kaydedin.

2. **Yüz ile Güvenli Giriş**:
   - Giriş sayfasına gelin (`http://127.0.0.1:8000/`).
   - Kameranıza bakın. Otomatik tarayıcı yüzünüzü tespit edip doğrulayacak ve sizi **Kontrol Paneli**'ne yönlendirecektir.
   - Dilerseniz "Şifre ile Giriş" sekmesine geçerek klasik giriş de yapabilirsiniz.

3. **Kontrol Paneli & Güvenlik Günlüğü**:
   - Profil bilgilerinizi, eğitilen yüz örneği sayısını görebilirsiniz.
   - **"Güvenlik Günlüğü"** sayfasından sisteme yapılan tüm başarılı veya reddedilen giriş denemelerini ve güven oranlarını inceleyebilirsiniz.
