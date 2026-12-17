"""Servicio de reconocimiento de horarios desde imagen (OCR gratuito y parser de clases)."""

import base64
import difflib
import io
import json
import mimetypes
import os
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request

from services.net_utils import get_ssl_context

DAY_TOKENS = [
    (0, ('lunes', 'lun')),
    (1, ('martes', 'mar')),
    (2, ('miércoles', 'miercoles', 'mié', 'mie')),
    (3, ('jueves', 'jue')),
    (4, ('viernes', 'vie')),
]

TIME_RANGE_RE = re.compile(r'(\d{1,2}:\d{2})\s*(?:[-–—a]|hasta)?\s*(\d{1,2}:\d{2})?', re.IGNORECASE)
ROOM_RE = re.compile(
    r'\b((?:aula|lab\.?|laboratorio|salon|salón|bloque)\s*[-.:]?\s*[A-Za-z0-9. -]+|[A-Z]-\d{2,4})\b|\b\d{1,2}\.\s+[A-ZÁÉÍÓÚÑ][A-Za-záéíóúñ]+',
    re.IGNORECASE,
)

GRID_DAY_HEADERS = [
    (0, ('lu', 'lun', 'lunes')),
    (1, ('ma', 'mar', 'martes')),
    (2, ('mi', 'mie', 'mié', 'miercoles', 'miércoles')),
    (3, ('ju', 'jue', 'jueves')),
    (4, ('vi', 'vie', 'viernes')),
]


def _normalize_hour(hhmm):
    parts = hhmm.split(':')
    return f"{int(parts[0]):02d}:{int(parts[1]):02d}"


def _is_room_line(text):
    t = text.strip()
    if not t:
        return False
    return bool(
        re.search(r'\b(?:lab\.?|laboratorio|aula|sal[oó]n|bloque)\b', t, re.IGNORECASE)
        or re.match(r'^\d{1,2}\.\s+[A-Za-zÁÉÍÓÚÑ]', t)
        or re.match(r'^[A-Z]-\d{2,4}$', t)
    )


def _extract_slot_times(line_text, fallback_next_min=None):
    """Extrae (start_min, end_min) de una etiqueta de hora de tabla como '7:00-8:00' o '8:0029.00'."""
    m = re.match(r'^(\d{1,2}):(\d{2})', line_text.strip())
    if not m:
        return None
    sh, sm = int(m.group(1)), int(m.group(2))
    if not (0 <= sh <= 23 and 0 <= sm <= 59):
        return None
    start_min = sh * 60 + sm

    rest = line_text.strip()[m.end():]
    m2 = re.search(r'(\d{1,2})[:.](\d{2})', rest)
    if m2:
        eh, em = int(m2.group(1)), int(m2.group(2))
        if len(m2.group(1)) == 2 and eh > 23 and m2.group(1)[0] == '2':
            # Caso OCR '8:0029.00' donde '-' fue leído como '2' antes de '9.00'
            eh = int(m2.group(1)[1])
        if 0 <= eh <= 23 and 0 <= em <= 59 and (eh * 60 + em) > start_min:
            return (start_min, eh * 60 + em)

    end_min = fallback_next_min if (fallback_next_min and fallback_next_min > start_min) else start_min + 60
    return (start_min, end_min)


def _fmt_min(total_min):
    return f"{(total_min // 60) % 24:02d}:{total_min % 60:02d}"


def parse_ocr_overlay(overlay_data):
    """Parsea horarios en formato tabla/cuadrícula usando las coordenadas (Left, MinTop) de OCR.space."""
    lines = (overlay_data or {}).get('Lines') or []
    if not lines:
        return []

    parsed_lines = []
    for ln in lines:
        words = ln.get('Words') or []
        if not words:
            continue
        left = min(w.get('Left', 0) for w in words)
        right = max(w.get('Left', 0) + w.get('Width', 0) for w in words)
        parsed_lines.append({
            'text': (ln.get('LineText') or '').strip(),
            'top': float(ln.get('MinTop', 0)),
            'left': float(left),
            'right': float(right),
            'cx': (float(left) + float(right)) / 2.0,
        })

    # 1. Detectar encabezados de columnas (Lu, Ma, Mi, Ju, Vi)
    day_headers = {}
    for ln in parsed_lines:
        token = re.sub(r'[^a-záéíóúñ]', '', ln['text'].lower())
        for day_idx, aliases in GRID_DAY_HEADERS:
            if token in aliases and day_idx not in day_headers:
                day_headers[day_idx] = ln

    if len(day_headers) < 3:
        return []

    ordered_days = sorted(day_headers.items(), key=lambda kv: kv[1]['cx'])
    header_top = sum(v['top'] for _, v in ordered_days) / len(ordered_days)
    centers = [v['cx'] for _, v in ordered_days]
    avg_dx = (centers[-1] - centers[0]) / max(1, len(centers) - 1)
    first_col_left = centers[0] - avg_dx * 0.55

    # 2. Detectar franjas horarias en la columna izquierda
    raw_slots = []
    for ln in parsed_lines:
        if ln['top'] <= header_top or ln['right'] > first_col_left + 15:
            continue
        m = re.match(r'^(\d{1,2}):(\d{2})', ln['text'])
        if m:
            sh, sm = int(m.group(1)), int(m.group(2))
            if 0 <= sh <= 23 and 0 <= sm <= 59:
                raw_slots.append((ln['top'], ln['text'], sh * 60 + sm))

    raw_slots.sort(key=lambda x: x[0])
    if len(raw_slots) < 2:
        return []

    slots = []
    for idx, (top_y, txt, start_m) in enumerate(raw_slots):
        next_m = raw_slots[idx + 1][2] if idx + 1 < len(raw_slots) else start_m + 60
        times = _extract_slot_times(txt, fallback_next_min=next_m)
        if times:
            slots.append({'top': top_y, 'start': times[0], 'end': times[1]})

    if not slots:
        return []

    # 3. Asignar líneas del cuerpo a su columna de día correspondiente
    col_bounds = []
    for i, (day_idx, hdr) in enumerate(ordered_days):
        left_b = (centers[i - 1] + centers[i]) / 2.0 if i > 0 else first_col_left
        right_b = (centers[i] + centers[i + 1]) / 2.0 if i + 1 < len(centers) else centers[i] + avg_dx * 0.55
        col_bounds.append((day_idx, left_b, right_b))

    classes = []
    for day_idx, left_b, right_b in col_bounds:
        col_lines = [
            ln for ln in parsed_lines
            if ln['top'] > header_top + 10 and left_b <= ln['cx'] < right_b
        ]
        col_lines.sort(key=lambda x: x['top'])
        if not col_lines:
            continue

        # Agrupar líneas en bloques de clase dentro de la columna
        blocks = []
        current_block = []
        for ln in col_lines:
            current_block.append(ln)
            if _is_room_line(ln['text']):
                blocks.append(current_block)
                current_block = []
        if current_block:
            blocks.append(current_block)

        for blk in blocks:
            room = ""
            content_lines = []
            for ln in blk:
                if _is_room_line(ln['text']) and not room:
                    room = ln['text']
                else:
                    content_lines.append(ln)

            # Si la primera línea es nombre de docente (ej. arriba a la izquierda en bloque con varias líneas), omitirla
            if len(content_lines) >= 2:
                first_ln = content_lines[0]
                col_width = right_b - left_b
                if (first_ln['left'] - left_b) < col_width * 0.22 and len(first_ln['text'].split()) <= 3:
                    # Evitar quitar si empieza con código de materia como 'III-DS'
                    if not re.match(r'^[IVX]+-', first_ln['text']):
                        content_lines = content_lines[1:]

            subject = " ".join(ln['text'] for ln in content_lines).strip()
            subject = re.sub(r'\s+', ' ', subject)
            if not subject:
                continue

            # Calcular hora inicio/fin: la primera línea suele ir pegada al borde superior de la celda
            avg_row_h = (slots[-1]['top'] - slots[0]['top']) / max(1, len(slots) - 1)
            start_y = blk[0]['top'] + avg_row_h * 0.35
            end_y = blk[-1]['top']
            start_slot = min(slots, key=lambda s: abs(s['top'] - start_y))
            end_slot = min(slots, key=lambda s: abs(s['top'] - end_y))
            if end_slot['end'] <= start_slot['start']:
                end_slot = start_slot

            classes.append({
                'n': subject,
                'd': day_idx,
                'h': f"{_fmt_min(start_slot['start'])} – {_fmt_min(end_slot['end'])}",
                'a': room or "Por definir",
                'fl': 0 if room else 1,
            })

    return classes


def _strip_level_prefix(name):
    return re.sub(r'^[IVX]{1,4}\s*-\s*[A-Z]{1,4}\s+', '', name.strip(), flags=re.IGNORECASE)


def _unify_similar_subjects(classes):
    """Unifica variantes con pequeños errores de OCR de la misma materia usando el nombre más completo."""
    if len(classes) < 2:
        return classes

    canonical_names = []
    for item in classes:
        name = re.sub(r'\s+', ' ', item.get('n', '')).strip()
        if not name:
            continue
        base_new = _strip_level_prefix(name).casefold()
        matched_idx = None
        for idx, existing in enumerate(canonical_names):
            base_ex = _strip_level_prefix(existing).casefold()
            ratio = difflib.SequenceMatcher(None, base_new, base_ex).ratio()
            if ratio >= 0.80:
                matched_idx = idx
                break
        if matched_idx is not None:
            if len(name) > len(canonical_names[matched_idx]):
                canonical_names[matched_idx] = name
        else:
            canonical_names.append(name)

    for item in classes:
        name = re.sub(r'\s+', ' ', item.get('n', '')).strip()
        if not name:
            continue
        base_new = _strip_level_prefix(name).casefold()
        for existing in canonical_names:
            base_ex = _strip_level_prefix(existing).casefold()
            if difflib.SequenceMatcher(None, base_new, base_ex).ratio() >= 0.80:
                item['n'] = existing
                break

    return classes


def parse_schedule_text(raw_text):
    """Convierte texto OCR de un horario en una lista de clases {'n', 'd', 'h', 'a', 'fl'}."""
    if not raw_text or not raw_text.strip():
        return []

    classes = []
    current_day = 0

    for raw_line in raw_text.splitlines():
        line = re.sub(r'\s+', ' ', raw_line).strip()
        if not line:
            continue

        low = line.lower()
        for day_idx, tokens in DAY_TOKENS:
            if any(re.search(rf'\b{re.escape(tok)}\b', low) for tok in tokens):
                current_day = day_idx
                break

        time_match = TIME_RANGE_RE.search(line)
        if not time_match:
            continue

        start_h = _normalize_hour(time_match.group(1))
        if time_match.group(2):
            end_h = _normalize_hour(time_match.group(2))
        else:
            sh, sm = map(int, start_h.split(':'))
            end_h = f"{(sh + 1) % 24:02d}:{sm:02d}"
        hours_str = f"{start_h} – {end_h}"

        # Extraer posible aula/laboratorio
        room = ""
        room_match = ROOM_RE.search(line)
        if room_match:
            room = room_match.group(1).strip()

        # Limpiar nombre de materia quitando día, horario y aula
        cleaned = TIME_RANGE_RE.sub(' ', line)
        if room:
            cleaned = cleaned.replace(room, ' ')
        for _, tokens in DAY_TOKENS:
            for tok in tokens:
                cleaned = re.sub(rf'\b{re.escape(tok)}\b', ' ', cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'[·•|/]+', ' ', cleaned)
        cleaned = re.sub(r'\s+', ' ', cleaned).strip(" -–:,.")

        if not cleaned:
            cleaned = "Materia detectada"

        classes.append({
            'n': cleaned,
            'd': current_day,
            'h': hours_str,
            'a': room or "Por definir",
            'fl': 0 if room else 1,
        })

    return classes


def _guess_mime(image_path):
    mime, _ = mimetypes.guess_type(image_path)
    if mime and mime.startswith('image/'):
        return mime
    return 'image/jpeg'


def _prepare_image_bytes(image_path, max_bytes=950_000):
    """Corrige orientación EXIF y reduce la imagen si supera ~950 KB para el OCR gratuito."""
    mime = _guess_mime(image_path)
    with open(image_path, 'rb') as f:
        raw_bytes = f.read()

    try:
        from PIL import Image as PILImage, ImageOps
        img = PILImage.open(io.BytesIO(raw_bytes))
        orientation = img.getexif().get(274, 1)
        needs_transpose = (orientation != 1)
        if not needs_transpose and len(raw_bytes) <= max_bytes:
            return raw_bytes, mime

        if needs_transpose:
            img = ImageOps.exif_transpose(img)

        if img.mode != 'RGB':
            img = img.convert('RGB')

        for max_dim in (1800, 1280):
            resized = img.copy()
            resized.thumbnail((max_dim, max_dim), PILImage.LANCZOS)
            for quality in (85, 72, 58, 42):
                buf = io.BytesIO()
                resized.save(buf, format='JPEG', quality=quality, optimize=True)
                data = buf.getvalue()
                if len(data) <= max_bytes:
                    return data, 'image/jpeg'
        return data, 'image/jpeg'
    except Exception:
        return raw_bytes, mime


def _ocr_with_gemini(image_path, api_key):
    """Usa Gemini API (si hay GEMINI_API_KEY) para extraer clases estructuradas en JSON."""
    raw_bytes, mime = _prepare_image_bytes(image_path)
    b64_img = base64.b64encode(raw_bytes).decode('ascii')

    prompt = (
        "Extrae todas las clases de este horario universitario y responde SOLO con un JSON array. "
        "Cada elemento debe tener: "
        '{"n": "nombre materia", "d": 0_a_4_donde_0_es_lunes, "h": "HH:MM – HH:MM", "a": "aula o lab", "fl": 0_o_1}.'
    )
    payload = {
        "contents": [{
            "parts": [
                {"text": prompt},
                {"inline_data": {"mime_type": mime, "data": b64_img}},
            ]
        }]
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={urllib.parse.quote(api_key)}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=25, context=get_ssl_context()) as resp:
        body = json.loads(resp.read().decode('utf-8'))

    text = body['candidates'][0]['content']['parts'][0]['text']
    match = re.search(r'\[.*\]', text, re.DOTALL)
    if not match:
        return [], text
    items = json.loads(match.group(0))
    normalized = []
    for item in items:
        day_idx = int(item.get('d', 0))
        day_idx = max(0, min(4, day_idx))
        normalized.append({
            'n': str(item.get('n', 'Materia')).strip() or 'Materia',
            'd': day_idx,
            'h': str(item.get('h', '08:00 – 10:00')).strip(),
            'a': str(item.get('a', 'Por definir')).strip() or 'Por definir',
            'fl': int(item.get('fl', 0)),
        })
    return normalized, text


def _ocr_with_ocrspace(image_path, api_key):
    """Usa OCR.space (capa gratuita) para extraer texto de la imagen del horario."""
    raw_bytes, mime = _prepare_image_bytes(image_path)
    b64_img = base64.b64encode(raw_bytes).decode('ascii')

    form_data = urllib.parse.urlencode({
        'apikey': api_key,
        'base64Image': f"data:{mime};base64,{b64_img}",
        'language': 'spa',
        'isTable': 'true',
        'scale': 'true',
        'isOverlayRequired': 'true',
        'OCREngine': '2',
    }).encode('utf-8')

    req = urllib.request.Request(
        'https://api.ocr.space/parse/image',
        data=form_data,
        headers={'Content-Type': 'application/x-www-form-urlencoded'},
        method='POST',
    )
    with urllib.request.urlopen(req, timeout=25, context=get_ssl_context()) as resp:
        body = json.loads(resp.read().decode('utf-8'))

    if body.get('IsErroredOnProcessing'):
        err = body.get('ErrorMessage') or ['Error al procesar la imagen']
        if isinstance(err, list):
            err = ' '.join(str(e) for e in err)
        raise RuntimeError(str(err))

    parsed_results = body.get('ParsedResults') or []
    raw_text = "\n".join(r.get('ParsedText', '') for r in parsed_results).strip()
    if parsed_results and parsed_results[0].get('TextOverlay'):
        grid_classes = parse_ocr_overlay(parsed_results[0]['TextOverlay'])
        if grid_classes:
            return _unify_similar_subjects(grid_classes), raw_text
    return _unify_similar_subjects(parse_schedule_text(raw_text)), raw_text


def extract_schedule_from_image(image_path):
    """Ejecuta el reconocimiento OCR y retorna (classes_list, raw_text, error_message)."""
    if not image_path or not os.path.exists(image_path):
        return [], '', 'No se encontró el archivo de imagen seleccionado.'

    gemini_key = os.environ.get('GEMINI_API_KEY', '').strip()
    ocrspace_key = os.environ.get('OCR_SPACE_API_KEY', 'helloworld').strip()

    try:
        if gemini_key:
            classes, raw_text = _ocr_with_gemini(image_path, gemini_key)
        else:
            classes, raw_text = _ocr_with_ocrspace(image_path, ocrspace_key)
        return classes, raw_text, None
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            return [], '', 'Límite gratuito de OCR alcanzado (429). Intenta más tarde o agrega el horario manualmente.'
        return [], '', f'Error del servidor OCR (HTTP {exc.code}).'
    except urllib.error.URLError as exc:
        reason = getattr(exc, 'reason', exc)
        if isinstance(reason, ssl.SSLError) or 'CERTIFICATE_VERIFY_FAILED' in str(reason):
            return [], '', f'Error de certificado SSL al conectar con el OCR: {reason}'
        return [], '', f'No se pudo conectar con el servidor OCR ({reason}). Verifica tu internet.'
    except Exception as exc:
        return [], '', f'No se pudo leer el horario: {exc}'
