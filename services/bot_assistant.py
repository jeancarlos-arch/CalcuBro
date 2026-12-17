import os
import re
import json
import urllib.request
from kivy.app import App

from services.net_utils import get_ssl_context

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(override=False):
        env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
        if not os.path.exists(env_path):
            return False
        try:
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if override or k not in os.environ:
                        os.environ[k] = v
            return True
        except Exception:
            return False

try:
    from groq import Groq
except ImportError:
    Groq = None

load_dotenv(override=True)


def _load_groq_api_key():
    """Obtiene GROQ_API_KEY desde entorno, .env o services/runtime_config.json (APK)."""
    key = (os.getenv("GROQ_API_KEY") or "").strip()
    if key:
        return key
    cfg_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runtime_config.json")
    if os.path.exists(cfg_path):
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return str(data.get("GROQ_API_KEY") or "").strip()
        except Exception:
            pass
    return ""


def _get_store():
    app = App.get_running_app()
    return app.data_store if app and hasattr(app, "data_store") else None


def _save_store(store):
    for method_name in ("save", "save_data", "persist"):
        if hasattr(store, method_name):
            getattr(store, method_name)()
            break


def crear_materia(nombre_materia: str) -> str:
    store = _get_store()
    if not store:
        return "Error interno: no se pudo acceder a los datos de la aplicación."

    nombre_limpio = nombre_materia.strip()
    if not nombre_limpio:
        return "El nombre de la materia no puede estar vacío."

    existe = next(
        (s for s in store.subjects if s.get("n", "").lower() == nombre_limpio.lower()),
        None
    )
    if existe:
        return f"La materia '{existe.get('n')}' ya está registrada."

    store.subjects.append({"n": nombre_limpio, "categories": []})
    _save_store(store)
    return f"Listo: creé la materia '{nombre_limpio}'."


def agregar_nota(materia: str, categoria: str, nombre_evaluacion: str, nota: float) -> str:
    store = _get_store()
    if not store:
        return "Error interno: no se pudo acceder a los datos de la aplicación."

    nota = float(nota)
    if nota < 0 or nota > 10:
        return "La nota debe estar entre 0 y 10."

    target_subj = next(
        (s for s in store.subjects if materia.lower() in s.get("n", "").lower()),
        None
    )
    if not target_subj:
        disponibles = [s.get("n") for s in store.subjects]
        return f"No encontré la materia '{materia}'. Materias registradas: {disponibles}."

    categories = target_subj.setdefault("categories", [])
    target_cat = next(
        (c for c in categories if categoria.lower() in c.get("n", "").lower()),
        None
    )

    if not target_cat:
        target_cat = {"n": categoria.capitalize(), "w": 0.0, "m": "a", "it": []}
        categories.append(target_cat)

    target_cat.setdefault("it", []).append({"n": nombre_evaluacion, "g": nota})
    _save_store(store)
    return (
        f"Listo: agregué '{nombre_evaluacion}' con nota {nota:.2f} "
        f"en '{target_cat['n']}' de {target_subj['n']}."
    )


def agregar_clase_horario(dia: str, nombre_clase: str, hora: str, aula: str = "Por definir") -> str:
    store = _get_store()
    if not store or not hasattr(store, "schedule"):
        return "Error interno: no se pudo acceder al horario."

    dias_map = {
        "lunes": 0,
        "martes": 1,
        "miercoles": 2,
        "miércoles": 2,
        "jueves": 3,
        "viernes": 4,
    }
    idx = dias_map.get(dia.strip().lower())
    if idx is None:
        return "El día debe ser Lunes, Martes, Miércoles, Jueves o Viernes."

    while len(store.schedule) < 5:
        store.schedule.append([])

    store.schedule[idx].append({
        "n": nombre_clase.strip(),
        "h": hora.strip(),
        "a": (aula or "Por definir").strip(),
    })
    _save_store(store)
    return f"Listo: agregué '{nombre_clase}' el {dia.capitalize()} a las {hora}."


TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "crear_materia",
            "description": "Crea una nueva materia o asignatura en CalcuBro.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre_materia": {"type": "string", "description": "Nombre de la materia (ej. Inglés, Cálculo)"}
                },
                "required": ["nombre_materia"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "agregar_nota",
            "description": "Agrega una calificación dentro de una materia y módulo/categoría.",
            "parameters": {
                "type": "object",
                "properties": {
                    "materia": {"type": "string", "description": "Nombre de la materia"},
                    "categoria": {"type": "string", "description": "Módulo o rubro (Deberes, Parciales, Talleres)"},
                    "nombre_evaluacion": {"type": "string", "description": "Nombre del deber o examen"},
                    "nota": {"type": "number", "description": "Nota numérica entre 0 y 10"},
                },
                "required": ["materia", "categoria", "nombre_evaluacion", "nota"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "agregar_clase_horario",
            "description": "Agrega una clase al horario semanal de Lunes a Viernes.",
            "parameters": {
                "type": "object",
                "properties": {
                    "dia": {"type": "string", "description": "Día de la semana (Lunes a Viernes)"},
                    "nombre_clase": {"type": "string", "description": "Nombre de la materia o clase"},
                    "hora": {"type": "string", "description": "Hora de la clase (ej. 8am, 08:00 - 10:00)"},
                    "aula": {"type": "string", "description": "Aula o laboratorio"},
                },
                "required": ["dia", "nombre_clase", "hora"],
            },
        },
    },
]

FUNC_MAP = {
    "crear_materia": crear_materia,
    "agregar_nota": agregar_nota,
    "agregar_clase_horario": agregar_clase_horario,
}


def _procesar_local(mensaje: str) -> str:
    txt = mensaje.strip()
    low = txt.lower()

    m_mat = re.search(
        r"(?:crea|crear|agrega|agregar|añade|añadir)\s+(?:una\s+)?(?:materia|asignatura|clase)(?:\s+(?:que\s+diga|llamada|de))?\s+([a-záéíóúñ0-9\s]+)$",
        low,
    )
    if m_mat:
        nombre = m_mat.group(1).strip().title()
        if nombre.lower() not in ("una materia", "materia", ""):
            return crear_materia(nombre)

    m_nota = re.search(
        r"(\d+(?:[.,]\d+)?)\s+en\s+(.+?)\s+(?:en|dentro\s+de)\s+(.+?)\s+de\s+(.+)$",
        low,
    )
    if m_nota:
        val = float(m_nota.group(1).replace(",", "."))
        return agregar_nota(
            m_nota.group(4).strip().title(),
            m_nota.group(3).strip().capitalize(),
            m_nota.group(2).strip().capitalize(),
            val,
        )

    m_dia = re.search(r"\b(lunes|martes|mi[eé]rcoles|jueves|viernes)\b", low)
    m_hora = re.search(r"\b(\d{1,2}(?::\d{2})?\s*(?:am|pm|a\.m\.|p\.m\.|horas)?)\b", low)
    if m_dia and m_hora and any(w in low for w in ("clase", "horario", "añade", "agrega")):
        m_subj = re.search(r"clase\s+(?:de\s+)?([a-záéíóúñ]+)", low)
        nombre_clase = m_subj.group(1).title() if m_subj else "Clase"
        return agregar_clase_horario(m_dia.group(1), nombre_clase, m_hora.group(1))

    return (
        "No entendí el formato. Prueba con:\n"
        "• 'Crea una materia llamada Inglés'\n"
        "• 'Ponme 9.5 en Deber 1 en Deberes de Inglés'\n"
        "• 'Añade clase de Inglés el martes a las 8am'"
    )


def _call_groq_rest(api_key, payload):
    """Llama directamente a la API REST de Groq usando urllib (compatible con Android sin pydantic-core)."""
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "StudyMate/1.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20, context=get_ssl_context()) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]


class CalcuBroBot:
    def __init__(self):
        load_dotenv(override=True)
        self.api_key = _load_groq_api_key()
        self.client = Groq(api_key=self.api_key) if (self.api_key and Groq is not None) else None
        self.model_id = "openai/gpt-oss-120b"

    def procesar_mensaje(self, mensaje_usuario: str) -> str:
        if not self.api_key:
            return _procesar_local(mensaje_usuario)

        store = _get_store()
        contexto_materias = []
        if store:
            for s in store.subjects:
                cats = [c.get("n") for c in s.get("categories", [])]
                contexto_materias.append(f"- {s.get('n')} (módulos: {cats})")

        system_prompt = (
            "Eres el asistente de CalcuBro. Responde en español de forma breve y amable.\n"
            "Usa las herramientas disponibles para crear materias, agregar notas o añadir clases al horario.\n"
            "Si falta un dato obligatorio (como el nombre de la materia o la nota), pregúntalo.\n"
            "Materias actuales del estudiante:\n"
            + ("\n".join(contexto_materias) if contexto_materias else "Ninguna materia registrada aún.")
        )

        payload = {
            "model": self.model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": mensaje_usuario},
            ],
            "tools": TOOLS_SCHEMA,
            "tool_choice": "auto",
            "temperature": 0.2,
        }

        try:
            if self.client is not None:
                chat = self.client.chat.completions.create(**payload)
                msg = chat.choices[0].message
                tool_calls = msg.tool_calls
                content = msg.content
                if tool_calls:
                    resultados = []
                    for call in tool_calls:
                        fn = FUNC_MAP.get(call.function.name)
                        if fn:
                            args = json.loads(call.function.arguments or "{}")
                            resultados.append(fn(**args))
                    return "\n".join(resultados) if resultados else "Acción completada."
                return content or "Listo."

            msg = _call_groq_rest(self.api_key, payload)
            tool_calls = msg.get("tool_calls") or []
            if tool_calls:
                resultados = []
                for call in tool_calls:
                    fn_info = call.get("function") or {}
                    fn = FUNC_MAP.get(fn_info.get("name"))
                    if fn:
                        args = json.loads(fn_info.get("arguments") or "{}")
                        resultados.append(fn(**args))
                return "\n".join(resultados) if resultados else "Acción completada."
            return msg.get("content") or "Listo."
        except Exception as exc:
            local_resp = _procesar_local(mensaje_usuario)
            if not local_resp.startswith("No entendí el formato"):
                return local_resp
            return f"No pude conectar con el asistente IA ({exc}).\n\n{local_resp}"