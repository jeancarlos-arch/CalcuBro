# CalcuBro (nombre interno / paquete Android: StudyMate)

Aplicación móvil académica desarrollada en **Python 3.10.5** y **Kivy 2.3.0** para estudiantes universitarios: seguimiento de calificaciones ponderadas, cálculo predictivo de nota necesaria y simulación, horario semanal interactivo, importación de horarios mediante fotografía/OCR, asistente IA y comandos de voz, diario reflexivo, recordatorios con notificaciones en segundo plano y analítica de progreso con la mascota **Choclito**.

---

## Requisitos previos (PC)

- **Python 3.10.5**
- **Git**
- Entorno virtual de Python (`venv`)

---

## Guía de instalación y ejecución en PC

1. **Clonar el repositorio:**
   ```bash
   git clone https://github.com/jeancarlos-arch/StudyMate.git
   cd StudyMate
   ```

2. **Crear y activar el entorno virtual:**
   - En Windows (PowerShell):
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - En Linux / macOS:
     ```bash
     python -m venv venv
     source venv/bin/activate
     ```

3. **Instalar dependencias:**
   ```bash
   pip install -r requirements.txt
   ```
   > Nota: `requirements.txt` separa las dependencias multiplataforma (`Kivy==2.3.0`, `plyer`, `pillow`, `python-dotenv`, `certifi`) de las exclusivas de escritorio/Windows (`SpeechRecognition`, `kivy-deps.*`, `pywin32`, etc.). Para compilar el APK de Android se utiliza `buildozer.spec` en Linux/WSL.

4. **Variables de entorno opcionales (`.env`):**
   - `GROQ_API_KEY`: habilita el asistente IA en línea vía API REST de Groq (`openai/gpt-oss-120b`). Sin esta clave o sin conexión, el asistente funciona en modo local mediante expresiones regulares.
   - `GEMINI_API_KEY`: habilita la extracción estructurada de horarios por foto usando Gemini (`gemini-2.5-flash`).
   - `OCR_SPACE_API_KEY`: clave para el servicio OCR.space (usado por defecto si no se configura `GEMINI_API_KEY`).

5. **Ejecutar la aplicación:**
   ```bash
   python main.py
   ```

---

## Estructura del proyecto

```text
CalcuBro/
├── main.py                     # Núcleo: StudyMateApp, DataStore, temas, widgets de Choclito y navegación
├── buildozer.spec              # Configuración de compilación Android (StudyMate / org.studymate)
├── requirements.txt            # Dependencias para PC (separando paquetes solo de escritorio)
├── .gitignore                  # Exclusiones de Git (venv/, __pycache__/, .env, datos locales, bin/, *.apk)
├── README.md                   # Documentación general
│
├── assets/
│   └── fonts/
│       └── MaterialIcons-Regular.ttf
│
├── img/                        # Poses de la mascota Choclito (choclito_1.png .. choclito_7.png)
│
├── kv/                         # Vistas declarativas Kivy (.kv)
│   ├── welcome.kv
│   ├── login.kv
│   ├── home.kv
│   ├── subjects.kv
│   ├── detail.kv
│   ├── schedule.kv
│   ├── import_schedule.kv
│   ├── calc.kv
│   ├── progress.kv
│   ├── diary.kv
│   ├── remind.kv
│   └── profile.kv
│
├── screens/                    # Controladores de pantalla y modales (.py)
│   ├── __init__.py
│   ├── welcome_screen.py
│   ├── login_screen.py
│   ├── home_screen.py
│   ├── subjects_screen.py
│   ├── detail_screen.py
│   ├── schedule_screen.py
│   ├── import_screen.py
│   ├── calc_screen.py
│   ├── progress_screen.py
│   ├── diary_screen.py
│   ├── remind_screen.py
│   ├── profile_screen.py
│   └── bot_modal.py            # Modal del asistente CalcuBro (texto y voz)
│
├── service/
│   └── main.py                 # Servicio Android en primer plano (StudyMateNotifier)
│
└── services/                   # Módulos de lógica y servicios compartidos
    ├── __init__.py
    ├── bot_assistant.py        # CalcuBroBot (HTTPS Groq + respaldo offline por regex)
    ├── notifications.py        # Evaluación, deduplicación y envío de notificaciones nativas
    └── schedule_ocr.py         # OCR real de horarios (Gemini / OCR.space + parsers)
```

---

## Navegación

- **Pila de navegación:** `app.go_screen('nombre')` y `app.go_back()`.
- **Barra de navegación inferior (`NavBar`):** contiene 4 pestañas principales:
  1. **Inicio** (`home`)
  2. **Materias** (`subjects`)
  3. **Horario** (`schedule`)
  4. **Perfil** (`profile`)
- **Pantallas secundarias accesibles desde Inicio, Materias, Horario y Perfil:** `detail`, `import_schedule`, `calc`, `progress`, `diary`, `remind`, además de `welcome` y `login`.
