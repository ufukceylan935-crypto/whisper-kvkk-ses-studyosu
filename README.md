<img width="1891" height="756" alt="Ekran görüntüsü 2026-12-29 155233" src="https://github.com/user-attachments/assets/8f4fd83f-d2f0-4577-957e-2b3b095b6587" />
# Whisper Studio — %100 Yerel Türkçe Ses/Video Çözümleyici & KVKK Ses Sansürleme Stüdyosu

Whisper Studio, harici API'ye bağlanmadan, tamamen yerel ortamda çalışan Türkçe ses ve video dosyalarının deşifre (speech-to-text) işlemini yapan, akıllı not özeti üreten ve KVKK (Kişisel Verilerin Korunması Kanunu) kapsamında hassas verileri maskeleyen bir masaüstü uygulamasıdır.

## Özellikler

### 🎤 Ses & Video Çözümleme
- MP3, WAV, M4A, OGG, MP4, MKV, WebM formatlarını destekler
- [faster-whisper](https://github.com/guyskk/faster-whisper) (Small / Base model) ile yerel çözümleme
- Kelime bazlı zaman damgaları (word-level timestamps)
- Türkçe dil desteği optimizasyonu

### 📝 Akıllı Notlar & Özet
- Otomatik toplantı özeti üretimi
- Ana başlıkların çıkarılması
- Eylem maddelerinin tespiti
- TXT, SRT, MD, DOCX ve PDF dışa aktarma seçenekleri

### 🔒 KVKK Kişisel Veri Koruması
- **Metin maskeleme:** Ad Soyad, Telefon Numarası, TCKN, E-posta adresleri otomatik olarak `[AD SOYAD GİZLENDİ]`, `[TELEFON GİZLENDİ]`, `[TCKN GİZLENDİ]`, `[E-POSTA GİZLENDİ]` ile maselenir
- **Ses sansürleme:** Hassas kelimelerin söylendiği zaman aralıkları 1000 Hz bip tonu ile değiştirilir; orijinal PCM örnekleri sıfırlanarak hassas konuştuğu kesimler tamamen kaldırılır (hiçbir hassas ses kalmaz)
- Sansürlü ses dosyasını WAV olarak indirebilme

### 🎙️ Canlı Mikrofon Kaydı (Yeni)
- Tarayıcı üzerinden doğrudan mikrofonla ses kaydı (MediaRecorder API)
- Canlı süre sayacı ve ses seviyesi göstergesi
- Kayıt bittiğinde otomatik olarak dosya adıyla (`canli_kayit_YYYYMMDD_HHMM.webm`) çözümlemeye gönderilme
- Mikrofon izni reddedildiğinde veya cihaz bulunamadığında anlaşılır Türkçe hata mesajı

### 📁 Kayıt Arşivi
- Tüm çözümlenmiş kayıtların listelenmesi
- Akıllı kelime arama (dosya adı, deşifre metni, özet üzerinden)
- Kayıt silme (onaylı)
- Kayıtlarda 29.12.2026 14:30 formatında okunaklı tarih gösterimi

## Klasör Yapısı

```
Whisper-Studio/
├── app.py                      # Flask web sunucusu ve API endpoint'leri
├── baslat.py                   # Sıfır kurulum başlatıcı (venv + requirements + sunucu)
├── requirements.txt            # Python bağımlılıkları
├── .gitignore                  # Git yoksayma listesi
├── README.md                   # Bu dosya
├── kvkk_test_kaydi.mp3         # Örnek KVKK test kaydı (TCKN + Telefon)
├── ornek_toplanti.mp3          # Örnek toplantı kaydı
├── uploads/.gitkeep            # Yüklenen dosyalar klasörü (Git'de boş)
├── services/
│   ├── transcribe_service.py   # Whisper çözümleme ve WAV dönüştürme
│   ├── notes_service.py        # Akıllı not ve özet üretimi
│   ├── export_service.py       # TXT/SRT/MD/DOCX/PDF dışa aktarma
│   └── kvkk_audio_service.py   # KVKK metin maskeleme ve ses sansürleme
├── static/
│   ├── app.js                  # Frontend mantığı (kayıt, arama, silme, dışa aktarma)
│   └── styles.css              # Arayüz stilleri
└── templates/
    └── index.html              # Ana arayüz şablonu
```

## Kurulum

Sıfırdan bir bilgisayarda çalıştırmak için tek komut yeterlidir:

```bash
python baslat.py
```

`baslat.py` şunları otomatik yapar:

1. Sanal ortam (`venv/`) oluşturur (yoksa)
2. `requirements.txt` içindeki tüm bağımlılıkları yükler
3. Flask sunucusunu `http://127.0.0.1:5001` adresinde başlatır
4. Varsayılan tarayıcıda uygulama sayfasını açar

### Gereksinimler

- Python 3.8+
- İnternet bağlantısı (ilk kurulum sırasında paket indirme için)

## Kullanım

1. `python baslat.py` komutuyla sunucuyu başlatın
2. Tarayıcıda `http://127.0.0.1:5001` adresini açın
3. Ses veya video dosyasını yükleyin ya da "🎙️ Mikrofonla Kaydet" ile doğrudan kaydedin
4. "Çözümlemeye Başla" butonuna tıklayın
5. Sonuçları inceleyin ve TXT, SRT, MD, DOCX veya PDF olarak indirin
6. KVKK maskelemeyi etkinleştirmek için sağdaki toggle'i açın
7. Sansürlü ses dosyasını "🔇 Sansürlü Ses İndir (.wav)" ile indirebilirsiniz

## KVKK Güvenlik Mimarisi

### Metin Maskeleme
Çözümleme sonrası metin içinde şu hassas desenler tespit edilir ve koruma etiketleriyle değiştirilir:

| Desen | Tespit Yöntemi | Maskeleme |
|-------|---------------|-----------|
| Ad Soyad | Büyük harfli kelime grupları (NER) | `[AD SOYAD GİZLENDİ]` |
| Telefon Numarası | Regex + bağlamsal anahtar kelimeler | `[TELEFON GİZLENDİ]` |
| TCKN (11 haneli) | Regex + "T.C.", "kimlik" gibi bağlam | `[TCKN GİZLENDİ]` |
| E-posta | Regex desen | `[E-POSTA GİZLENDİ]` |

### Ses Sansürleme
Hassas kelimelerin söylendiği zaman aralıkları `find_sensitive_intervals()` ile hesaplanır. `censor_audio()` şu adımları izler:

1. Orijinal ses dosyası PyAV ile 16 kHz mono WAV'a dönüştürülür
2. Hassas aralıktaki tüm PCM örnekleri sıfırlanır (`b"\x00"` ile yazılır)
3. Aynı aralığa 1000 Hz sine dalgası (bip tonu) yazılır
4. Sonuç WAV olarak dışa aktarılır

Bu sayede hassas konuşma tamamen kaldırılır; bip tonunun altında orijinal ses kalmaz.

## Teknoloji Yığınlığı

- **Backend:** Flask, Python 3
- **Çözümleme:** faster-whisper, PyAV, imageio-ffmpeg
- **Ses İşleme:** pydub
- **Dışa Aktarma:** python-docx, PyMuPDF
- **Frontend:** Vanilla JavaScript, MediaRecorder API, HTML5/CSS3

## Lisans

Bu proje kişisel ve kurumsal kullanım için ücretsizdir.

---

*Whisper Studio — Tamamen yerel, güvenli ve Türkçe odaklı ses çözümleme stüdyosu.*
