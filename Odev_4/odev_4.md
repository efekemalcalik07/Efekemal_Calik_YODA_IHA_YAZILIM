# ÖDEV 4 - OpenCV ile Görüntü İşleme Temelleri ve ROS Kavramları

**Ad Soyad:** Efekemal Çalık  
**Öğrenci No:** 24014036  

---

## BÖLÜM 4.1: OpenCV ve Görüntü İşleme Temelleri

Görüntü işleme, kameradan gelen pikselleri anlamlı verilere dönüştürme işidir. İHA'larda hedef tespiti, takip veya iniş alanı bulma gibi işlemler için Python tarafında en çok **OpenCV** (`cv2`) kütüphanesi kullanılır. Görüntüler bilgisayarda aslında piksel değerlerinden oluşan matrisler (NumPy dizileri) olarak tutulur; OpenCV de bu matrisler üzerinde hızlıca işlem yapmamızı sağlar.

### 1. Görüntü Okuma, Gösterme ve Yazma
* **`cv2.imread("resim.jpg")`:** Bilgisayardaki bir fotoğrafı okuyup piksel matrisi olarak programa alır. OpenCV renkleri varsayılan olarak RGB değil **BGR** (Mavi-Yeşil-Kırmızı) sırasıyla okur.
* **`cv2.imshow("Pencere Adi", resim)`:** Okunan veya işlenen görüntüyü ekranda bir pencerede gösterir.
* **`cv2.waitKey(0)`:** Pencerenin ekranda kalmasını sağlar. `0` verilirse bir tuşa basılana kadar bekler; `1` verilirse 1 milisaniye bekler (videolarda akışın devam etmesi için `1` kullanılır).
* **`cv2.destroyAllWindows()`:** Açık olan tüm OpenCV pencerelerini kapatır.
* **`cv2.imwrite("yeni.jpg", resim)`:** İşlediğimiz görüntüyü diske yeni bir dosya olarak kaydeder.

```python
import cv2

resim = cv2.imread("ornek.jpg")
cv2.imshow("Orijinal Goruntu", resim)
cv2.waitKey(0)
cv2.destroyAllWindows()
cv2.imwrite("kayit.jpg", resim)
```

### 2. Video İşleme
Video dediğimiz şey aslında saniyede belirli sayıda (örneğin 30 FPS) art arda gelen fotoğraflardan (frame) oluşur. OpenCV'de bir `while` döngüsü kurarak bu kareleri tek tek okuyup işleriz.
* **`cv2.VideoCapture(0)`:** Kamerayı veya bir video dosyasını açar. `0` bilgisayarın kendi kamerasını, dosya yolu yazmak ise kayıtlı bir videoyu açar.
* **`cap.read()`:** İki değer döndürür: `ret` (kare başarıyla okunduysa `True`) ve `frame` (o anki görüntü karesi).
* **`cap.release()`:** İş bitince kamerayı serbest bırakır.
* **`cv2.VideoWriter(...)`:** İşlenen kareleri yeni bir video dosyası olarak kaydetmek için kullanılır.

```python
import cv2

cap = cv2.VideoCapture(0)  # Web kamerasını aç

while True:
    ret, frame = cap.read()
    if not ret:
        break

    cv2.imshow("Kamera", frame)

    # 'q' tuşuna basınca döngüden çık
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
```

### 3. Temel Görüntü İşleme Teknikleri
* **Renk Uzayı Dönüşümü (`cv2.cvtColor`):** Görüntüyü BGR'dan gri tonlamaya (`cv2.COLOR_BGR2GRAY`) veya HSV uzayına (`cv2.COLOR_BGR2HSV`) çevirir. Gri tonlama tek kanallı olduğu için yüz/nesne tespitinde işlem yükünü ciddi şekilde azaltır; HSV ise renk takibinde ışık değişimlerinden daha az etkilenir.
* **Yeniden Boyutlandırma (`cv2.resize`):** Görüntünün çözünürlüğünü küçültmek veya büyütmek için kullanılır. Yüksek çözünürlüklü görüntüyü küçültmek FPS'i artırır.
* **Kırpma (Cropping):** Görüntü bir matris olduğu için doğrudan Python dilimleme (slicing) yöntemiyle yapılır: `kirpilmis = resim[y1:y2, x1:x2]`.
* **Bulanıklaştırma / Filtreleme (`cv2.GaussianBlur`):** Görüntüdeki gürültüyü (paraziti) azaltmak ve kenar tespitini daha temiz hale getirmek için kullanılır.
* **Kenar Tespiti (`cv2.Canny`):** Görüntüdeki keskin renk geçişlerini bularak nesnelerin dış hatlarını çıkarır.
* **Eşikleme (`cv2.threshold`):** Belirli bir parlaklık değerinin altındaki pikselleri siyah, üstündekileri beyaz yaparak görüntüyü sadeleştirir.
* **Çizim ve Metin Fonksiyonları:**
  * `cv2.rectangle(img, (x1, y1), (x2, y2), (0, 255, 0), 2)`: Tespit edilen nesnenin etrafına dikdörtgen (bounding box) çizer.
  * `cv2.circle(...)` ve `cv2.line(...)`: Merkez noktası işaretlemek veya hareket izi (trajectory) çizmek için kullanılır.
  * `cv2.putText(...)`: Ekrana koordinat, FPS veya süre gibi yazıları bastırır.

---

## BÖLÜM 4.2: Temel Görüntü İşleme Pratiği (Yüz Tespiti ve Takibi)

Bu uygulamada OpenCV ve Google MediaPipe BlazeFace (CNN) modeli birlikte kullanılarak gerçek zamanlı yüz tespiti yapılmaktadır. Tespit edilen yüzün etrafına bounding box çizilmekte, sol üst köşede merkez koordinatları yazdırılmakta, `deque(maxlen=60)` yapısı ile son 60 merkez noktası birleştirilerek hareket izi gösterilmekte ve sağ üst köşede yüzün ekranda kalma süresi saniye cinsinden tutulmaktadır (yüz kaybolduğunda sayaç ve iz sıfırlanır).

```python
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

  # --- YÜZ TESPİT EDİLDİYSSE ---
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
```

---

## BÖLÜM 4.3: ROS (Robot Operating System) Temel Kavramları

### 1. ROS Nedir ve Nasıl Çalışır?
ROS, adında "İşletim Sistemi" geçse de aslında Windows veya Linux gibi tek başına bir işletim sistemi değildir. Genellikle Linux (Ubuntu) üzerinde çalışan, robot yazılımlarını modüler bir şekilde geliştirmemizi sağlayan bir **yazılım çatısı (framework)** ve haberleşme altyapısıdır.

Çalışma mantığı "böl ve yönet" gibidir: Robotun bütün kodlarını (kamera okuma, motor sürme, haritalama, hedef takibi) tek bir devasa dosyanın içine yazmak yerine küçük parçalara bölersin. ROS, bu parçaların birbiriyle hızlı, düzenli ve sorunsuz haberleşmesini sağlar. Bir parça çökse bile diğerleri çalışmaya devam edebilir.

### 2. ROS'un Temel Bileşenleri ve Etkileşimleri
* **Node (Düğüm):** Tek bir görevi yerine getiren çalıştırılabilir program parçalarıdır. Örneğin kameradan görüntü alan bir node, bu görüntüde nesne bulan başka bir node, motora komut gönderen ayrı bir node olur.
* **Topic (Konu):** Node'ların birbiriyle sürekli veri alışverişi yaptığı haberleşme kanallarıdır (bir radyo frekansı gibi düşünülebilir). Tek yönlü ve sürekli akan veriler (kamera görüntüsü, GPS konumu, hız vb.) için kullanılır.
* **Publisher (Yayıncı) ve Subscriber (Abone):** Topic üzerinden veriyi gönderen node'a **Publisher**, o topic'i dinleyip veriyi alan node'a **Subscriber** denir. Örneğin kamera node'u `/kamera/goruntu` topic'ine yayın yapar, görüntü işleme node'u bu topic'e abone olup kareleri alır.
* **Service (Servis):** Sürekli veri akışı yerine **istek-cevap (request-response)** mantığıyla çalışır. Bir node diğerine anlık bir soru sorar veya kısa bir işlem ister, karşı taraf işlemi yapıp sonucu döndürür (örneğin uçağı "arm" etmek veya uçuş modunu değiştirmek).
* **Action (Eylem):** Servislere benzer ama **uzun süren görevler** için kullanılır. Görev devam ederken anlık geri bildirim (feedback) verir ve gerekirse görev yarıda iptal edilebilir. Örneğin İHA'ya "şu koordinata git" dediğinde giderken ne kadar yol kaldığını bildirir, acil durumda iptal edilebilir.
* **Parameter (Parametre):** Node'ların çalışma ayarlarını (örneğin PID katsayıları, kamera çözünürlüğü, maksimum hız limiti) kodun içine gömmeden dışarıdan tutmamızı ve değiştirmemizi sağlayan yapılandırma değerleridir.

### 3. ROS 1 ve ROS 2 Arasındaki Temel Farklar
* **Merkezi Yapı (Master) vs. Dağıtık Yapı (DDS):** ROS 1'de tüm haberleşmeyi yöneten `roscore` (ROS Master) adında merkezi bir birim vardır; bu çökerse tüm sistemin haberleşmesi kopar. ROS 2'de merkezi yapı kaldırılmıştır, yerine endüstri standardı **DDS (Data Distribution Service)** gelir; node'lar birbirini otomatik bulur ve tek bir arıza noktası yoktur.
* **Gerçek Zamanlı (Real-Time) ve Güvenlik:** ROS 1 gerçek zamanlı sistemler ve siber güvenlik düşünülmeden tasarlanmıştır. ROS 2'de gerçek zamanlı çalışma desteği, veri şifreleme ve yetkilendirme özellikleri doğrudan bulunur.
* **İşletim Sistemi ve Dil Desteği:** ROS 1 ağırlıklı olarak Linux ve eski sürümlerde Python 2 odaklıdır (son sürüm Noetic ile Python 3 geldi). ROS 2 ise Linux, Windows ve macOS üzerinde çalışır; tamamen modern Python 3 ve güncel C++ standartlarını destekler.
* **Ağ ve Çoklu Robot Desteği:** ROS 2, zayıf kablosuz bağlantılarda ve birden fazla robotun (sürü İHA gibi) birlikte çalışmasında QoS (Quality of Service) ayarlarıyla çok daha kararlıdır.

### 4. ROS'un Robotik Projelerinde Yaygın Kullanım Alanları
* **Otonom Kara Araçları ve Mobil Robotlar:** LIDAR ve kamera verileriyle haritalama (SLAM), engel aşma ve rota planlama.
* **Endüstriyel Robot Kolları:** Ters kinematik hesaplamaları ve hassas kavrama/yerleştirme görevleri (MoveIt kütüphanesi ile).
* **Simülasyon Ortamları:** Gerçek donanımı riske atmadan Gazebo gibi 3D fizik simülatörlerinde algoritmaların test edilmesi.
* **Çoklu Robot Sistemleri:** Depo lojistik robotları veya sürü halinde çalışan otonom sistemlerin koordinasyonu.

### 5. ROS'un İHA Projelerindeki Rolü
İHA'larda uçuş kontrol kartı (Pixhawk vb.) sadece uçağı havada dengede tutmakla ilgilenir; ağır görüntü işleme ve karar verme işlerini görev bilgisayarı (Nvidia Jetson, Raspberry Pi) yapar. ROS tam bu noktada görev bilgisayarının ana yazılım omurgasını oluşturur:
* **Modüler Otonomi:** Kamera okuma, OpenCV/YOLO ile hedef tespiti, takip algoritması ve rota planlama ayrı node'lar halinde paralel çalışır.
* **Otopilot Haberleşmesi:** **MAVROS** (veya PX4 tarafında uXRCE-DDS) köprüsü sayesinde ROS topic'leri MAVLink mesajlarına çevrilir. Böylece görev bilgisayarı otopilottan anlık konum, hız, batarya bilgisini alır ve karşılığında uçağa hedefe yönelme/gitme komutları gönderir.
* **Uçuş Öncesi Simülasyon (SITL):** ArduPilot veya PX4 simülasyonu Gazebo ve ROS ile bağlanarak yazılan otonom görev kodları gerçek uçuşa çıkmadan önce bilgisayarda güvenle test edilir.

---

## BÖLÜM 4.4: Kaynakça

1. **Electrobrains:** 3 Saatte OpenCV ile Görüntü İşleme Öğren — [https://www.youtube.com/watch?v=ps2Nxf2029Y](https://www.youtube.com/watch?v=ps2Nxf2029Y)
2. **OpenCV Python Eğitimi:** YouTube Eğitim Videosu — [https://youtu.be/oXlwWbU8120](https://youtu.be/oXlwWbU8120)
3. **Hank-Tsou:** Computer Vision OpenCV Python Tutorial Serisi — [https://github.com/Hank-Tsou/Computer-Vision-OpenCV-Python/tree/master](https://github.com/Hank-Tsou/Computer-Vision-OpenCV-Python/tree/master)
4. **OpenCV Resmi Dokümantasyonu:** [https://docs.opencv.org/](https://docs.opencv.org/)
5. **ROS 2 Resmi Dokümantasyonu:** [https://docs.ros.org/](https://docs.ros.org/)