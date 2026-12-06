from collections import deque
import os
import time
import urllib.request
import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# 0. Model dosyasını betiğin bulunduğu klasörde kontrol et, yoksa otomatik indir
base_dir = os.path.dirname(os.path.abspath(__file__))
model_path = os.path.join(base_dir, "blaze_face_short_range.tflite")

if not os.path.exists(model_path):
  print("Model indiriliyor...")
  urllib.request.urlretrieve(
      "https://storage.googleapis.com/mediapipe-models/face_detector/blaze_face_short_range/float16/1/blaze_face_short_range.tflite",
      model_path,
  )
  print("Model hazir!")

# 1. Google MediaPipe BlazeFace (CNN) modelini yükle
base_options = python.BaseOptions(model_asset_path=model_path)
options = vision.FaceDetectorOptions(
    base_options=base_options, min_detection_confidence=0.6
)
detector = vision.FaceDetector.create_from_options(options)

# 2. Son 60 merkez noktayı hafızada tutacak sabit boyutlu kuyruk
points = deque(maxlen=60)
start_time = None

cap = cv2.VideoCapture(0)

while True:
  ret, frame = cap.read()
  if not ret:
    break

  frame = cv2.flip(frame, 1)
  h_frame, w_frame, _ = frame.shape

  # MediaPipe için görüntüyü BGR'dan RGB'ye ve mp.Image formatına çevir
  rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
  mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

  # CNN modeli ile yüz tespiti yap
  detection_result = detector.detect(mp_image)

  # --- YÜZ TESPİT EDİLDİYSE ---
  if detection_result.detections:
    if start_time is None:
      start_time = time.time()

    # İlk tespit edilen yüzün bounding box değerlerini al
    bbox = detection_result.detections[0].bounding_box
    x, y, w, h = bbox.origin_x, bbox.origin_y, bbox.width, bbox.height

    # Bounding Box (Dikdörtgen) çiz
    cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

    # Merkez koordinatlarını hesapla ve listeye ekle
    cx = x + w // 2
    cy = y + h // 2
    points.append((cx, cy))
    cv2.circle(frame, (cx, cy), 4, (0, 0, 255), -1)

    # Sol üst köşeye merkez koordinatını yazdır
    cv2.putText(
        frame,
        f"Merkez: ({cx}, {cy})",
        (15, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (255, 0, 0),
        2,
    )

    # Geçen süreyi hesapla ve sağ üst köşeye yazdır
    elapsed_time = time.time() - start_time
    cv2.putText(
        frame,
        f"Sure: {elapsed_time:.1f} sn",
        (w_frame - 180, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 165, 255),
        2,
    )

  # --- YÜZ EKRANDAN KAYBOLDUYSA ---
  else:
    start_time = None
    points.clear()
    cv2.putText(
        frame,
        "Yuz Tespit Edilemedi",
        (15, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 0, 255),
        2,
    )
    cv2.putText(
        frame,
        "Sure: 0.0 sn",
        (w_frame - 180, 35),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 165, 255),
        2,
    )

  # Son 60 merkez noktasını çizgilerle birleştir (Hareket İzi)
  for i in range(1, len(points)):
    if points[i - 1] is None or points[i] is None:
      continue
    cv2.line(frame, points[i - 1], points[i], (0, 255, 255), 2)

  cv2.imshow("1", frame)

  if cv2.waitKey(1) & 0xFF == ord("q"):
    break

cap.release()
cv2.destroyAllWindows()
