import os
import cv2
import numpy as np
import base64
import json
from pathlib import Path
from PIL import Image
import io
from django.conf import settings

# Haar Cascade dosya yolu (yerel dosya öncelikli)
LOCAL_CASCADE = os.path.join(os.path.dirname(__file__), 'cascades', 'haarcascade_frontalface_default.xml')
if os.path.exists(LOCAL_CASCADE):
    CASCADE_PATH = LOCAL_CASCADE
elif hasattr(cv2, 'data') and os.path.exists(os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml')):
    CASCADE_PATH = os.path.join(cv2.data.haarcascades, 'haarcascade_frontalface_default.xml')
else:
    CASCADE_PATH = LOCAL_CASCADE

face_cascade = cv2.CascadeClassifier(CASCADE_PATH)

def get_trained_model_path():
    os.makedirs(settings.MODELS_DIR, exist_ok=True)
    return os.path.join(settings.MODELS_DIR, 'face_trained_model.yml')

def get_label_map_path():
    os.makedirs(settings.MODELS_DIR, exist_ok=True)
    return os.path.join(settings.MODELS_DIR, 'label_map.json')

def decode_base64_image(base64_str):
    """
    Base64 veri formatındaki görüntüyü OpenCV BGR formatına dönüştürür.
    """
    if ',' in base64_str:
        base64_str = base64_str.split(',')[1]
    
    img_bytes = base64.b64decode(base64_str)
    np_arr = np.frombuffer(img_bytes, np.uint8)
    image = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    return image

def encode_image_base64(image_np):
    """
    OpenCV BGR görüntüsünü Base64 formatına dönüştürür.
    """
    _, buffer = cv2.imencode('.jpg', image_np)
    return base64.b64encode(buffer).decode('utf-8')

def detect_faces(image_bgr):
    """
    Görüntüdeki yüzleri tespit eder.
    Dönen değer: (gray_image, list_of_faces [(x, y, w, h)])
    """
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(60, 60),
        flags=cv2.CASCADE_SCALE_IMAGE
    )
    return gray, faces

def preprocess_face(gray_face, target_size=(200, 200)):
    """
    Yüz görüntüsünü standart boyuta getirir ve Histogram Eşitleme (CLAHE) uygular.
    """
    # Histogram Eşitleme ile ışık dengesizliklerini giderme
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    equalized = clahe.apply(gray_face)
    # Standart boyuta yeniden boyutlandırma
    resized = cv2.resize(equalized, target_size, interpolation=cv2.INTER_AREA)
    return resized

def save_face_samples(user_id, image_list):
    """
    Kullanıcıya ait gelen base64 görüntü listesindeki yüzleri ayıklar ve dataset klasörüne kaydeder.
    """
    user_dataset_dir = os.path.join(settings.DATASET_DIR, str(user_id))
    os.makedirs(user_dataset_dir, exist_ok=True)
    
    saved_count = 0
    for idx, b64_img in enumerate(image_list):
        image = decode_base64_image(b64_img)
        if image is None:
            continue
        
        gray, faces = detect_faces(image)
        if len(faces) == 0:
            # Doğrudan gri tonlama ile kullan
            h, w = gray.shape
            cx, cy = w // 2, h // 2
            size = min(w, h) // 2
            crop = gray[max(0, cy - size):min(h, cy + size), max(0, cx - size):min(w, cx + size)]
            if crop.size > 0:
                face_processed = preprocess_face(crop)
            else:
                face_processed = preprocess_face(gray)
        else:
            # En büyük yüzü seç
            x, y, w, h = max(faces, key=lambda b: b[2] * b[3])
            face_crop = gray[y:y+h, x:x+w]
            face_processed = preprocess_face(face_crop)
            
        file_path = os.path.join(user_dataset_dir, f'face_{user_id}_{idx}_{saved_count}.jpg')
        cv2.imwrite(file_path, face_processed)
        saved_count += 1
        
    return saved_count

def train_face_recognizer():
    """
    Dataset klasöründeki tüm yüz örneklerini toplayıp LBPH modelini eğitir ve kaydeder.
    """
    dataset_dir = settings.DATASET_DIR
    if not os.path.exists(dataset_dir):
        return False, "Dataset klasörü bulunamadı."
        
    face_samples = []
    ids = []
    
    user_folders = [f for f in os.listdir(dataset_dir) if os.path.isdir(os.path.join(dataset_dir, f))]
    if not user_folders:
        return False, "Eğitilecek kayıtlı yüz örneği bulunamadı."
        
    for user_folder in user_folders:
        try:
            user_id = int(user_folder)
        except ValueError:
            continue
            
        folder_path = os.path.join(dataset_dir, user_folder)
        image_files = [f for f in os.listdir(folder_path) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
        
        for img_name in image_files:
            img_path = os.path.join(folder_path, img_name)
            img = cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
            if img is not None:
                # 200x200 garantile
                if img.shape != (200, 200):
                    img = cv2.resize(img, (200, 200))
                face_samples.append(img)
                ids.append(user_id)
                
    if len(face_samples) == 0:
        return False, "Yüz örneği bulunamadı."
        
    # LBPH Recognizer oluştur ve eğit
    try:
        recognizer = cv2.face.LBPHFaceRecognizer_create(
            radius=1,
            neighbors=8,
            grid_x=8,
            grid_y=8,
            threshold=100.0
        )
        recognizer.train(face_samples, np.array(ids))
        
        model_path = get_trained_model_path()
        recognizer.write(model_path)
        return True, f"{len(face_samples)} yüz örneği ve {len(set(ids))} kullanıcı ile model başarıyla eğitildi."
    except Exception as e:
        return False, f"Model eğitimi sırasında hata: {str(e)}"

def predict_face_from_image(image_bgr, confidence_threshold=70.0):
    """
    Gelen BGR görüntüsünde yüz tespiti yapar ve eğitilmiş LBPH modeli ile doğrular.
    
    LBPH Mantığı:
    - distance değeri 0'a ne kadar yakınsa eşleşme o kadar güçlüdür.
    - distance > 75-80 ise genellikle tanınmayan kişidir.
    - Güven Puanı (%) = max(0, min(100, round(100 - (distance * 0.9))))
    """
    model_path = get_trained_model_path()
    if not os.path.exists(model_path):
        return {
            "status": "no_model",
            "message": "Sistemde eğitilmiş bir yüz modeli bulunmuyor. Lütfen önce yüz kaydı yapın.",
            "user_id": None,
            "confidence": 0,
            "box": None
        }
        
    gray, faces = detect_faces(image_bgr)
    if len(faces) == 0:
        return {
            "status": "no_face",
            "message": "Kamerada yüz algılanamadı. Lütfen yüzünüzü kadraja hizalayın.",
            "user_id": None,
            "confidence": 0,
            "box": None
        }
        
    # En büyük yüzü al
    x, y, w, h = max(faces, key=lambda b: b[2] * b[3])
    face_crop = gray[y:y+h, x:x+w]
    processed_face = preprocess_face(face_crop)
    
    try:
        recognizer = cv2.face.LBPHFaceRecognizer_create()
        recognizer.read(model_path)
        
        user_id, distance = recognizer.predict(processed_face)
        
        # Güven yüzdesi hesabı: Mesafe azaldıkça güven artar.
        # Örneğin: mesafe 30 -> %75 güven, mesafe 15 -> %88 güven, mesafe 75 -> %35 güven
        confidence = max(0.0, min(100.0, round(100.0 - (distance * 0.85), 1)))
        
        # Eşik kontrolü (Mesafe 70'ten küçük ve güven >= 45 ise eşleşti)
        if distance <= 72.0 and confidence >= 40.0:
            return {
                "status": "matched",
                "message": "Yüz başarıyla doğrulandı.",
                "user_id": int(user_id),
                "confidence": confidence,
                "distance": round(float(distance), 2),
                "box": [int(x), int(y), int(w), int(h)]
            }
        else:
            return {
                "status": "unknown",
                "message": "Yüz tanınamadı veya kayıtlı kullanıcılarla eşleşmedi.",
                "user_id": None,
                "confidence": confidence,
                "distance": round(float(distance), 2),
                "box": [int(x), int(y), int(w), int(h)]
            }
            
    except Exception as e:
        return {
            "status": "error",
            "message": f"Yüz tanıma motoru hatası: {str(e)}",
            "user_id": None,
            "confidence": 0,
            "box": [int(x), int(y), int(w), int(h)]
        }
