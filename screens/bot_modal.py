import threading
from kivy.uix.modalview import ModalView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.clock import Clock
from kivy.graphics import Color, RoundedRectangle
from kivy.utils import platform

from services.bot_assistant import CalcuBroBot


class BotAssistantModal(ModalView):
    VOICE_REQUEST_CODE = 4210

    def __init__(self, on_data_updated=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (0.90, 0.62)
        self.auto_dismiss = True
        self.background_color = (0, 0, 0, 0.75)
        self.on_data_updated = on_data_updated
        self.bot = CalcuBroBot()
        self._voice_bound = False

        root = BoxLayout(orientation="vertical", padding=[16, 14, 16, 14], spacing=10)
        with root.canvas.before:
            Color(0.106, 0.149, 0.220, 1)
            rect = RoundedRectangle(pos=root.pos, size=root.size, radius=[16])
            root.bind(
                pos=lambda obj, val: setattr(rect, "pos", val),
                size=lambda obj, val: setattr(rect, "size", val),
            )

        # Encabezado
        header = BoxLayout(size_hint_y=None, height="30dp", spacing=8)
        header.add_widget(Label(
            text="\ue0b7",
            font_name="MaterialIcons",
            font_size="24sp",
            color=(0.545, 0.718, 1.0, 1),
            size_hint_x=None,
            width="28dp",
        ))
        lbl_title = Label(
            text="[b]Asistente CalcuBro[/b]",
            markup=True,
            font_size="16sp",
            color=(0.957, 0.965, 0.980, 1),
            halign="left",
            valign="middle",
        )
        lbl_title.bind(size=lbl_title.setter("text_size"))
        header.add_widget(lbl_title)
        root.add_widget(header)

        # Área de chat
        self.lbl_chat = Label(
            text="Dime o escribe qué nota quieres agregar.\nEj: [i]'Ponme 9.5 en Deber 1 en Deberes de Cálculo'[/i]",
            markup=True,
            color=(0.85, 0.89, 0.95, 1),
            font_size="13sp",
            halign="left",
            valign="top",
            padding=[10, 10],
        )
        self.lbl_chat.bind(size=self.lbl_chat.setter("text_size"))
        with self.lbl_chat.canvas.before:
            Color(0.063, 0.094, 0.153, 1)
            chat_rect = RoundedRectangle(pos=self.lbl_chat.pos, size=self.lbl_chat.size, radius=[12])
            self.lbl_chat.bind(
                pos=lambda obj, val: setattr(chat_rect, "pos", val),
                size=lambda obj, val: setattr(chat_rect, "size", val),
            )
        root.add_widget(self.lbl_chat)

        # Fila de entrada
        input_row = BoxLayout(size_hint_y=None, height="42dp", spacing=6)

        self.txt_prompt = TextInput(
            hint_text="Escribe tu orden aquí...",
            multiline=False,
            padding=[10, 10, 10, 10],
            background_normal="",
            background_active="",
            background_color=(0.12, 0.16, 0.24, 1),
            foreground_color=(0.957, 0.965, 0.980, 1),
            cursor_color=(0.545, 0.718, 1.0, 1),
            hint_text_color=(0.5, 0.55, 0.65, 1),
        )
        self.txt_prompt.bind(on_text_validate=lambda *a: self.send_message())

        self.btn_mic = Button(
            text="\ue029",
            font_name="MaterialIcons",
            font_size="20sp",
            size_hint_x=None,
            width="42dp",
            background_normal="",
            background_color=(0.173, 0.227, 0.322, 1),
            color=(0.545, 0.718, 1.0, 1),
        )
        self.btn_mic.bind(on_release=lambda *a: self.listen_voice())

        self.btn_send = Button(
            text="\ue163",
            font_name="MaterialIcons",
            font_size="20sp",
            size_hint_x=None,
            width="42dp",
            background_normal="",
            background_color=(0.337, 0.537, 0.910, 1),
            color=(1, 1, 1, 1),
        )
        self.btn_send.bind(on_release=lambda *a: self.send_message())

        input_row.add_widget(self.txt_prompt)
        input_row.add_widget(self.btn_mic)
        input_row.add_widget(self.btn_send)
        root.add_widget(input_row)

        btn_close = Button(
            text="Cerrar",
            size_hint_y=None,
            height="30dp",
            background_normal="",
            background_color=(0, 0, 0, 0),
            color=(0.627, 0.682, 0.753, 1),
            font_size="12sp",
        )
        btn_close.bind(on_release=self.dismiss)
        root.add_widget(btn_close)

        self.add_widget(root)

    def send_message(self):
        texto = self.txt_prompt.text.strip()
        if not texto:
            return
        self.txt_prompt.text = ""
        self.lbl_chat.text = f"[b]Tú:[/b] {texto}\n\n[color=8bb7ff]Procesando...[/color]"
        threading.Thread(target=self._run_bot, args=(texto,), daemon=True).start()

    def _run_bot(self, texto):
        respuesta = self.bot.procesar_mensaje(texto)
        Clock.schedule_once(lambda dt: self._on_bot_reply(texto, respuesta))

    def _on_bot_reply(self, texto, respuesta):
        self.lbl_chat.text = f"[b]Tú:[/b] {texto}\n\n[b]Asistente:[/b] {respuesta}"
        if self.on_data_updated:
            self.on_data_updated()

    def on_dismiss(self):
        self._unbind_android_voice()
        return super().on_dismiss()

    def _unbind_android_voice(self):
        if not self._voice_bound:
            return
        try:
            from android import activity
            activity.unbind(on_activity_result=self._on_android_voice_result)
        except Exception:
            pass
        self._voice_bound = False

    def listen_voice(self):
        if platform == 'android':
            self._listen_voice_android()
            return
        self.lbl_chat.text = "[color=39c98a]Escuchando micrófono... habla ahora.[/color]"
        threading.Thread(target=self._record_audio, daemon=True).start()

    def _listen_voice_android(self):
        try:
            from android.permissions import Permission, check_permission, request_permissions
            mic_perm = getattr(Permission, 'RECORD_AUDIO', 'android.permission.RECORD_AUDIO')
            if not check_permission(mic_perm):
                request_permissions([mic_perm])
                self.lbl_chat.text = "[color=f2a65a]Acepta el permiso de micrófono y vuelve a tocar el botón.[/color]"
                return

            from jnius import autoclass
            from android import activity
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Intent = autoclass('android.content.Intent')
            RecognizerIntent = autoclass('android.speech.RecognizerIntent')
            JavaString = autoclass('java.lang.String')

            m_activity = PythonActivity.mActivity
            if not m_activity:
                self.lbl_chat.text = "[color=f2a65a]La voz no está disponible en este dispositivo[/color]"
                return

            intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, JavaString('es-EC'))
            intent.putExtra(RecognizerIntent.EXTRA_PROMPT, JavaString('Di tu orden para CalcuBro'))

            if intent.resolveActivity(m_activity.getPackageManager()) is None:
                self.lbl_chat.text = "[color=f2a65a]La voz no está disponible en este dispositivo[/color]"
                return

            self._unbind_android_voice()
            activity.bind(on_activity_result=self._on_android_voice_result)
            self._voice_bound = True
            self.lbl_chat.text = "[color=39c98a]Escuchando micrófono... habla ahora.[/color]"
            m_activity.startActivityForResult(intent, self.VOICE_REQUEST_CODE)
        except Exception:
            self.lbl_chat.text = "[color=f2a65a]La voz no está disponible en este dispositivo[/color]"

    def _on_android_voice_result(self, request_code, result_code, data):
        if request_code != self.VOICE_REQUEST_CODE:
            return
        self._unbind_android_voice()
        try:
            from jnius import autoclass
            RecognizerIntent = autoclass('android.speech.RecognizerIntent')
            if result_code == -1 and data is not None:
                results = data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)
                if results and results.size() > 0:
                    texto = str(results.get(0))
                    Clock.schedule_once(lambda dt: self._fill_and_send(texto))
                    return
            Clock.schedule_once(
                lambda dt: setattr(self.lbl_chat, "text", "[color=f2a65a]No se capturó audio o se canceló.[/color]")
            )
        except Exception:
            Clock.schedule_once(
                lambda dt: setattr(self.lbl_chat, "text", "[color=f2a65a]La voz no está disponible en este dispositivo[/color]")
            )

    def _record_audio(self):
        try:
            import speech_recognition as sr
        except ImportError:
            Clock.schedule_once(
                lambda dt: setattr(
                    self.lbl_chat,
                    "text",
                    "[color=f2a65a]El reconocimiento de voz requiere SpeechRecognition y PyAudio en PC.[/color]",
                )
            )
            return

        try:
            r = sr.Recognizer()
            with sr.Microphone() as source:
                r.adjust_for_ambient_noise(source, duration=0.4)
                audio = r.listen(source, timeout=5, phrase_time_limit=10)
            texto = r.recognize_google(audio, language="es-EC")
            Clock.schedule_once(lambda dt: self._fill_and_send(texto))
        except Exception as e:
            Clock.schedule_once(
                lambda dt: setattr(self.lbl_chat, "text", f"[color=f2a65a]No pude escucharte: {e}[/color]")
            )

    def _fill_and_send(self, texto):
        self.txt_prompt.text = texto
        self.send_message()