import re


def _extract_numbers_dates(text):
    items = []
    date_patterns = [
        r"\d{1,2}[./]\d{1,2}[./]\d{2,4}",
        r"\d{1,2} (ocak|subat|mart|nisan|mayis|haziran|temmuz|agustos|eylul|ekim|kasim|aralik) \d{2,4}",
        r"\d{4}-\d{2}-\d{2}",
    ]
    for pat in date_patterns:
        for m in re.finditer(pat, text, re.IGNORECASE):
            items.append(m.group(0))

    number_pattern = r"\b\d+[.,]?\d*\s*(tl|usd|euro|dolar|yuz|bin|milyon|kilo|metre|saniye|dakika|saat|gun|hafta|ay|yil|tl\b)"
    for m in re.finditer(number_pattern, text, re.IGNORECASE):
        items.append(m.group(0))

    seen = set()
    unique = []
    for it in items:
        if it not in seen:
            seen.add(it)
            unique.append(it)
    return unique[:10]


def _extract_action_items(text):
    keywords = [
        "yapilacak", "yapılacak",
        "karar verildi", "karar",
        "odev", "ödev",
        "teslim", "teslim edilecek",
        "gorev", "görev",
        "not alindi", "not alındı",
        "gerekiyor", "gerekli",
        "hazırlanması", "hazırlanacak",
        "tamamlanacak",
        "görüşülecek",
        "bir araya geleceğiz", "bir araya gelecegiz",
        "planlanacak",
        "kontrol edilecek",
        "meli", "malı",
        "sorumlu",
    ]
    sentences = re.split(r"[.!?]\s+", text)
    items = []
    for s in sentences:
        s = s.strip()
        if not s:
            continue
        for kw in keywords:
            if kw.lower() in s.lower():
                items.append(s)
                break
    return items[:10]


def _extract_headings(text):
    sentences = re.split(r"[.!?]\s+", text)
    headings = []
    for s in sentences:
        s = s.strip()
        if len(s) > 8 and len(s) < 100:
            headings.append(s)
    return headings[:8]


def _summarize(full_text):
    sentences = re.split(r"(?<=[.!?])\s+", full_text.strip())
    selected = []
    for s in sentences:
        s = s.strip()
        if s:
            selected.append(s)
        if len(selected) >= 6:
            break
    return " ".join(selected) if selected else full_text


def generate_notes(full_text):
    summary = _summarize(full_text)
    headings = _extract_headings(full_text)
    numbers_dates = _extract_numbers_dates(full_text)
    action_items = _extract_action_items(full_text)

    return {
        "summary": summary,
        "headings": headings,
        "numbers_dates": numbers_dates,
        "action_items": action_items,
    }
