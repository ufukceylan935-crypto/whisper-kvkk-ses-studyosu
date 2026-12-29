import os
import json
from datetime import datetime

DOCX_FONT = "Arial"
PDF_FONT_PATH = r"C:\Windows\Fonts\arial.ttf"
PDF_FONTNAME = "arial-tr"


def _fmt_hms(seconds):
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _fmt_date(iso_str):
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%d.%m.%Y %H:%M")
    except Exception:
        return iso_str


def _heading_text(row):
    return "Whisper Studio \u2014 Toplant\u0131 / Ders \u00c7\u00f6z\u00fcmleme Tutana\u011f\u0131"


def export_docx(rec_id, row, segments, full_text, headings, action_items):
    from docx import Document
    from docx.shared import Pt

    doc = Document()

    title = doc.add_heading(_heading_text(row), level=0)
    for run in title.runs:
        run.font.name = DOCX_FONT

    meta = doc.add_paragraph()
    meta.add_run("Dosya Ad\u0131: ").bold = True
    meta.add_run(f"{row['original_name']}\n")
    meta.add_run("Tarih: ").bold = True
    meta.add_run(f"{_fmt_date(row.get('created_at', ''))}\n")
    meta.add_run("Model: ").bold = True
    meta.add_run(f"{row.get('model', '')}  |  Dil: {row.get('language', '')}\n")

    doc.add_heading("1. Y\u00f6netici \u00d6zeti", level=1)
    doc.add_paragraph(row.get("summary") or "")

    doc.add_heading("2. Ana Ba\u015fl\u0131klar", level=1)
    if headings:
        for h in headings:
            doc.add_paragraph(h, style="List Bullet")
    else:
        doc.add_paragraph("Ana ba\u015fl\u0131 bulunamadı.")

    doc.add_heading("3. Eylem Maddeleri", level=1)
    if action_items:
        for a in action_items:
            doc.add_paragraph(a, style="List Bullet")
    else:
        doc.add_paragraph("Eylem maddesi bulunamadı.")

    doc.add_heading("4. Zaman Damgal\u0131 Tam De\u015fifre", level=1)
    if segments:
        for seg in segments:
            p = doc.add_paragraph()
            p.add_run(f"[{_fmt_hms(seg['start'])} \u2013 {_fmt_hms(seg['end'])}] ").bold = True
            p.add_run(seg.get("text", ""))
    else:
        doc.add_paragraph("De\u015fifre segmenti bulunamadı.")

    out_path = os.path.join("uploads", f"export_{rec_id}.docx")
    doc.save(out_path)
    return out_path


def export_pdf(rec_id, row, segments, full_text, headings, action_items):
    import fitz

    doc = fitz.open()
    page = doc.new_page()

    if not os.path.exists(PDF_FONT_PATH):
        raise FileNotFoundError(f"PDF yaz\u0131t\u0131 dosyas\u0131 bulunamadı: {PDF_FONT_PATH}")

    margin = 50
    width = page.rect.width - 2 * margin
    y = margin

    def write(text, size=11, bold=False, gap=6, fontname=PDF_FONTNAME, color=(0, 0, 0)):
        nonlocal y
        import math
        fontname_b = fontname + "-bold" if bold else fontname
        chars_per_line = max(1, int(width / (size * 0.55)))
        lines = max(1, math.ceil(len(text) / chars_per_line))
        line_height = size * 1.3
        rect_height = lines * line_height + 8
        rect = fitz.Rect(margin, y, margin + width, y + rect_height)
        page.insert_textbox(
            rect, text,
            fontname=fontname_b, fontfile=PDF_FONT_PATH,
            fontsize=size, color=color,
            align=fitz.TEXT_ALIGN_LEFT,
        )
        y += rect_height + gap
        return y

    def bullet(text, size=11, gap=4):
        nonlocal y
        write("\u2022 " + text, size=size, gap=gap)

    write(_heading_text(row), size=16, bold=True, gap=10)
    write(f"Dosya Ad\u0131: {row.get('original_name', '')}", size=11, gap=3)
    write(f"Tarih: {_fmt_date(row.get('created_at', ''))}", size=11, gap=3)
    write(f"Model: {row.get('model', '')}  |  Dil: {row.get('language', '')}", size=11, gap=10)

    write("1. Y\u00f6netici \u00d6zeti", size=13, bold=True, gap=5)
    write(row.get("summary") or "", gap=8)

    write("2. Ana Ba\u015fl\u0131klar", size=13, bold=True, gap=5)
    if headings:
        for h in headings:
            bullet(h)
    else:
        write("Ana ba\u015fl\u0131 bulunamadı.")
    y += 4

    write("3. Eylem Maddeleri", size=13, bold=True, gap=5)
    if action_items:
        for a in action_items:
            bullet(a)
    else:
        write("Eylem maddesi bulunamadı.")
    y += 4

    write("4. Zaman Damgal\u0131 Tam De\u015fifre", size=13, bold=True, gap=5)
    if segments:
        for seg in segments:
            write(f"[{_fmt_hms(seg['start'])} \u2013 {_fmt_hms(seg['end'])}] {seg.get('text', '')}", gap=3)
    else:
        write("De\u015fifre segmenti bulunamadı.")

    out_path = os.path.join("uploads", f"export_{rec_id}.pdf")
    doc.save(out_path)
    doc.close()
    return out_path
