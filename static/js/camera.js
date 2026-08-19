/**
 * FaceID Guard - Advanced Biometric AI Camera & HUD Engine
 * Features: Web Audio API sound synthesis, real-time canvas overlays,
 * biometric telemetry, step-by-step enrollment wizard & dashboard live test.
 */

let currentStream = null;
let isVerifying = false;
let autoScanInterval = null;
let collectedFaceImages = [];
let isCapturing = false;
let audioEnabled = true;

// Web Audio API Context
let audioCtx = null;

function getAudioContext() {
    if (!audioCtx) {
        const AudioContext = window.AudioContext || window.webkitAudioContext;
        if (AudioContext) {
            audioCtx = new AudioContext();
        }
    }
    if (audioCtx && audioCtx.state === 'suspended') {
        audioCtx.resume();
    }
    return audioCtx;
}

// Biometric Audio Feedback Synthesizer
function playBiometricSound(type) {
    if (!audioEnabled) return;
    try {
        const ctx = getAudioContext();
        if (!ctx) return;

        const now = ctx.currentTime;
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.connect(gain);
        gain.connect(ctx.destination);

        if (type === 'scan') {
            // Futuristic scanner chirp
            osc.type = 'sine';
            osc.frequency.setValueAtTime(800, now);
            osc.frequency.exponentialRampToValueAtTime(1400, now + 0.12);
            gain.gain.setValueAtTime(0.06, now);
            gain.gain.exponentialRampToValueAtTime(0.001, now + 0.12);
            osc.start(now);
            osc.stop(now + 0.12);
        } else if (type === 'success') {
            // Harmonic chime (major chord)
            [523.25, 659.25, 783.99, 1046.50].forEach((freq, i) => {
                const o = ctx.createOscillator();
                const g = ctx.createGain();
                o.connect(g);
                g.connect(ctx.destination);
                o.type = 'triangle';
                o.frequency.setValueAtTime(freq, now + (i * 0.06));
                g.gain.setValueAtTime(0.1, now + (i * 0.06));
                g.gain.exponentialRampToValueAtTime(0.001, now + (i * 0.06) + 0.4);
                o.start(now + (i * 0.06));
                o.stop(now + (i * 0.06) + 0.4);
            });
        } else if (type === 'error') {
            // Access denied buzzer
            osc.type = 'sawtooth';
            osc.frequency.setValueAtTime(180, now);
            osc.frequency.linearRampToValueAtTime(120, now + 0.25);
            gain.gain.setValueAtTime(0.12, now);
            gain.gain.exponentialRampToValueAtTime(0.001, now + 0.25);
            osc.start(now);
            osc.stop(now + 0.25);
        } else if (type === 'capture') {
            // High-tech camera shutter
            osc.type = 'sine';
            osc.frequency.setValueAtTime(1200, now);
            osc.frequency.exponentialRampToValueAtTime(300, now + 0.08);
            gain.gain.setValueAtTime(0.08, now);
            gain.gain.exponentialRampToValueAtTime(0.001, now + 0.08);
            osc.start(now);
            osc.stop(now + 0.08);
        }
    } catch (e) {
        console.warn('Audio synthesis warning:', e);
    }
}

function toggleSound() {
    audioEnabled = !audioEnabled;
    const btn = document.getElementById('sound-toggle-btn');
    if (btn) {
        if (audioEnabled) {
            btn.classList.remove('muted');
            btn.innerHTML = '<i data-lucide="volume-2"></i>';
            showToast('Biyometrik ses efektleri aktif.', 'info');
            playBiometricSound('scan');
        } else {
            btn.classList.add('muted');
            btn.innerHTML = '<i data-lucide="volume-x"></i>';
            showToast('Ses efektleri kapatıldı.', 'info');
        }
        if (window.lucide) lucide.createIcons();
    }
}

// Toast Notifications
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    
    let iconName = 'info';
    if (type === 'success') iconName = 'check-circle';
    if (type === 'danger') iconName = 'alert-octagon';
    if (type === 'warning') iconName = 'alert-triangle';

    toast.innerHTML = `
        <i data-lucide="${iconName}"></i>
        <span>${message}</span>
    `;

    container.appendChild(toast);
    if (window.lucide) lucide.createIcons();

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(60px)';
        toast.style.transition = 'all 0.3s ease';
        setTimeout(() => toast.remove(), 300);
    }, 4200);
}

// Tab Controls
function switchAuthTab(tabName) {
    const faceBtn = document.getElementById('tab-face-btn');
    const passBtn = document.getElementById('tab-pass-btn');
    const faceTab = document.getElementById('face-login-tab');
    const passTab = document.getElementById('password-login-tab');

    if (tabName === 'face') {
        faceBtn.classList.add('active');
        passBtn.classList.remove('active');
        faceTab.classList.add('active');
        passTab.classList.remove('active');
        initFaceLoginCamera();
    } else {
        passBtn.classList.add('active');
        faceBtn.classList.remove('active');
        passTab.classList.add('active');
        faceTab.classList.remove('active');
        stopCamera();
    }
}

// Webcam Core
async function startWebcam(videoElement) {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        showToast('Tarayıcınız kamera erişimini desteklemiyor.', 'danger');
        return false;
    }

    try {
        if (currentStream) stopCamera();

        const stream = await navigator.mediaDevices.getUserMedia({
            video: {
                width: { ideal: 640 },
                height: { ideal: 480 },
                facingMode: 'user'
            },
            audio: false
        });

        currentStream = stream;
        videoElement.srcObject = stream;
        return true;
    } catch (err) {
        console.error('Kamera erişim hatası:', err);
        showToast('Kamera başlatılamadı. Lütfen kamera izinlerinizi kontrol edin.', 'danger');
        return false;
    }
}

function stopCamera() {
    if (autoScanInterval) {
        clearInterval(autoScanInterval);
        autoScanInterval = null;
    }
    if (currentStream) {
        currentStream.getTracks().forEach(track => track.stop());
        currentStream = null;
    }
}

function toggleWebcam() {
    const video = document.getElementById('webcam-video');
    const btn = document.getElementById('btn-toggle-cam');
    if (!video) return;

    if (currentStream) {
        stopCamera();
        btn.innerHTML = '<i data-lucide="camera"></i> Kamerayı Başlat';
        updateHudStatus('Kamera durduruldu', false);
    } else {
        startWebcam(video).then(success => {
            if (success) {
                btn.innerHTML = '<i data-lucide="camera-off"></i> Kamerayı Durdur';
                updateHudStatus('Kamera aktif, taranıyor...', true);
                setupAutoScanLoop();
            }
        });
    }
    if (window.lucide) lucide.createIcons();
}

function captureFrameFromVideo(videoElement) {
    const canvas = document.createElement('canvas');
    canvas.width = videoElement.videoWidth || 640;
    canvas.height = videoElement.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    
    // Yatay ayna çevirmesi
    ctx.translate(canvas.width, 0);
    ctx.scale(-1, 1);
    ctx.drawImage(videoElement, 0, 0, canvas.width, canvas.height);
    
    return canvas.toDataURL('image/jpeg', 0.9);
}

function updateHudStatus(text, active = true) {
    const statusText = document.getElementById('hud-status-text');
    const dot = document.querySelector('.hud-dot');
    if (statusText) statusText.textContent = text;
    if (dot) {
        dot.style.background = active ? 'var(--cyan-primary)' : 'var(--text-muted)';
        dot.style.boxShadow = active ? '0 0 10px var(--cyan-primary)' : 'none';
    }
}

// Real-time Canvas Face Target Box Renderer
function drawDetectedFaceBox(canvasId, box, status = 'matched') {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (!box) return;

    const [x, y, w, h] = box;
    const color = (status === 'matched') ? '#00f59b' : '#ff2d55';

    ctx.save();
    // Yatay çevrilmiş video için x koordinatını tersle
    const flippedX = canvas.width - (x + w);

    ctx.strokeStyle = color;
    ctx.lineWidth = 2.5;
    ctx.shadowColor = color;
    ctx.shadowBlur = 12;

    // Köşeli hedef kutusu
    const cornerSize = 16;
    // Top-Left
    ctx.beginPath();
    ctx.moveTo(flippedX, y + cornerSize);
    ctx.lineTo(flippedX, y);
    ctx.lineTo(flippedX + cornerSize, y);
    ctx.stroke();

    // Top-Right
    ctx.beginPath();
    ctx.moveTo(flippedX + w - cornerSize, y);
    ctx.lineTo(flippedX + w, y);
    ctx.lineTo(flippedX + w, y + cornerSize);
    ctx.stroke();

    // Bottom-Left
    ctx.beginPath();
    ctx.moveTo(flippedX, y + h - cornerSize);
    ctx.lineTo(flippedX, y + h);
    ctx.lineTo(flippedX + cornerSize, y + h);
    ctx.stroke();

    // Bottom-Right
    ctx.beginPath();
    ctx.moveTo(flippedX + w - cornerSize, y + h);
    ctx.lineTo(flippedX + w, y + h);
    ctx.lineTo(flippedX + w, y + h - cornerSize);
    ctx.stroke();

    ctx.restore();
}

// ==========================================
// YÜZ İLE GİRİŞ (FACE LOGIN)
// ==========================================
async function initFaceLoginCamera() {
    const video = document.getElementById('webcam-video');
    if (!video) return;

    const started = await startWebcam(video);
    if (started) {
        updateHudStatus('Yüz taranıyor...', true);
        setupAutoScanLoop();
    }
}

function setupAutoScanLoop() {
    if (autoScanInterval) clearInterval(autoScanInterval);

    const autoScanCheck = document.getElementById('auto-scan-checkbox');
    autoScanInterval = setInterval(() => {
        if (autoScanCheck && autoScanCheck.checked && !isVerifying && currentStream) {
            triggerFaceVerification(true);
        }
    }, 1800);
}

async function triggerFaceVerification(isSilent = false) {
    if (isVerifying) return;
    const video = document.getElementById('webcam-video');
    if (!video || !currentStream) {
        if (!isSilent) showToast('Lütfen önce kamerayı başlatın.', 'warning');
        return;
    }

    isVerifying = true;
    updateHudStatus('Yapay Zeka Doğruluyor...', true);
    if (!isSilent) playBiometricSound('scan');

    const base64Image = captureFrameFromVideo(video);

    try {
        const response = await fetch('/api/face-login/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image: base64Image })
        });

        const data = await response.json();

        if (data.success && data.status === 'matched') {
            // Başarılı Yüz Eşleşmesi!
            playBiometricSound('success');
            drawDetectedFaceBox('face-overlay-canvas', data.box, 'matched');
            showMatchOverlaySuccess(data.user.full_name, data.confidence);
            showToast(`Kimlik Doğrulandı: ${data.user.full_name}`, 'success');
            stopCamera();
            setTimeout(() => {
                window.location.href = data.redirect_url || '/dashboard/';
            }, 1200);
        } else if (data.status === 'unknown') {
            drawDetectedFaceBox('face-overlay-canvas', data.box, 'unknown');
            if (!isSilent) {
                playBiometricSound('error');
                showToast('Tanınmayan yüz! Erişim reddedildi.', 'danger');
                showMatchOverlayFailure('Tanınmayan Kişi', data.confidence);
            } else {
                updateHudStatus('Bilinmeyen Yüz Algılandı', false);
            }
        } else if (data.status === 'no_face') {
            updateHudStatus('Kadrajda yüz yok. Lütfen kameraya bakın.', true);
        } else if (data.status === 'no_model') {
            if (!isSilent) showToast(data.message, 'warning');
            updateHudStatus('Eğitilmiş model bulunamadı', false);
        }
    } catch (err) {
        console.error('Doğrulama API Hatası:', err);
    } finally {
        setTimeout(() => { isVerifying = false; }, 900);
    }
}

function showMatchOverlaySuccess(userName, confidence) {
    const overlay = document.getElementById('match-overlay');
    const title = document.getElementById('match-title');
    const subtitle = document.getElementById('match-subtitle');
    const confBadge = document.getElementById('match-confidence');
    const iconCircle = document.getElementById('match-icon-circle');

    if (!overlay) return;

    overlay.classList.remove('error');
    overlay.classList.add('active');
    title.textContent = 'Erişim Onaylandı';
    subtitle.textContent = `Kullanıcı: ${userName}`;
    confBadge.innerHTML = `<span>Güven Oranı: %${confidence}</span>`;

    if (window.lucide) {
        iconCircle.innerHTML = '<i data-lucide="check"></i>';
        lucide.createIcons();
    }
}

function showMatchOverlayFailure(message, confidence) {
    const overlay = document.getElementById('match-overlay');
    const title = document.getElementById('match-title');
    const subtitle = document.getElementById('match-subtitle');
    const confBadge = document.getElementById('match-confidence');
    const iconCircle = document.getElementById('match-icon-circle');

    if (!overlay) return;

    overlay.classList.add('error');
    overlay.classList.add('active');
    title.textContent = 'Erişim Reddedildi';
    subtitle.textContent = message;
    confBadge.innerHTML = `<span>Skor: %${confidence || 0}</span>`;

    if (window.lucide) {
        iconCircle.innerHTML = '<i data-lucide="x"></i>';
        lucide.createIcons();
    }

    setTimeout(() => {
        overlay.classList.remove('active');
    }, 2200);
}

// ==========================================
// YENİ YÜZ KAYDI (REGISTER WIZARD)
// ==========================================
async function initFaceRegisterCamera() {
    const video = document.getElementById('reg-webcam-video');
    if (!video) return;
    await startWebcam(video);
}

async function startFaceCollectionProcess() {
    if (isCapturing) return;
    const video = document.getElementById('reg-webcam-video');
    if (!video || !currentStream) {
        showToast('Lütfen kameranın açık olduğundan emin olun.', 'warning');
        return;
    }

    isCapturing = true;
    collectedFaceImages = [];

    const startBtn = document.getElementById('btn-start-capture');
    const submitBtn = document.getElementById('btn-submit-register');
    const guidanceText = document.getElementById('guidance-text');
    const progressBar = document.getElementById('capture-progress-bar');
    const progressLabel = document.getElementById('progress-label');
    const progressPercent = document.getElementById('progress-percent');
    const thumbContainer = document.getElementById('thumbnails-container');
    const scanLine = document.getElementById('reg-scan-line');

    startBtn.disabled = true;
    submitBtn.disabled = true;
    thumbContainer.innerHTML = '';
    if (scanLine) scanLine.style.display = 'block';

    const targetFrames = 20;
    const guidanceSteps = [
        { upTo: 5, msg: '1/4: Kameraya düz ve doğrudan bakın (Merkez Pozu)...' },
        { upTo: 10, msg: '2/4: Başınızı hafifçe SAĞA çevirin (Açı Kalibrasyonu)...' },
        { upTo: 15, msg: '3/4: Başınızı hafifçe SOLA çevirin (Açı Kalibrasyonu)...' },
        { upTo: 20, msg: '4/4: Doğal bir şekilde gülümseyin (Mimik Eğitimi)...' },
    ];

    let currentFrame = 0;

    const captureInterval = setInterval(() => {
        currentFrame++;
        playBiometricSound('capture');

        // Rehber mesajı güncelle
        const guide = guidanceSteps.find(g => currentFrame <= g.upTo);
        if (guide && guidanceText) {
            guidanceText.innerHTML = `<strong>${guide.msg}</strong>`;
        }

        // Kare yakala
        const b64 = captureFrameFromVideo(video);
        collectedFaceImages.push(b64);

        // Thumbnail önizleme
        const imgEl = document.createElement('img');
        imgEl.className = 'thumbnail-item';
        imgEl.src = b64;
        thumbContainer.appendChild(imgEl);
        thumbContainer.scrollLeft = thumbContainer.scrollWidth;

        // İlerleme çubuğu
        const pct = Math.round((currentFrame / targetFrames) * 100);
        if (progressBar) progressBar.style.width = `${pct}%`;
        if (progressPercent) progressPercent.textContent = `${pct}%`;
        if (progressLabel) progressLabel.textContent = `Toplanan Yüz Örneği: ${currentFrame} / ${targetFrames}`;

        if (currentFrame >= targetFrames) {
            clearInterval(captureInterval);
            isCapturing = false;
            playBiometricSound('success');
            if (scanLine) scanLine.style.display = 'none';
            if (guidanceText) {
                guidanceText.innerHTML = '✨ <strong>Mükemmel!</strong> 20 yüz karesi başarıyla toplandı. "Kaydı Tamamla" butonuna basarak yapay zeka modelinizi aktifleştirin.';
            }
            startBtn.disabled = false;
            startBtn.innerHTML = '<i data-lucide="refresh-cw"></i> Yeniden Örnek Topla';
            submitBtn.disabled = false;
            if (window.lucide) lucide.createIcons();
            showToast('20 yüz örneği başarıyla yakalandı!', 'success');
        }
    }, 280);
}

async function submitRegistrationWithFace() {
    const username = document.getElementById('reg-username')?.value.trim();
    const firstname = document.getElementById('reg-firstname')?.value.trim();
    const lastname = document.getElementById('reg-lastname')?.value.trim();
    const email = document.getElementById('reg-email')?.value.trim();
    const password = document.getElementById('reg-password')?.value.trim();
    const phone = document.getElementById('reg-phone')?.value.trim();

    if (!username || !password || !firstname || !lastname) {
        showToast('Lütfen zorunlu alanları (Kullanıcı Adı, Ad, Soyad, Şifre) doldurun.', 'warning');
        return;
    }

    if (collectedFaceImages.length < 5) {
        showToast('Lütfen önce kameradan yüz örnekleri toplayın.', 'warning');
        return;
    }

    const submitBtn = document.getElementById('btn-submit-register');
    submitBtn.disabled = true;
    submitBtn.innerHTML = '<i data-lucide="loader-2" class="spin"></i> Model Eğitiliyor...';
    if (window.lucide) lucide.createIcons();
    playBiometricSound('scan');

    try {
        const payload = {
            username: username,
            first_name: firstname,
            last_name: lastname,
            email: email,
            password: password,
            phone: phone,
            images: collectedFaceImages
        };

        const response = await fetch('/api/face-register/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const data = await response.json();

        if (data.success) {
            playBiometricSound('success');
            showToast('Kullanıcı kaydı ve OpenCV model eğitimi tamamlandı! Yönlendiriliyorsunuz...', 'success');
            stopCamera();
            setTimeout(() => {
                window.location.href = data.redirect_url || '/dashboard/';
            }, 1200);
        } else {
            playBiometricSound('error');
            showToast(data.message || 'Kayıt sırasında bir hata oluştu.', 'danger');
            submitBtn.disabled = false;
            submitBtn.innerHTML = '<i data-lucide="check-circle-2"></i> Kaydı Tamamla &amp; Modeli Eğit';
            if (window.lucide) lucide.createIcons();
        }
    } catch (err) {
        console.error('Kayıt API hatası:', err);
        showToast('Sunucu hatası. Lütfen tekrar deneyin.', 'danger');
        submitBtn.disabled = false;
        submitBtn.innerHTML = '<i data-lucide="check-circle-2"></i> Kaydı Tamamla &amp; Modeli Eğit';
        if (window.lucide) lucide.createIcons();
    }
}

// ==========================================
// DASHBOARD CANLI YÜZ TESTİ & MODEL EĞİTİMİ
// ==========================================
let testStream = null;
async function toggleDashboardFaceTest() {
    const testArea = document.getElementById('dash-test-area');
    const video = document.getElementById('dash-test-video');
    const btn = document.getElementById('btn-test-face-toggle');
    if (!testArea || !video) return;

    if (testStream) {
        testStream.getTracks().forEach(t => t.stop());
        testStream = null;
        testArea.style.display = 'none';
        btn.innerHTML = '<i data-lucide="scan"></i> Canlı Yüz Tanıma Testi Yap';
    } else {
        testArea.style.display = 'block';
        btn.innerHTML = '<i data-lucide="camera-off"></i> Testi Sonlandır';
        testStream = await startWebcam(video);
    }
    if (window.lucide) lucide.createIcons();
}

async function runDashboardSingleVerify() {
    const video = document.getElementById('dash-test-video');
    const resultBox = document.getElementById('dash-test-result');
    if (!video || !testStream) {
        showToast('Lütfen önce test kamerasını başlatın.', 'warning');
        return;
    }

    playBiometricSound('scan');
    const base64Image = captureFrameFromVideo(video);

    try {
        const response = await fetch('/api/face-login/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image: base64Image })
        });
        const data = await response.json();

        if (resultBox) {
            resultBox.style.display = 'block';
            if (data.status === 'matched') {
                playBiometricSound('success');
                resultBox.className = 'alert alert-success';
                resultBox.innerHTML = `<strong>Eşleşti!</strong> Kimlik: ${data.user.full_name} | Güven Puanı: %${data.confidence}`;
            } else if (data.status === 'unknown') {
                playBiometricSound('error');
                resultBox.className = 'alert alert-danger';
                resultBox.innerHTML = `<strong>Tanınmadı!</strong> Güven Skoru: %${data.confidence || 0}`;
            } else {
                resultBox.className = 'alert alert-warning';
                resultBox.innerHTML = data.message || 'Yüz algılanamadı.';
            }
        }
    } catch (e) {
        showToast('Doğrulama testi hatası.', 'danger');
    }
}

async function triggerManualModelTraining() {
    showToast('OpenCV LBPH modeli yeniden eğitiliyor...', 'info');
    playBiometricSound('scan');

    try {
        const response = await fetch('/api/train-model/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });
        const data = await response.json();
        if (data.success) {
            playBiometricSound('success');
            showToast(data.message, 'success');
            setTimeout(() => window.location.reload(), 1500);
        } else {
            playBiometricSound('error');
            showToast(data.message || 'Model eğitimi başarısız oldu.', 'warning');
        }
    } catch (err) {
        showToast('Model eğitimi sırasında bağlantı hatası oluştu.', 'danger');
    }
}
