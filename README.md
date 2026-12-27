# DriveGuard AI
**Akıllı sürücü davranışları izleme ve uyarı sistemi** — Üniversite projesi, yerel çalışan prototip.

## Kurulum (Windows)
Python 3.11 veya 3.12 önerilir. Python 3.13 kullanıyorsanız PyTorch paket uyumluluğunu kontrol edin. İnternet bağlantısı ilk kütüphane kurulumu için gerekir. ZIP dosyasını normal bir klasöre çıkarın (OneDrive senkronizasyonu yerine yerel klasör tercih edilebilir).

1. `models/` içine kendi bilgisayarınızdaki `face_detection_yunet_2023mar.onnx` dosyasını kopyalayın. Diğer iki model ZIP içinde bulunur. YuNet resmi kaynak: https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet
2. VS Code ile klasörü açın. `setup.bat` çalıştırın veya terminalde aşağıdaki komutları kullanın:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe test_models.py
.\.venv\Scripts\python.exe main.py
```

Sonraki açılışlarda `start.bat` yeterli. Tarayıcıdan http://127.0.0.1:8000 adresine gidin. Uygulamayı terminalde Ctrl+C ile kapatın. PowerShell aktivasyon politikası gerekmez. `python` komutu çalışmazsa Python kurulumunu/PATH ayarını kontrol edin. Kamera kullanılmadan demo modu çalışır; demo kayıtları SQLite'a yazılmaz.

## Özellikler
- Tek kamera, YOLO11n davranış tahmini, YuNet yüz bulma, SFace yüz vektörü ve yerel eşleştirme.
- Canlı görüntü, model güveni, işleme hızı, süre tabanlı olay doğrulaması, tarayıcıdan sesli uyarı (ses açık ve tarayıcı sekmesi çalışıyor olmalı).
- SQLite sürücü, oturum ve olay kayıtları; filtre, CSV dışa aktarma ve olay dağılımı.
- Sürücü kaydı: gerçek izlemeyi başlatın, yalnızca kaydolacak gönüllü kişinin yüzü kamerada olsun, Sürücüler sayfasından adını ve açık onayını girin. Fotoğraf saklanmaz; 128 boyutlu biyometrik vektör saklanır. Silme işlemi olayları anonimleştirir. Eşleşme eşiği 0.50 ve ikinci adaya fark 0.08 başlangıç varsayımlarıdır, doğrulanmış performans değerleri değildir.
- Ayarlar: kamera numarası, güven eşiği, CPU veya CUDA. CPU varsayılan; GPU için uyumlu CUDA PyTorch kurulumu ayrıca gerekebilir. Kamera indeksini 0, 1, 2 şeklinde deneyin.
- Demo: canlı sayfadaki Demo modu ve senaryo düğmeleri ile uyarı sürelerini test edin.

## Mimari
`main.py` → FastAPI (`app/main.py`) → Monitor worker (`app/monitor.py`) → Vision (`app/vision.py`) → RuleEngine (`app/rules.py`) → SQLite (`app/db.py`). Tarayıcı statik HTML/CSS/JS arayüzü kullanır; Node kurulumu gerekmez. Kamera tarayıcı değil, Python'un çalıştığı bilgisayardadır. Tek yerel kullanıcı ve tek süreç için tasarlanmıştır; internet üzerinden yayınlamayın. Auth/TLS yoktur, DB şifreli değildir. Verileri paylaşmadan önce kişisel bilgileri silin.

### Model sınıfları ve olay kuralları
| Sınıf | Olay için kesintisiz süre |
|---|---|
| Distracted | 2 s |
| Drowsy | 2 s |
| Drinking, Eating, PhoneUse, Smoking | 1.5 s |
| SafeDriving | Yalnızca tahmin etiketi |
| Seatbelt | Anlamı eğitim etiketleriyle doğrulanana kadar yalnızca tahmin etiketi |

Her sürekli olay bir kez kaydedilir; sınıf kaybolursa yeni olay başlayabilir. 2.5 saniyeyi aşan kare boşluğu süre takibini sıfırlar. Model hiçbir şey algılamazsa güvenli sürüş varsayılmaz. Birden fazla yüz veya düşük/kararsız benzerlikte kimlik bilinmiyor olarak değerlendirilir. Tek yüzün gerçekten sürücüye ait olduğu garanti edilmez; kamerayı yalnızca sürücüye yöneltin. Yüz fotoğrafı ile kandırılabilir (canlılık kontrolü yoktur). Bu eşleştirme kimlik doğrulaması değildir. Gerçek trafikte kullanmayın; park edilmiş araçta veya masa başında test edin. Model hata oranları, gecikme ve gerçek video doğruluğu değerlendirilmelidir. Bu bir sertifikalı güvenlik sistemi değildir.

## Test
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe test_models.py
```
İlk komut karar kuralları, SQLite, yüz vektörü eşleştirme ve demo akışını kontrol eder. İkinci komut gerçek üç modeli yükler ve sentetik görüntü ile basit çıkarım yapar; gerçek doğruluğu ölçmez.

## Git / GitHub
```powershell
git init
git add .
git commit -m "Initial DriveGuard AI prototype"
```
GitHub'da boş repo oluşturun, `git remote add origin <repo-url>` ve `git push -u origin main` (gerekirse önce `git branch -M main`). `.venv`, model ağırlıkları, SQLite dosyaları ve cache dışlanır. Model ağırlıklarını paylaşmadan önce eğitim verisi/model lisanslarını kontrol edin. Ultralytics lisans bilgisi: https://www.ultralytics.com/license . YuNet/SFace kaynakları ve lisansları: https://github.com/opencv/opencv_zoo . GitHub'a otomatik yükleme yapılmamıştır.

## Referanslar
- https://docs.ultralytics.com/modes/predict/
- https://docs.opencv.org/4.x/d0/dd4/tutorial_dnn_face.html
- https://ui.shadcn.com/blocks/dashboard (arayüz yaklaşımı: sade yan menü, ölçümler ve kayıt tablosu; özgün HTML/CSS uygulaması)
