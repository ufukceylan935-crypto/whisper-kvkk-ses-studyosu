import re
import json
from pydub import AudioSegment
import imageio_ffmpeg


TURKISH_STOPWORDS = {
    "ve", "veya", "ama", "fakat", "ancak", "fakat", "çünkü", "diye",
    "için", "ile", "bir", "bu", "şu", "o", "bunlar", "şunlar", "onlar",
    "ben", "sen", "biz", "siz", "beni", "seni", "bize", "size", "bizleri",
    "merhaba", "günaydın", "iyi akşamlar", "iyi geceler", "hoşça kal",
    "güle güle", "tamam", "peki", "tamamdır", "evet", "hayır", "bilmiyorum",
    "anlıyorum", "anlamıyorum", "şey", "şeyler", "şeyi", "şeyde", "şeyden",
    "bu", "şu", "o", "bunun", "şunun", "onun", "buna", "şuna", "ona",
    "bunda", "şunda", "onda", "bunları", "şunları", "onları", "bunlardan",
    "şunlardan", "onlardan", "birkaç", "bazı", "çoğu", "hepsi", "hiç",
    "hiçbir", "belli", "belirli", "farklı", "farklılar", "diğer",
    "diğerleri", "diğerine", "diğerlerinden", "çok", "az", "fazla",
    "daha", "en", "en çok", "en az", "çok fazla", "bir miktar",
    "birkaç tane", "bir şey", "bir şeyler", "bir yer", "bir zaman",
    "bir gün", "bir ay", "bir yıl", "bir saat", "bir dakika", "bir saniye",
    "toplantı", "toplantıları", "toplantıyı", "toplantıda", "toplantıdan",
    "toplantıya", "toplantılar", "toplantıları", "toplantılarımız",
    "toplantınız", "toplantılarınız", "toplantılarımız", "toplantınız",
    "toplantıları", "toplantımız", "toplantıların", "toplantıların",
    "karar", "kararları", "kararı", "kararda", "karardan", "karara",
    "kararlar", "kararlarımız", "kararınız", "kararlarınız", "kararlarımız",
    "kararımız", "kararların", "kararlarının", "geliştirme", "geliştirmeyi",
    "geliştirmede", "geliştirmeden", "geliştirmeler", "modül", "modülü",
    "modülleri", "modülle", "modülden", "modüller", "modüllerin",
    "test", "testi", "testte", "testten", "teste", "testler", "testleri",
    "testimiz", "testiniz", "testleriniz", "testlerimiz", "testlerin",
    "testlerinin", "rapor", "raporu", "raporları", "raporla", "raporlar",
    "raporların", "raporlarını", "raporlarımız", "raporunuz", "raporlarınız",
    "raporlarımız", "raporumuz", "raporların", "raporlarının", "bütçe",
    "bütçeyi", "bütçede", "bütçeden", "bütçeye", "bütçeler", "bütçeleri",
    "bütçemiz", "bütçeniz", "bütçeleriniz", "bütçelerimiz", "bütçelerin",
    "bütçelerinin", "sunucu", "sunucuyu", "sunucuda", "sunucudan", "sunucuya",
    "sunucular", "sunucuları", "sunucumuz", "sunucunuz", "sunucularınız",
    "sunucularımız", "sunucuların", "sunucularının", "maliyet", "maliyeti",
    "maliyetlerde", "maliyetlerden", "maliyetlere", "maliyetler", "maliyetleri",
    "maliyetimiz", "maliyetiniz", "maliyetleriniz", "maliyetlerimiz",
    "maliyetlerin", "maliyetlerinin", "pazartesi", "salı", "çarşamba",
    "perşembe", "cuma", "cumartesi", "pazar", "hafta", "haftaları", "haftaya",
    "haftada", "haftadan", "haftaya", "haftanın", "haftaların", "haftaya",
    "ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos",
    "eylül", "ekim", "kasım", "aralık", "ay", "aylar", "ayında", "aydan",
    "ayı", "aylara", "ayların", "aylarının", "yıl", "yıllar", "yılında",
    "yıldan", "yılı", "yıllara", "yılların", "yıllarının", "saat", "saatleri",
    "saatte", "saatten", "saate", "saatler", "saatlerimiz", "saatiniz",
    "saatleriniz", "saatlerimiz", "saatlerin", "saatlerinin", "dakika",
    "dakikaları", "dakikada", "dakikadan", "dakikaya", "dakikaları",
    "dakikalarımız", "dakikanız", "dakikanız", "dakikalı", "saniye",
    "saniyeler", "saniyede", "saniyeden", "saniyeye", "saniyeler", "saniyemiz",
    "saniyeniz", "saniyeleriniz", "saniyelerimiz", "saniyelerin", "saniyelerin",
    "gün", "günler", "günde", "günden", "güne", "günler", "günlerimiz",
    "gününüz", "günleriniz", "günlerimiz", "günlerin", "günlerinin", "test",
    "muhtemelen", "belki", "şayet", "eğer", "ismi", "isimleri", "isimde",
    "isimden", "isme", "isimleri", "isimlerin", "isimlerinin", "kullanıcı",
    "kullanıcıyı", "kullanıcıda", "kullanıcıdan", "kullanıcıya", "kullanıcılar",
    "kullanıcıları", "kullanıcımız", "kullanıcınız", "kullanıcılarınız",
    "kullanıcılarımız", "kullanıcılarının", "müşteri", "müşteriyi", "müşteride",
    "müşteriden", "müşteriye", "müşteriler", "müşterileri", "müşterimiz",
    "müşteriniz", "müşterileriniz", "müşterilerimiz", "müşterilerin",
    "müşterilerin", "sunum", "sunumu", "sunumları", "sunumda", "sunumdan",
    "sunuma", "sunumlar", "sunumlarını", "sunumlarımız", "sunumunuz",
    "sunumlarınız", "sunumlarımız", "sunumumuz", "sunumların", "sunumlarının",
    "hazırla", "hazırlandı", "hazırlanıyor", "hazırlamak", "hazırlanacak",
    "hazırlanması", "hazırlanmış", "teslim", "teslim edildi", "teslim etmek",
    "teslim etmek", "teslim edilecek", "teslim edilmeli", "teslim etmeliyiz",
    "görüş", "görüşme", "görüşüyoruz", "görüştük", "görüştüklerimiz",
    "görüştüklerimiz", "görüştüklerimiz", "görüşmeliyiz", "görüşelim",
    "planla", "planlandı", "planlıyoruz", "planlamak", "planlanacak",
    "planlanması", "kontrol", "kontrol et", "kontrol ediyoruz", "kontrol etmek",
    "kontrol edilecek", "kontrol edilmesi", "görev", "görevi", "görevleri",
    "görevde", "görevden", "göreve", "görevler", "görevlerimiz", "göreviniz",
    "görevleriniz", "görevlerimiz", "görevlerin", "görevlerinin",
    "ödev", "ödevi", "ödevler", "ödevleri", "ödevde", "ödevden", "ödeve",
    "ödevlerimiz", "ödevleriniz", "ödevlerimiz", "ödevlerin", "ödevlerinin",
    "sorumlu", "sorumluluk", "sorumluluğu", "sorumlulukları", "sorumlulukta",
    "sorumluluktan", "sorumluluğa", "sorumluluklar", "sorumluluklarımız",
    "sorumluluğunuz", "sorumluklarınız", "sorumluluklarımız", "sorumluluğumuz",
    "sorumlulukların", "sorumlulukların", "not", "notu", "notları", "notta",
    "nottan", "nota", "notlar", "notlarımız", "notunuz", "notlarınız",
    "notlarımız", "notumuz", "notların", "notlarının", "alındı", "alınıyor",
    "almak", "alınacak", "alınması", "alınmış", "güvenlik", "güvenliği",
    "güvenlikleri", "güvenlikte", "güvenlikten", "güvenliğe", "güvenlikler",
    "güvenliklerimiz", "güvenliğiniz", "güvenlikleriniz", "güvenliklerimiz",
    "güvenliklerin", "güvenliklerinin", "gizlilik", "gizliliği", "gizlilikleri",
    "gizlilikte", "gizlilikten", "gizliliğe", "gizlilikler", "gizliliklerimiz",
    "gizliliğiniz", "gizlilikleriniz", "gizliliklerimiz", "gizliliklerin",
    "gizliliklerinin", "işletme", "işletmeyi", "işletmede", "işletmeden",
    "işletmeye", "işletmeler", "işletmeleri", "işletmemiz", "işletmeniz",
    "işletmeleriniz", "işletmelerimiz", "işletmelerin", "işletmelerin",
    "şirket", "şirketi", "şirketler", "şirketleri", "şirkette", "şirketten",
    "şirkete", "şirketlerimiz", "şirketiniz", "şirketleriniz", "şirketlerimiz",
    "şirketlerin", "şirketlerinin", "firma", "firmayı", "firmada", "firmadan",
    "firmaya", "firmalar", "firmaları", "firmamız", "fırmanız", "fırmanız",
    "firmalarımız", "firmaların", "firmaların", "organizasyon", "organizasyonu",
    "organizasyonlar", "organizasyonları", "bakanlık", "bakanlığı", "bakanlıklar",
    "bakanlıkları", "universite", "universiteyi", "universitede", "universiteden",
    "universiteye", "universiteler", "universiteleri", "okul", "okulu",
    "okulları", "okulda", "okuldan", "okula", "okullar", "okulları",
    "hastane", "hastanesi", "hastaneler", "hastaneleri", "banka", "bankayı",
    "bankada", "bankadan", "bancaya", "bankalar", "bankaları", "devlet",
    "devleti", "devletlerde", "devletlerden", "devletlere", "devletler",
    "devletlerimiz", "devletiniz", "devletleriniz", "devletlerimiz",
    "devletlerin", "devletlerinin", "mahalle", "mahalleleri", "mahallede",
    "mahalleden", "mahalleye", "mahalleler", "mahallelerimiz", "mahalleniz",
    "mahalleleriniz", "mahallelerimiz", "mahallelerin", "mahallelerin",
    "sokak", "sokağı", "sokaklar", "sokakları", "sokakta", "sokaktan", "sokağa",
    "cadde", "caddesi", "caddeleye", "caddeleyden", "caddeleye", "caddelemiz",
    "caddeniz", "caddeniz", "caddelemiz", "caddelemizin", "caddenizin",
    "il", "ili", "iller", "illeri", "ilde", "ilden", "ile", "illerimiz",
    "iliniz", "illeriniz", "illerimiz", "illerin", "illerinin", "ilçe",
    "ilçesi", "ilçeler", "ilçeleri", "ilçede", "ilçeden", "ilçeye",
    "ilçelerimiz", "ilçeniz", "ilçeleriniz", "ilçelerimiz", "ilçelerin",
    "ilçelerin", "mahalle", "mahalleleri", "mahallede", "mahalleden",
    "mahalleye", "mahalleler", "mahallelerimiz", "mahalleniz", "mahalleleriniz",
    "mahallelerimiz", "mahallelerin", "mahallelerin", "adres", "adresi",
    "adresler", "adresleri", "adreste", "adresten", "adrese", "adreslerimiz",
    "adresiniz", "adresleriniz", "adreslerimiz", "adreslerin", "adreslerin",
    "posta", "postası", "postalar", "postaları", "postada", "postadan",
    "postaya", "postalarımız", "postanız", "postalarınız", "postalarımız",
    "postalarımız", "postaların", "postaların", "kodu", "kodları", "kodlarda",
    "kodlardan", "kodlara", "kodlar", "kodlarımız", "kodunuz", "kodlarınız",
    "kodlarımız", "kodumuz", "kodların", "kodlarının", "numara", "numarası",
    "numaralar", "numaraları", "numarada", "numaradan", "numaraya",
    "numaraları", "numaraları", "numaraları", "numaramız", "numaranız",
    "numalarınız", "numaralarımız", "numaralarımız", "numaraların", "numaraların",
    "hattı", "hattları", "hattları", "hattımız", "hattınız", "hattlarınız",
    "hattlarımız", "hattların", "hattlarının", "santral", "santralini",
    "santraller", "santralleri", "merkez", "merkezi", "merkezler", "merkezleri",
    "merkezde", "merkezden", "merkeze", "merkezlerimiz", "merkeziniz",
    "merkezleriniz", "merkezlerimiz", "merkezlerin", "merkezlerin",
    "ofis", "ofisi", "ofisler", "ofisleri", "ofiste", "ofisten", "ofise",
    "ofislerimiz", "ofisiniz", "ofisleriniz", "ofislerimiz", "ofislerin",
    "ofislerin", "oda", "odası", "odalar", "odaları", "odada", "odadan", "oda",
    "odalarımız", "odanız", "odalarınız", "odalarımız", "odaların", "odaların",
    "kat", "katı", "katlar", "katları", "katta", "kattan", "kata", "katları",
    "katlarımız", "katınız", "katlarınız", "katlarımız", "katımız", "katların",
    "katlarının", "bina", "binayı", "binalar", "binaları", "binde", "binden",
    "bina", "binalarımız", "binanız", "binalarınız", "binalarımız", "binamız",
    "binaların", "binaların", "kat", "katı", "katlar", "katları", "katlarda",
    "katlardan", "katlara", "katlar", "katlarımız", "katınız", "katlarınız",
    "katlarımız", "katımız", "katların", "katlarının",
}

COMMON_TURKISH_WORDS = {
    "Merhaba", "Bugün", "Yarın", "Dün", "Pazartesi", "Salı", "Çarşamba",
    "Perşembe", "Cuma", "Cumartesi", "Pazar", "Ocak", "Şubat", "Mart", "Nisan",
    "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
    "Toplantı", "Karar", "Geliştirme", "Modül", "Test", "Rapor", "Bütçe",
    "Sunucu", "Maliyet", "Hafta", "Ay", "Yıl", "Saat", "Dakika", "Saniye",
    "Gün", "Müşteri", "Sunum", "Hazırla", "Teslim", "Görüş", "Plan", "Kontrol",
    "Görev", "Ödev", "Sorumlu", "Not", "Alındı", "Güvenlik", "Gizlilik",
    "İşletme", "Şirket", "Firma", "Devlet", "Mahalle", "Sokak", "Cadde", "İl",
    "İlçe", "Adres", "Posta", "Numara", "Hattı", "Santral", "Merkez", "Ofis",
    "Oda", "Kat", "Bina", "İsim", "Kullanıcı", "Whisper", "Studio", "Yönetici",
    "Özeti", "Ana", "Başlıklar", "Eylem", "Maddeleri", "Zaman", "Damgalı",
    "Tam", "Deşifre", "Arşiv", "Kayıtlı", "Çözümlemeler", "İndir", "Seçin",
    "Çözümlemeye", "Başla", "Model", "Dengeli", "Hızlı", "Oynatıcı", "Deşifre",
    "Etkileşimli", "Akış", "Yapılandırılmış", "Ders", "Notları", "Özet",
    "TXT", "SRT", "MD", "Kapat", "Arşiv", "Ses", "Video", "Dosya", "Yükle",
    "Sürükleyin", "Bırakın", "Çözümle", "Yükleniyor", "Lütfen", "Bekleyin",
    "Hata", "Oluştu", "Dosya", "Seçilmedi", "Desteklenmeyen", "Türü", "Yok",
    "Henüz", "Bir", "Dosya", "Yükleyin", "Boş", "Bulunamadı", "Tam", "Metin",
    "Kısıtlanmış", "Gizlendi", "Arşivden", "Silindi", "İndirme", "Butonları",
    "Yanına", "Eklendi", "Çalışmaya", "Devam", "Etsin", "Kayıtlar",
    "Mevcut", "Tüm", "Export", "Fonksiyonları", "Bozulmadan", "Çalışmaya",
    "Devam", "Etsin", "Türkçe", "Karakter", "Destekli", "Olarak", "Yer",
    "Alması", "Sağlanmalı", "İndirilen", "Word", "Çıktısında", "Dolu",
    "Geliyor", "Pdfte", "Yazdırılmamış", "Yazdırılmayan", "Eksiksiz",
    "Basılmasını", "Sağla", "Dosyasında", "Neden", "Yazdırılmadığını",
    "Düzelt", "Muhtemelen", "Küçük", "Kaldığı", "İçin", "Metin", "Kutusuna",
    "Sığmayıp", "Kesiliyor", "Yanlış", "Anahtar", "Okunabilir",
    "Formatı", "Kullan", "29.12.2026", "11:06", "İndirilen", "PDF", "Tutanagında",
    "Yönetici", "Özeti", "Başlığının", "Altı", "Boş", "Görünüyor", "Word",
    "Çıktısında", "Dolu", "Geliyor", "Pdfte", "Yazdırılmamış", "Düzeltmeyi",
    "Yap", "İki", "Küçük", "Düzeltme", "Yapılmasını", "İstiyorum", "1.", "2.",
    "Hem", "Word", "Hem", "PDF", "Tutanagında", "Tarih", "2026-12-29T10:24:38",
    "Yerine", "Okunabilir", "29.12.2026", "10:24", "Formatını", "Kullan",
    "Otomatik", "Bipleme", "Metin", "Maskeleme", "Özelliği", "Eklemek",
    "İstiyorum", "Ses", "Kaydı", "Geçen", "Kişi", "İsimleri", "Telefon",
    "Numaraları", "T.C.", "Kimlik", "Numaraları", "E-posta", "Adresleri",
    "Hem", "Metinde", "Maskelenebilsin", "Hem", "Ses", "Kaydının", "Kendisinde",
    "Tam", "O", "Kelimelerin", "Söylendiği", "Saniyeler", "Otomatik", "Bipleme",
    "1000", "Hz", "Bip", "Tonu", "İle", "Sansürlenip", "İndirilebilsin",
    "Kelime", "Bazlı", "Zaman", "Damgası", "Çağrısında", "Parametresini",
    "Aktif", "Et", "Her", "Segmentin", "İçinde", "Kelimelerin", "Başlangıç",
    "Bitiş", "Saniyelerini", "Words", "Veritabanına", "JSON", "Olarak",
    "Kaydet", "Kişisel", "Veri", "Tespiti", "Kelime", "Listesi", "Ve", "Metin",
    "Üzerinde", "Yerel", "Türkçe", "NER", "Savasybertbaseturkishnercased",
    "Veya", "Hafif", "Hibrit", "Kurallar", "Regex", "Kullanarak", "Kişi",
    "İsimleri", "PER", "Telefon", "Numaraları", "05xx", "Veya", "Rakamla",
    "Okunan", "Diziler", "11", "Haneli", "TC", "Kimlik", "Numaraları",
    "E-posta", "İfadelerini", "Tespit", "Et", "Kelime", "Bazlı", "Ses",
    "Bipleme", "Pydub", "Tespit", "Edilen", "Hassas", "Kelimelerin", "Tam",
    "Start", "Ve", "End", "Milisaniye", "Aralıklarını", "Ses", "Dosyasından",
    "Kesip", "Yerine", "Aynı", "Sürede", "Temiz", "Kulağı", "Tırmalayan",
    "Sinüs", "Bip", "Sesi", "1000", "Hz", "Sine1000toaudiosegment", "12",
    "dBFS", "Sansürlü", "Ses", "Dosyasını", "Uret", "MP3", "Veya", "WAV",
    "Cümlenin", "Gerisi", "Tamamen", "Normal", "Duyulmaya", "Devam", "Etsin",
    "Metin", "Maskeleme", "Aynı", "Kişisel", "Verileri", "Metin", "İçinde",
    "AD", "SOYAD", "GİZLENDİ", "TELEFON", "GİZLENDİ", "TCKN", "GİZLENDİ",
    "Olarak", "Maskele", "Backend", "API", "Ve", "Arayüz", "Entegrasyonu",
    "App.py", "Templatesindex.html", "Staticapp.js", "Staticstyles.css",
    "Sağ", "Panele", "Kişisel", "Verileri", "Maskele", "Anahtarı", "Ekle",
    "Açıldığında", "Sağdaki", "Deşifre", "Ve", "Özet", "Metinleri", "Maskeli",
    "Görünsün", "İndirme", "Butonlarının", "Yanına", "Sansürlü", "Ses",
    "İndir", "WAV", "Butonu", "Ekle", "Tıklandığında", "Kişisel", "Verilerin",
    "Biplendiği", "Yeni", "Ses", "Dosyasını", "İndirsin", "Mevcut", "Kayıtlar",
    "Ve", "Tüm", "Export", "Word", "PDF", "TXT", "SRT", "MD", "Fonksiyonları",
    "Bozulmadan", "Çalışmaya", "Devam", "Etsin"
}


def _is_common_turkish_word(word):
    clean = word.strip(".,!?;:\"'()[]{}").lower()
    return clean in TURKISH_STOPWORDS or clean.capitalize() in COMMON_TURKISH_WORDS


def _detect_person_names(text, words_with_ts):
    """Detect person names: consecutive capitalized words not at sentence start."""
    names = []

    if words_with_ts:
        # Group consecutive capitalized words (not common words, not sentence-start)
        i = 0
        while i < len(words_with_ts):
            w = words_with_ts[i]
            clean = w["word"].strip(" .,!?;:\"'()[]{}")
            if (re.match(r"^[A-ZĞÜŞİÖÇ][a-zığüşöç]+$", clean)
                    and not _is_common_turkish_word(clean)):
                # Check not at sentence start
                prev_w = words_with_ts[i - 1] if i > 0 else None
                at_sentence_start = (prev_w is None
                                     or prev_w["word"].strip()[-1:] in ".!?")
                if not at_sentence_start:
                    # Collect consecutive name words
                    name_words = [clean]
                    name_start = w["start"]
                    name_end = w["end"]
                    j = i + 1
                    while j < len(words_with_ts):
                        w2 = words_with_ts[j]
                        clean2 = w2["word"].strip(" .,!?;:\"'()[]{}")
                        if (re.match(r"^[A-ZĞÜŞİÖÇ][a-zığüşöç]+$", clean2)
                                and not _is_common_turkish_word(clean2)):
                            name_words.append(clean2)
                            name_end = w2["end"]
                            j += 1
                        else:
                            break
                    full_name = " ".join(name_words)
                    names.append({
                        "type": "name",
                        "value": full_name,
                        "start": name_start,
                        "end": name_end,
                    })
                    i = j
                    continue
            i += 1
    else:
        # Fallback: token-based detection without timestamps
        tokens = re.split(r"(\s+|[.,!?;:])", text)
        for i, tok in enumerate(tokens):
            t = tok.strip(" .,!?;:\"'()[]{}")
            if not t:
                continue
            if not re.match(r"^[A-ZĞÜŞİÖÇ][a-zığüşöç]+$", t):
                continue
            if _is_common_turkish_word(t):
                continue
            prev = tokens[i - 1] if i > 0 else ""
            if prev.strip() and prev.strip()[-1] in ".!?":
                continue
            names.append({"type": "name", "value": t, "start": None, "end": None})

    # Deduplicate by value
    seen = set()
    unique = []
    for n in names:
        if n["value"] not in seen:
            seen.add(n["value"])
            unique.append(n)
    return unique


def _digits_only(s):
    return re.sub(r"\D", "", s)


def _has_context(text, start, end, keywords):
    """Check if any keyword appears within ~30 chars before/after the number."""
    window_start = max(0, start - 40)
    window_end = min(len(text), end + 40)
    window = text[window_start:window_end].lower()
    return any(kw.lower() in window for kw in keywords)


def _detect_patterns(text):
    items = {"phone": [], "tckn": [], "email": [], "number": []}

    phone_context_kw = ["telefon", "numara", "numaran", "numarası", "numara:", "ara", "ara:", "hat", "num", "tel"]
    tckn_context_kw = ["t.c", "tc", "tece", "teyce", "kimlik", "kimlik no", "tcno", "tckn", "kimlik numarası"]

    # Match digit sequences: 10-11 digits, optional separators (hyphens/spaces)
    # Allow generous separator range since Whisper may insert spaces between digits
    digit_pattern = r"\b\d[\d\s\-]{6,30}\d\b"
    for m in re.finditer(digit_pattern, text):
        raw = m.group(0)
        digits = _digits_only(raw)
        if len(digits) not in (10, 11):
            continue

        start, end = m.start(), m.end()

        # Classify based on context
        if _has_context(text, start, end, tckn_context_kw):
            items["tckn"].append(raw)
        elif _has_context(text, start, end, phone_context_kw):
            items["phone"].append(raw)
        else:
            # Ambiguous: still mask it as a number (PII)
            items["number"].append(raw)

    # Email
    email_pat = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
    for m in re.finditer(email_pat, text):
        items["email"].append(m.group(0))

    return items


def detect_kvkk_entities(text, words_with_ts):
    """
    Returns list of dicts: {type: 'name'|'phone'|'tckn'|'email', value: str, start: float, end: float}
    start/end are in seconds (from word timestamps when available).
    """
    entities = []

    # Pattern-based: phone, tckn, email
    patterns = _detect_patterns(text)
    for ptype, values in patterns.items():
        for val in values:
            entities.append({"type": ptype, "value": val, "start": None, "end": None})

    # Person names: match against word timestamps
    name_entities = _detect_person_names(text, words_with_ts)
    entities.extend(name_entities)

    return entities


def mask_text(text, entities):
    """Replace detected PII in text with bracketed placeholders."""
    masked = text
    # Sort by length descending to avoid partial replacements
    for ent in sorted(entities, key=lambda e: len(e["value"]), reverse=True):
        val = ent["value"]
        if ent["type"] == "name":
            masked = masked.replace(val, "[AD SOYAD GİZLENDİ]")
        elif ent["type"] == "phone":
            masked = masked.replace(val, "[TELEFON GİZLENDİ]")
        elif ent["type"] == "tckn":
            masked = masked.replace(val, "[TCKN GİZLENDİ]")
        elif ent["type"] == "email":
            masked = masked.replace(val, "[E-POSTA GİZLENDİ]")
        elif ent["type"] == "number":
            masked = masked.replace(val, "[NUMARA GİZLENDİ]")
    return masked


def find_sensitive_intervals(text, words_with_ts):
    """
    Returns list of (start_ms, end_ms) intervals to bip.
    Groups:
      - Consecutive digit/separator words whose total digit count is 10 or 11
        (or has phone/tckn context nearby) -> number interval
      - Consecutive capitalized name words -> name interval
    Applies:
      - Padding: max(0, start - 0.25s) to end + 0.15s
      - Merge groups with < 0.7s gap between them
    """
    import re

    digits_re = re.compile(r"^[\d\s\-]+$")
    phone_context_kw = ["telefon", "numara", "numaran", "numarası", "numara:", "ara", "hat", "tel"]
    tckn_context_kw = ["t.c", "tc", "tece", "teyce", "kimlik", "kimlik no", "tcno", "tckn", "kimlik numarası"]

    def _digits_only(s):
        return re.sub(r"\D", "", s)

    def _has_context(start_char, end_char):
        ws = max(0, start_char - 40)
        we = min(len(text), end_char + 40)
        window = text[ws:we].lower()
        return any(k in window for k in phone_context_kw + tckn_context_kw)

    PADDING_START_NAME = 0.25   # seconds before (names)
    PADDING_START_NUM = 0.65    # seconds before (numbers/TCKN/phone)
    PADDING_END = 0.15          # seconds after
    MERGE_GAP = 0.70            # seconds: merge intervals closer than this

    raw_intervals = []  # (start, end, kind) where kind is 'name' or 'number'
    i = 0
    n = len(words_with_ts)

    while i < n:
        w = words_with_ts[i]
        clean = w["word"].strip(" .,!?;:\"'()[]{}")

        # --- NUMBER GROUP: consecutive digit/separator words ---
        if digits_re.match(clean) and any(c.isdigit() for c in clean):
            group_words = []
            group_start = w["start"]
            group_end = w["end"]
            j = i
            while j < n:
                wj = words_with_ts[j]
                cleanj = wj["word"].strip(" .,!?;:\"'()[]{}")
                if digits_re.match(cleanj) and any(c.isdigit() for c in cleanj):
                    group_words.append(cleanj)
                    group_end = wj["end"]
                    j += 1
                else:
                    break
            total_digits = len(_digits_only("".join(group_words)))
            if total_digits in (10, 11):
                # determine char span in text for context check
                first_val = group_words[0]
                last_val = group_words[-1]
                s_idx = text.find(first_val)
                e_idx = text.rfind(last_val)
                if s_idx != -1 and e_idx != -1 and e_idx > s_idx:
                    ctx = _has_context(s_idx, e_idx + len(last_val))
                else:
                    ctx = True  # ambiguous: still censor
                if ctx or total_digits in (10, 11):
                    raw_intervals.append((group_start, group_end, "number"))
            i = j
            continue

        # --- NAME GROUP: consecutive capitalized name words ---
        if re.match(r"^[A-ZĞÜŞİÖÇ][a-zığüşöç]+$", clean) and not _is_common_turkish_word(clean):
            prev_w = words_with_ts[i - 1] if i > 0 else None
            at_sentence_start = (prev_w is None or prev_w["word"].strip()[-1:] in ".!?")
            if not at_sentence_start:
                group_words = [clean]
                group_start = w["start"]
                group_end = w["end"]
                j = i + 1
                while j < n:
                    wj = words_with_ts[j]
                    cleanj = wj["word"].strip(" .,!?;:\"'()[]{}")
                    if (re.match(r"^[A-ZĞÜŞİÖÇ][a-zığüşöç]+$", cleanj)
                            and not _is_common_turkish_word(cleanj)):
                        group_words.append(cleanj)
                        group_end = wj["end"]
                        j += 1
                    else:
                        break
                full_name = " ".join(group_words)
                if len(group_words) >= 1:
                    raw_intervals.append((group_start, group_end, "name"))
                i = j
                continue

        i += 1

    # Apply padding based on kind
    padded = []
    for s, e, kind in raw_intervals:
        pad_start = PADDING_START_NUM if kind == "number" else PADDING_START_NAME
        ps = max(0.0, s - pad_start)
        pe = e + PADDING_END
        padded.append((ps, pe))

    # Merge overlapping or close intervals (< MERGE_GAP)
    padded.sort()
    merged = []
    for s, e in padded:
        if merged and s <= merged[-1][1] + MERGE_GAP:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))

    # Convert to ms
    return [(int(s * 1000), int(e * 1000)) for s, e in merged]


def censor_audio(input_path, output_path, text, words_with_ts, bip_freq=1000, bip_dbfs=-12):
    """
    Replace time intervals of PII words in audio with a 1000 Hz bip tone.
    Original PCM samples in bip intervals are zeroed out before the bip is
    written, so sensitive speech is fully removed rather than merely masked.
    Intervals are computed from words_with_ts (consecutive digit groups + name groups).
    """
    import av
    import math
    import struct

    container = av.open(input_path)
    try:
        audio_stream = next((s for s in container.streams if s.type == "audio"), None)
        if audio_stream is None:
            raise ValueError("Dosyada ses akışı bulunamadı")

        sample_rate = audio_stream.sample_rate
        resampler = av.audio.resampler.AudioResampler(
            format="s16",
            layout="mono",
            rate=sample_rate,
        )

        pcm_chunks = []
        for frame in container.decode(audio_stream):
            for out_frame in resampler.resample(frame):
                pcm_chunks.append(bytes(out_frame.planes[0]))
    finally:
        container.close()

    if not pcm_chunks:
        raise ValueError("Ses çerçevesi çözümlenemedi")

    pcm_data = b"".join(pcm_chunks)
    audio = AudioSegment(
        data=pcm_data,
        sample_width=2,
        frame_rate=sample_rate,
        channels=1,
    )

    # Build intervals from words (numbers + names)
    intervals = find_sensitive_intervals(text, words_with_ts)

    if not intervals:
        audio.export(output_path, format="wav")
        return output_path

    # Sort and merge overlapping intervals
    intervals.sort()
    merged = []
    for s, e in intervals:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))

    # Work directly on a mutable PCM bytearray so we can zero out
    # sensitive samples before writing the bip tone.
    pcm = bytearray(pcm_data)
    bytes_per_sample = 2  # s16 mono
    samples_per_ms = sample_rate / 1000.0

    # Amplitude for bip_dbfs dBFS relative to full-scale int16 (32767)
    amplitude = int(32767 * (10 ** (bip_dbfs / 20.0)))

    for s_ms, e_ms in merged:
        start_sample = int(s_ms * samples_per_ms)
        end_sample = int(e_ms * samples_per_ms)
        start_byte = start_sample * bytes_per_sample
        end_byte = end_sample * bytes_per_sample

        # Zero out original samples in the interval (removes sensitive speech)
        pcm[start_byte:end_byte] = b"\x00" * (end_byte - start_byte)

        # Write 1000 Hz bip tone into the zeroed interval
        num_samples = end_sample - start_sample
        two_pi_f_over_sr = 2.0 * math.pi * bip_freq / sample_rate
        for k in range(num_samples):
            sample_val = int(amplitude * math.sin(two_pi_f_over_sr * (start_sample + k)))
            pcm[start_byte + k * bytes_per_sample : start_byte + (k + 1) * bytes_per_sample] = struct.pack("<h", sample_val)

    censored = AudioSegment(
        data=bytes(pcm),
        sample_width=2,
        frame_rate=sample_rate,
        channels=1,
    )
    censored.export(output_path, format="wav")
    return output_path


def process_kvkk(text, words_with_ts, input_audio_path, output_audio_path):
    """
    Full KVKK pipeline: detect entities, mask text, censor audio.
    Returns (masked_text, entities, censored_audio_path).
    """
    entities = detect_kvkk_entities(text, words_with_ts)
    masked_text = mask_text(text, entities)
    censor_audio(input_audio_path, output_audio_path, text, words_with_ts)
    return masked_text, entities, output_audio_path
