import os
import json
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify, send_file, render_template, abort
from werkzeug.utils import secure_filename

from services.transcribe_service import transcribe_file
from services.notes_service import generate_notes
from services.export_service import export_docx, export_pdf
from services.kvkk_audio_service import process_kvkk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
DB_PATH = os.path.join(BASE_DIR, "recordings.db")
ALLOWED_EXTENSIONS = {
    "mp3", "wav", "m4a", "ogg", "mp4", "mkv", "webm",
}

os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024  # 500 MB


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS recordings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            original_name TEXT NOT NULL,
            file_path TEXT NOT NULL,
            duration REAL DEFAULT 0,
            model TEXT DEFAULT 'small',
            language TEXT DEFAULT 'tr',
            full_text TEXT,
            segments TEXT,
            words TEXT,
            summary TEXT,
            headings TEXT,
            numbers_dates TEXT,
            action_items TEXT,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    # Migration: add words column if missing
    cols = [r[1] for r in conn.execute("PRAGMA table_info(recordings)").fetchall()]
    if "words" not in cols:
        conn.execute("ALTER TABLE recordings ADD COLUMN words TEXT")
    conn.commit()
    conn.close()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/recordings", methods=["GET"])
def list_recordings():
    conn = get_db()
    q = request.args.get("q", "").strip()
    if q:
        like = f"%{q.lower()}%"
        rows = conn.execute(
            """
            SELECT id, original_name, duration, model, language, created_at
            FROM recordings
            WHERE LOWER(original_name) LIKE ?
               OR LOWER(full_text) LIKE ?
               OR LOWER(summary) LIKE ?
            ORDER BY id DESC
            """,
            (like, like, like),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, original_name, duration, model, language, created_at FROM recordings ORDER BY id DESC"
        ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/recordings/<int:rec_id>", methods=["GET"])
def get_recording(rec_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM recordings WHERE id = ?", (rec_id,)).fetchone()
    conn.close()
    if not row:
        abort(404)
    data = dict(row)
    data["segments"] = json.loads(data["segments"] or "[]")
    data["words"] = json.loads(data["words"] or "[]")
    data["headings"] = json.loads(data["headings"] or "[]")
    data["numbers_dates"] = json.loads(data["numbers_dates"] or "[]")
    data["action_items"] = json.loads(data["action_items"] or "[]")
    return jsonify(data)


@app.route("/api/recordings/<int:rec_id>", methods=["DELETE"])
def delete_recording(rec_id):
    conn = get_db()
    row = conn.execute("SELECT file_path FROM recordings WHERE id = ?", (rec_id,)).fetchone()
    if not row:
        conn.close()
        abort(404)
    try:
        if os.path.exists(row["file_path"]):
            os.remove(row["file_path"])
    except OSError:
        pass
    conn.execute("DELETE FROM recordings WHERE id = ?", (rec_id,))
    conn.commit()
    conn.close()
    return jsonify({"status": "deleted"})


@app.route("/api/transcribe", methods=["POST"])
def transcribe():
    if "file" not in request.files:
        return jsonify({"error": "Dosya yuklenemedi"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "Dosya secilmedi"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "Desteklenmeyen dosya turu"}), 400

    model = request.form.get("model", "small")
    if model not in ("base", "small"):
        model = "small"

    original_name = secure_filename(file.filename)
    saved_name = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{original_name}"
    file_path = os.path.join(UPLOAD_DIR, saved_name)
    file.save(file_path)

    try:
        result = transcribe_file(file_path, model=model, language="tr")
    except Exception as exc:
        if os.path.exists(file_path):
            os.remove(file_path)
        return jsonify({"error": str(exc)}), 500

    notes = generate_notes(result["full_text"])

    conn = get_db()
    cur = conn.execute(
        """
        INSERT INTO recordings
        (filename, original_name, file_path, duration, model, language,
         full_text, segments, words, summary, headings, numbers_dates, action_items, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            saved_name,
            original_name,
            file_path,
            result.get("duration", 0),
            model,
            "tr",
            result["full_text"],
            json.dumps(result["segments"], ensure_ascii=False),
            json.dumps([s.get("words", []) for s in result["segments"]], ensure_ascii=False),
            notes.get("summary", ""),
            json.dumps(notes.get("headings", []), ensure_ascii=False),
            json.dumps(notes.get("numbers_dates", []), ensure_ascii=False),
            json.dumps(notes.get("action_items", []), ensure_ascii=False),
            datetime.now().isoformat(),
        ),
    )
    conn.commit()
    rec_id = cur.lastrowid
    conn.close()

    return jsonify({
        "id": rec_id,
        "full_text": result["full_text"],
        "segments": result["segments"],
        "notes": notes,
    })


@app.route("/api/export/<int:rec_id>/<fmt>", methods=["GET"])
def export(rec_id, fmt):
    if fmt not in ("txt", "srt", "md", "docx", "pdf"):
        abort(400)

    conn = get_db()
    row = conn.execute("SELECT * FROM recordings WHERE id = ?", (rec_id,)).fetchone()
    conn.close()
    if not row:
        abort(404)
    row = dict(row)

    kvkk = request.args.get("kvkk", "0") == "1"

    segments = json.loads(row["segments"] or "[]")
    full_text = row["full_text"] or ""
    headings = json.loads(row["headings"] or "[]")
    action_items = json.loads(row["action_items"] or [])

    # Apply KVKK masking to text fields when requested
    if kvkk:
        words_flat = []
        for seg in segments:
            for w in seg.get("words", []):
                words_flat.append(w)
        from services.kvkk_audio_service import detect_kvkk_entities, mask_text
        entities = detect_kvkk_entities(full_text, words_flat)
        full_text = mask_text(full_text, entities)
        headings = [mask_text(h, entities) for h in headings]
        action_items = [mask_text(a, entities) for a in action_items]
        row["summary"] = mask_text(row.get("summary") or "", entities)

    if fmt == "txt":
        content = f"{row['original_name']}\n{'-'*40}\n\n{full_text}\n"
        mimetype = "text/plain"
        ext = "txt"
        tmp_path = os.path.join(UPLOAD_DIR, f"export_{rec_id}.{ext}")
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(content)
    elif fmt == "srt":
        lines = []
        for i, seg in enumerate(segments, 1):
            start = format_srt_time(seg["start"])
            end = format_srt_time(seg["end"])
            lines.append(str(i))
            lines.append(f"{start} --> {end}")
            lines.append(seg["text"])
            lines.append("")
        content = "\n".join(lines)
        mimetype = "application/x-subrip"
        ext = "srt"
        tmp_path = os.path.join(UPLOAD_DIR, f"export_{rec_id}.{ext}")
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(content)
    elif fmt == "md":
        content = f"# {row['original_name']}\n\n"
        content += f"## Ozet\n\n{row['summary'] or ''}\n\n"
        if headings:
            content += "## Ana Konu Basliklari\n\n"
            for h in headings:
                content += f"- {h}\n"
            content += "\n"
        if action_items:
            content += "## Eylem Maddeleri\n\n"
            for a in action_items:
                content += f"- {a}\n"
            content += "\n"
        content += "## Tam Metin\n\n"
        content += full_text
        mimetype = "text/markdown"
        ext = "md"
        tmp_path = os.path.join(UPLOAD_DIR, f"export_{rec_id}.{ext}")
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(content)
    elif fmt == "docx":
        tmp_path = export_docx(rec_id, row, segments, full_text, headings, action_items)
        mimetype = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        ext = "docx"
    else:  # pdf
        tmp_path = export_pdf(rec_id, row, segments, full_text, headings, action_items)
        mimetype = "application/pdf"
        ext = "pdf"

    return send_file(tmp_path, as_attachment=True, download_name=f"{row['original_name']}.{ext}", mimetype=mimetype)


@app.route("/api/recordings/<int:rec_id>/export/censored-audio", methods=["GET"])
def export_censored_audio(rec_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM recordings WHERE id = ?", (rec_id,)).fetchone()
    conn.close()
    if not row:
        abort(404)
    row = dict(row)

    segments = json.loads(row["segments"] or "[]")
    full_text = row["full_text"] or ""

    # Build flat word list with timestamps
    words_flat = []
    for seg in segments:
        for w in seg.get("words", []):
            words_flat.append(w)

    from services.kvkk_audio_service import censor_audio

    input_path = row["file_path"]
    output_path = os.path.join(UPLOAD_DIR, f"censored_{rec_id}.wav")
    censor_audio(input_path, output_path, full_text, words_flat)

    return send_file(output_path, as_attachment=True, download_name=f"censored_{row['original_name']}.wav", mimetype="audio/wav")


def format_srt_time(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


@app.route("/api/recordings/<int:rec_id>/file", methods=["GET"])
def serve_file(rec_id):
    conn = get_db()
    row = conn.execute("SELECT file_path FROM recordings WHERE id = ?", (rec_id,)).fetchone()
    conn.close()
    if not row or not os.path.exists(row["file_path"]):
        abort(404)
    return send_file(row["file_path"])


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
