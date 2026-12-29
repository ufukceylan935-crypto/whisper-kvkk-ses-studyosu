const dropArea = document.getElementById("dropArea");
const fileInput = document.getElementById("fileInput");
const startBtn = document.getElementById("startBtn");
const modelSelect = document.getElementById("modelSelect");
const uploadProgress = document.getElementById("uploadProgress");
const transcript = document.getElementById("transcript");
const mediaPlayer = document.getElementById("mediaPlayer");
const mediaVideo = document.getElementById("mediaVideo");
const archiveToggle = document.getElementById("archiveToggle");
const archiveDrawer = document.getElementById("archiveDrawer");
const archiveClose = document.getElementById("archiveClose");
const archiveList = document.getElementById("archiveList");
const archiveSearch = document.getElementById("archiveSearch");
const tabBtns = document.querySelectorAll(".tab-btn");
const tabContents = document.querySelectorAll(".tab-content");
const exportBtns = document.querySelectorAll(".export-btn");
const kvkkToggle = document.getElementById("kvkkToggle");

// Mikrofon kayıt öğeleri
const micBtn = document.getElementById("micBtn");
const stopMicBtn = document.getElementById("stopMicBtn");
const micLevel = document.getElementById("micLevel");
const micError = document.getElementById("micError");

let currentRecording = null;
let mediaType = "audio";
let currentData = null;
let kvkkEnabled = false;

// Mikrofon kayıt durumu
let mediaRecorder = null;
let audioChunks = [];
let recorderStartTime = null;
let timerInterval = null;
let analyser = null;
let audioContext = null;
let levelAnimationFrame = null;

fileInput.addEventListener("change", (e) => {
  if (e.target.files.length) handleFile(e.target.files[0]);
});

dropArea.addEventListener("click", (e) => {
  if (e.target.closest(".mic-controls, .mic-btn")) return;
  fileInput.click();
});
dropArea.addEventListener("dragover", (e) => { e.preventDefault(); dropArea.classList.add("drag-over"); });
dropArea.addEventListener("dragleave", () => dropArea.classList.remove("drag-over"));
dropArea.addEventListener("drop", (e) => {
  e.preventDefault();
  dropArea.classList.remove("drag-over");
  const dt = e.dataTransfer;
  if (dt.files.length) handleFile(dt.files[0]);
});

startBtn.addEventListener("click", () => {
  if (!currentRecording) return;
  uploadRecording(currentRecording.file);
});

micBtn.addEventListener("click", (e) => { e.stopPropagation(); e.preventDefault(); startMicRecording(); });
stopMicBtn.addEventListener("click", (e) => { e.stopPropagation(); e.preventDefault(); stopMicRecording(); });

function uploadRecording(file) {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("model", modelSelect.value);
  startBtn.disabled = true;
  startBtn.textContent = "Çözümleniyor...";
  uploadProgress.classList.remove("hidden");
  uploadProgress.textContent = "Dosya işleniyor, lütfen bekleyin...";

  fetch("/api/transcribe", { method: "POST", body: formData })
    .then(r => r.json())
    .then(data => {
      uploadProgress.classList.add("hidden");
      startBtn.disabled = false;
      startBtn.textContent = "Çözümlemeye Başla";
      if (data.error) { alert("Hata: " + data.error); return; }
      renderResult(data);
      loadArchive();
    })
    .catch(err => {
      uploadProgress.classList.add("hidden");
      startBtn.disabled = false;
      startBtn.textContent = "Çözümlemeye Başla";
      alert("Hata: " + err);
    });
}

function handleFile(file) {
  const ext = file.name.split(".").pop().toLowerCase();
  mediaType = ["mp4","mkv","webm"].includes(ext) ? "video" : "audio";
  currentRecording = { file, name: file.name };
  startBtn.disabled = false;
  uploadProgress.classList.add("hidden");
  dropArea.querySelector("#dropHint").textContent = `Seçildi: ${file.name}`;
}

// --- Mikrofon kayıt ---

async function startMicRecording() {
  micError.classList.add("hidden");
  micError.textContent = "";

  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    startRecordingWithStream(stream);
  } catch (err) {
    let msg = "Mikrofon erişimi sağlanamadı.";
    if (err.name === "NotAllowedError" || err.name === "PermissionDeniedError") {
      msg = "Mikrofon izni reddedildi. Tarayıcı ayarlarından mikrofon erişimine izin verin.";
    } else if (err.name === "NotFoundError" || err.name === "DevicesNotFoundError") {
      msg = "Mikrofon cihazı bulunamadı. Lütfen bir mikrofon bağlayıp tekrar deneyin.";
    } else if (err.name === "NotSupportedError") {
      msg = "Tarayıcınız mikrofon kaydını desteklemiyor.";
    } else {
      msg = "Mikrofon başlatılamadı: " + (err.message || err);
    }
    micError.textContent = msg;
    micError.classList.remove("hidden");
    console.error("Mic error:", err);
  }
}

function startRecordingWithStream(stream) {
  audioChunks = [];

  audioContext = new (window.AudioContext || window.webkitAudioContext)();
  const microphone = audioContext.createMediaStreamSource(stream);
  analyser = audioContext.createAnalyser();
  analyser.fftSize = 256;
  microphone.connect(analyser);

  const options = { mimeType: "audio/webm" };
  mediaRecorder = new MediaRecorder(stream, options);

  mediaRecorder.ondataavailable = (e) => {
    if (e.data.size > 0) audioChunks.push(e.data);
  };

  mediaRecorder.onstop = () => {
    if (levelAnimationFrame) cancelAnimationFrame(levelAnimationFrame);
    if (audioContext) {
      try { audioContext.close(); } catch (e) {}
      audioContext = null;
    }
    analyser = null;

    stream.getTracks().forEach(track => track.stop());

    const blob = new Blob(audioChunks, { type: "audio/webm" });
    const now = new Date();
    const name = "canli_kayit_" +
      now.getFullYear() +
      String(now.getMonth() + 1).padStart(2, "0") +
      String(now.getDate()).padStart(2, "0") + "_" +
      String(now.getHours()).padStart(2, "0") +
      String(now.getMinutes()).padStart(2, "0") +
      ".webm";
    const file = new File([blob], name, { type: "audio/webm" });
    handleMicFile(file);
  };

  mediaRecorder.onerror = () => {
    micError.textContent = "Kayıt sırasında bir hata oluştu.";
    micError.classList.remove("hidden");
    stopMicRecording();
  };

  mediaRecorder.start(1000);

  micBtn.classList.add("hidden");
  stopMicBtn.classList.remove("hidden");
  stopMicBtn.classList.add("recording");
  micLevel.classList.remove("hidden");
  startBtn.disabled = true;

  recorderStartTime = Date.now();
  updateStopButtonTimer();
  timerInterval = setInterval(updateStopButtonTimer, 1000);

  visualizeLevel();
}

function updateStopButtonTimer() {
  if (!recorderStartTime) return;
  const diff = Math.floor((Date.now() - recorderStartTime) / 1000);
  const m = Math.floor(diff / 60);
  const s = diff % 60;
  stopMicBtn.textContent = `⏹️ Kaydı Durdur (${m}:${s.toString().padStart(2, "0")})`;
}

function visualizeLevel() {
  if (!analyser) return;
  const dataArray = new Uint8Array(analyser.frequencyBinCount);
  analyser.getByteFrequencyData(dataArray);
  let sum = 0;
  for (let i = 0; i < dataArray.length; i++) sum += dataArray[i];
  const avg = sum / dataArray.length;
  const level = Math.min(avg / 255, 1);

  const levelBar = micLevel.querySelector(".level-bar");
  if (levelBar) {
    levelBar.style.width = (level * 100) + "%";
    levelBar.style.background = level > 0.7 ? "#dc2626" : "var(--accent)";
  }

  levelAnimationFrame = requestAnimationFrame(visualizeLevel);
}

function stopMicRecording() {
  if (mediaRecorder && mediaRecorder.state !== "inactive") {
    mediaRecorder.stop();
  } else {
    finalizeMicRecording();
  }

  micBtn.classList.remove("hidden");
  stopMicBtn.classList.add("hidden");
  stopMicBtn.classList.remove("recording");
  micLevel.classList.add("hidden");
  startBtn.disabled = false;

  if (timerInterval) clearInterval(timerInterval);
  timerInterval = null;
  recorderStartTime = null;
  stopMicBtn.textContent = "⏹️ Kaydı Durdur (00:00)";
}

function finalizeMicRecording() {
  if (levelAnimationFrame) cancelAnimationFrame(levelAnimationFrame);
  if (audioContext) {
    try { audioContext.close(); } catch (e) {}
    audioContext = null;
  }
  analyser = null;
  levelAnimationFrame = null;
}

function handleMicFile(file) {
  currentRecording = { file, name: file.name };
  mediaType = "audio";
  startBtn.disabled = false;
  uploadProgress.classList.add("hidden");
  dropArea.querySelector("#dropHint").textContent = `Kayıt: ${file.name}`;
  uploadRecording(file);
}

kvkkToggle.addEventListener("change", () => {
  kvkkEnabled = kvkkToggle.checked;
  if (currentData) renderResult(currentData);
});

function maskTextWithEntities(text, entities) {
  let masked = text;
  for (const ent of entities.sort((a, b) => b.value.length - a.value.length)) {
    const val = ent.value;
    let replacement = "[BILGI GİZLENDİ]";
    if (ent.type === "name") replacement = "[AD SOYAD GİZLENDİ]";
    else if (ent.type === "phone") replacement = "[TELEFON GİZLENDİ]";
    else if (ent.type === "tckn") replacement = "[TCKN GİZLENDİ]";
    else if (ent.type === "email") replacement = "[E-POSTA GİZLENDİ]";
    masked = masked.split(val).join(replacement);
  }
  return masked;
}

function buildEntitiesFromData(data) {
  // Simple client-side KVKK detection using regex for fallback masking
  const entities = [];
  const text = data.full_text || "";

  // Phone
  const phoneRegex = /(?:\+90\s*)?0\s*5\d{2}\s*\d{3}\s*\d{2}\s*\d{2}\b|\b0\s*5\d{2}\s*\d{3}\s*\d{2}\s*\d{2}\b/g;
  let m;
  while ((m = phoneRegex.exec(text)) !== null) {
    entities.push({ type: "phone", value: m[0] });
  }

  // TCKN: 11 digits, first not 0
  const tcknRegex = /\b[1-9]\d{10}\b/g;
  while ((m = tcknRegex.exec(text)) !== null) {
    entities.push({ type: "tckn", value: m[0] });
  }

  // Email
  const emailRegex = /\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b/g;
  while ((m = emailRegex.exec(text)) !== null) {
    entities.push({ type: "email", value: m[0] });
  }

  // Person names from word timestamps (capitalized words)
  const words = [];
  for (const seg of data.segments || []) {
    for (const w of seg.words || []) {
      words.push(w);
    }
  }
  const commonWords = new Set([
    "Merhaba","Bugün","Yarın","Dün","Pazartesi","Salı","Çarşamba","Perşembe","Cuma","Cumartesi","Pazar",
    "Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık",
    "Toplantı","Karar","Geliştirme","Modül","Test","Rapor","Bütçe","Sunucu","Maliyet","Hafta","Ay","Yıl",
    "Saat","Dakika","Saniye","Gün","Müşteri","Sunum","Hazırla","Teslim","Görüş","Plan","Kontrol","Görev",
    "Ödev","Sorumlu","Not","Alındı","Güvenlik","Gizlilik","İşletme","Şirket","Firma","Devlet","Mahalle",
    "Sokak","Cadde","İl","İlçe","Adres","Posta","Numara","Hattı","Santral","Merkez","Ofis","Oda","Kat",
    "Bina","İsim","Kullanıcı","Whisper","Studio","Yönetici","Özeti","Ana","Başlıklar","Eylem","Maddeleri",
    "Zaman","Damgalı","Tam","Deşifre","Arşiv","Kayıtlı","Çözümlemeler","İndir","Seçin","Çözümlemeye",
    "Başla","Model","Dengeli","Hızlı","Oynatıcı","Deşifre","Etkileşimli","Akış","Yapılandırılmış","Ders",
    "Notları","Özet","TXT","SRT","MD","Kapat","Arşiv","Ses","Video","Dosya","Yükle","Sürükleyin","Bırakın",
    "Çözümle","Yükleniyor","Lütfen","Bekleyin","Hata","Oluştu","Dosya","Seçilmedi","Desteklenmeyen","Türü",
    "Yok","Henüz","Bir","Dosya","Yükleyin","Boş","Bulunamadı","Tam","Metin","Kısıtlanmış","Gizlendi",
    "Arşivden","Silindi","İndirme","Butonları","Yanına","Eklendi","Çalışmaya","Devam","Etsin","Kayıtlar",
    "Mevcut","Tüm","Export","Fonksiyonları","Bozulmadan","Çalışmaya","Devam","Etsin","Türkçe","Karakter",
    "Destekli","Olarak","Yer","Alması","Sağlanmalı","İndirilen","Word","Çıktısında","Dolu","Geliyor",
    "Pdfte","Yazdırılmamış","Yazdırılmayan","Eksiksiz","Basılmasını","Sağla","Dosyasında","Neden",
    "Yazdırılmadığını","Düzelt","Muhtemelen","Küçük","Kaldığı","İçin","Metin","Kutusuna","Sığmayıp",
    "Kesiliyor","Yanlış","Anahtar","Okunabilir","Formatı","Kullan","29.12.2026","11:06","İndirilen",
    "PDF","Tutanagında","Yönetici","Özeti","Başlığının","Altı","Boş","Görünüyor","Word","Çıktısında",
    "Dolu","Geliyor","Pdfte","Yazdırılmamış","Düzeltmeyi","Yap","İki","Küçük","Düzeltme","Yapılmasını",
    "İstiyorum","1.","2.","Hem","Word","Hem","PDF","Tutanagında","Tarih","2026-12-29T10:24:38","Yerine",
    "Okunabilir","29.12.2026","10:24","Formatını","Kullan","Otomatik","Bipleme","Metin","Maskeleme",
    "Özelliği","Eklemek","İstiyorum","Ses","Kaydı","Geçen","Kişi","İsimleri","Telefon","Numaraları",
    "T.C.","Kimlik","Numaraları","E-posta","Adresleri","Hem","Metinde","Maskelenebilsin","Hem","Ses",
    "Kaydının","Kendisinde","Tam","O","Kelimelerin","Söylendiği","Saniyeler","Otomatik","Bipleme",
    "1000","Hz","Bip","Tonu","İle","Sansürlenip","İndirilebilsin","Kelime","Bazlı","Zaman","Damgası",
    "Çağrısında","Parametresini","Aktif","Et","Her","Segmentin","İçinde","Kelimelerin","Başlangıç",
    "Bitiş","Saniyelerini","Words","Veritabanına","JSON","Olarak","Kaydet","Kişisel","Veri","Tespiti",
    "Kelime","Listesi","Ve","Metin","Üzerinde","Yerel","Türkçe","NER","Savasybertbaseturkishnercased",
    "Veya","Hafif","Hibrit","Kurallar","Regex","Kullanarak","Kişi","İsimleri","PER","Telefon","Numaraları",
    "05xx","Veya","Rakamla","Okunan","Diziler","11","Haneli","TC","Kimlik","Numaraları","E-posta",
    "İfadelerini","Tespit","Et","Kelime","Bazlı","Ses","Bipleme","Pydub","Tespit","Edilen","Hassas",
    "Kelimelerin","Tam","Start","Ve","End","Milisaniye","Aralıklarını","Ses","Dosyasından","Kesip",
    "Yerine","Aynı","Sürede","Temiz","Kulağı","Tırmalayan","Sinüs","Bip","Sesi","1000","Hz","Sine1000toaudiosegment",
    "12","dBFS","Sansürlü","Ses","Dosyasını","Uret","MP3","Veya","WAV","Cümlenin","Gerisi","Tamamen",
    "Normal","Duyulmaya","Devam","Etsin","Metin","Maskeleme","Aynı","Kişisel","Verileri","Metin","İçinde",
    "AD","SOYAD","GİZLENDİ","TELEFON","GİZLENDİ","TCKN","GİZLENDİ","Olarak","Maskele"
  ]);

  for (const w of words) {
    const clean = w.word.replace(/[.,!?;:"'()\[\]{}]/g, "");
    if (/^[A-ZĞÜŞİÖÇ][a-zığüşöç]+$/.test(clean) && !commonWords.has(clean)) {
      entities.push({ type: "name", value: clean, start: w.start, end: w.end });
    }
  }

  // Deduplicate
  const seen = new Set();
  const unique = [];
  for (const e of entities) {
    const key = e.type + ":" + e.value;
    if (!seen.has(key)) {
      seen.add(key);
      unique.push(e);
    }
  }
  return unique;
}

function renderResult(data) {
  currentData = data;
  transcript.innerHTML = "";

  const player = mediaType === "video" ? mediaVideo : mediaPlayer;
  const other = mediaType === "video" ? mediaPlayer : mediaVideo;
  player.style.display = "block";
  other.style.display = "none";

  const fileUrl = `/api/recordings/${data.id}/file`;
  player.src = fileUrl;
  player.load();

  let notes = data.notes || {};
  let segments = data.segments || [];
  let fullText = data.full_text || "";

  if (kvkkEnabled) {
    const entities = buildEntitiesFromData(data);
    fullText = maskTextWithEntities(fullText, entities);
    segments = segments.map(seg => ({ ...seg, text: maskTextWithEntities(seg.text, entities) }));
    notes = {
      ...notes,
      summary: maskTextWithEntities(notes.summary || "", entities),
      headings: (notes.headings || []).map(h => maskTextWithEntities(h, entities)),
      action_items: (notes.action_items || []).map(a => maskTextWithEntities(a, entities)),
    };
  }

  document.getElementById("tab-summary").innerHTML = `<p>${escapeHtml(notes.summary || "")}</p>`;
  document.getElementById("tab-headings").innerHTML = notes.headings && notes.headings.length
    ? `<ul>${notes.headings.map(h => `<li>${escapeHtml(h)}</li>`).join("")}</ul>`
    : `<p class="empty">Ana başlık bulunamadı.</p>`;
  document.getElementById("tab-actions").innerHTML = notes.action_items && notes.action_items.length
    ? `<ul>${notes.action_items.map(a => `<li>${escapeHtml(a)}</li>`).join("")}</ul>`
    : `<p class="empty">Eylem maddesi bulunamadı.</p>`;

  segments.forEach(seg => {
    const el = document.createElement("div");
    el.className = "segment";
    el.dataset.start = seg.start;
    el.dataset.end = seg.end;
    el.innerHTML = `<span class="ts">${formatTs(seg.start)}</span>${escapeHtml(seg.text)}`;
    el.addEventListener("click", () => {
      player.currentTime = seg.start;
      player.play();
      document.querySelectorAll(".segment").forEach(s => s.classList.remove("active"));
      el.classList.add("active");
    });
    transcript.appendChild(el);
  });

  player.addEventListener("timeupdate", () => {
    const t = player.currentTime;
    let active = null;
    segments.forEach(seg => {
      if (t >= seg.start && t <= seg.end) active = seg;
    });
    document.querySelectorAll(".segment").forEach(s => s.classList.remove("active"));
    if (active) {
      const els = transcript.children;
      for (let el of els) {
        if (parseFloat(el.dataset.start) === active.start) {
          el.classList.add("active");
          el.scrollIntoView({ behavior: "smooth", block: "center" });
          break;
        }
      }
    }
  });

  exportBtns.forEach(btn => {
    btn.onclick = () => {
      const fmt = btn.dataset.fmt;
      if (fmt === "censored-audio") {
        window.location.href = `/api/recordings/${data.id}/export/censored-audio`;
      } else {
        const kvkkParam = kvkkEnabled ? "?kvkk=1" : "";
        window.location.href = `/api/export/${data.id}/${fmt}${kvkkParam}`;
      }
    };
  });

  // Yükleme alanını yeniden kullanılabilir kıl
  currentRecording = null;
  fileInput.value = "";
  const hint = dropArea.querySelector("#dropHint");
  if (hint) hint.textContent = "Ses veya video dosyasını buraya sürükleyin veya seçin";
  startBtn.disabled = true;
}

function formatTs(s) {
  const m = Math.floor(s / 60);
  const sec = Math.floor(s % 60);
  return `${m}:${sec.toString().padStart(2, "0")}`;
}

function escapeHtml(t) {
  return String(t || "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

archiveToggle.addEventListener("click", () => {
  archiveDrawer.classList.toggle("hidden");
  if (!archiveDrawer.classList.contains("hidden")) loadArchive();
});
archiveClose.addEventListener("click", () => archiveDrawer.classList.add("hidden"));

let archiveDebounceTimer = null;

archiveSearch.addEventListener("input", (e) => {
  clearTimeout(archiveDebounceTimer);
  archiveDebounceTimer = setTimeout(() => {
    loadArchive(e.target.value.trim());
  }, 300);
});

async function loadArchive(q = "") {
  try {
    const url = q ? `/api/recordings?q=${encodeURIComponent(q)}` : "/api/recordings";
    const res = await fetch(url);
    const list = await res.json();
    archiveList.innerHTML = list.map(r => {
      const created = formatArchiveDate(r.created_at);
      return `
        <li class="archive-item" onclick="loadRecording(${r.id})">
          <div class="archive-info">
            <div class="archive-name">${escapeHtml(r.original_name)}</div>
            <div class="archive-meta">${created} • ${r.model}</div>
          </div>
          <button class="archive-delete" onclick="event.stopPropagation(); deleteRecording(${r.id}, this.closest('.archive-item'))">🗑️ Sil</button>
        </li>
      `;
    }).join("");
  } catch (e) {}
}

function formatArchiveDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  const day = String(d.getDate()).padStart(2, "0");
  const month = String(d.getMonth() + 1).padStart(2, "0");
  const year = d.getFullYear();
  const hours = String(d.getHours()).padStart(2, "0");
  const minutes = String(d.getMinutes()).padStart(2, "0");
  return `${day}.${month}.${year} ${hours}:${minutes}`;
}

window.deleteRecording = async (id, el) => {
  if (!confirm("Bu kaydı silmek istediğinize emin misiniz?")) return;
  try {
    const res = await fetch(`/api/recordings/${id}`, { method: "DELETE" });
    if (!res.ok) {
      alert("Kayıt silinirken bir hata oluştu.");
      return;
    }
    // Remove from DOM
    if (el) el.remove();
    // If the deleted recording is currently open, clear the screen
    if (currentData && currentData.id === id) {
      currentData = null;
      transcript.innerHTML = '<p class="empty">Kayıt silindi. Yeni bir kayıt yükleyin.</p>';
      mediaPlayer.src = "";
      mediaPlayer.load();
      mediaVideo.src = "";
      mediaVideo.load();
      document.getElementById("tab-summary").innerHTML = "";
      document.getElementById("tab-headings").innerHTML = '<p class="empty">Ana başlık bulunamadı.</p>';
      document.getElementById("tab-actions").innerHTML = '<p class="empty">Eylem maddesi bulunamadı.</p>';
    }
  } catch (e) {
    alert("Kayıt silinirken bir hata oluştu.");
  }
};

window.loadRecording = async (id) => {
  try {
    const res = await fetch(`/api/recordings/${id}`);
    const data = await res.json();
    renderResult(data);
    archiveDrawer.classList.add("hidden");
  } catch (e) {}
};

tabBtns.forEach(btn => {
  btn.addEventListener("click", () => {
    tabBtns.forEach(b => b.classList.remove("active"));
    tabContents.forEach(c => c.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
  });
});

loadArchive();
