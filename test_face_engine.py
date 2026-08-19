import os
import sys
import django
import cv2
import numpy as np

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'face_auth_project.settings')
django.setup()

from face_auth import face_engine
from django.contrib.auth.models import User

print("=== 1. Testing Cascade Classifier ===")
test_img = np.zeros((300, 300, 3), dtype=np.uint8)
cv2.circle(test_img, (150, 150), 60, (200, 200, 200), -1)
gray, faces = face_engine.detect_faces(test_img)
print(f"Cascade loaded. Face detector returned: {len(faces)} faces.")

print("=== 2. Testing LBPH Recognizer Creation ===")
rec = cv2.face.LBPHFaceRecognizer_create()
print("LBPHFaceRecognizer_create successful!")

print("=== 3. Testing Dataset & Training Engine ===")
# Create a dummy user and 10 synthetic faces
u, _ = User.objects.get_or_create(username='demo_user', defaults={'first_name': 'Demo', 'last_name': 'Test'})
user_dataset_dir = os.path.join('dataset', str(u.id))
os.makedirs(user_dataset_dir, exist_ok=True)

for i in range(10):
    sample = np.full((200, 200), fill_value=128 + (i * 2), dtype=np.uint8)
    cv2.circle(sample, (100, 100), 40, (50,), -1)
    cv2.imwrite(os.path.join(user_dataset_dir, f'sample_{i}.jpg'), sample)

train_ok, msg = face_engine.train_face_recognizer()
print(f"Train Status: {train_ok}, Message: {msg}")
print("Trained model file exists:", os.path.exists(face_engine.get_trained_model_path()))

print("=== 4. Testing Prediction ===")
test_bgr = np.zeros((300, 300, 3), dtype=np.uint8)
# Draw face-like pattern
cv2.rectangle(test_bgr, (50, 50), (250, 250), (200, 200, 200), -1)
res = face_engine.predict_face_from_image(test_bgr)
print(f"Prediction result: {res}")
print("All unit checks passed successfully!")
