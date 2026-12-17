import os
import sys
import json
import shutil
import random
from kivy.config import Config

# Configuración de ventana para apariencia móvil en desarrollo de escritorio
Config.set('graphics', 'width', '390')
Config.set('graphics', 'height', '780')
Config.set('graphics', 'resizable', '1')

from kivy.app import App
from kivy.lang import Builder
from kivy.core.window import Window
from kivy.core.text import LabelBase
from kivy.uix.screenmanager import ScreenManager, SlideTransition
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.relativelayout import RelativeLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.properties import StringProperty, ColorProperty, BooleanProperty, NumericProperty
from kivy.animation import Animation
from kivy.metrics import dp
from kivy.factory import Factory
from kivy.clock import Clock
from kivy.utils import platform

# Paletas de colores: Modo Oscuro (prototipo actual) y Modo Claro (limpio y accesible)
DARK_THEME = {
    'bg_color': (0.063, 0.094, 0.153, 1),          # #101827
    'card_color': (0.106, 0.149, 0.220, 1),        # #1B2638
    'card_border': (0.173, 0.227, 0.322, 1),       # #2C3A52
    'primary_color': (0.337, 0.537, 0.910, 1),     # #5689E8
    'primary_text': (0.063, 0.094, 0.153, 1),      # Texto oscuro sobre botón primario
    'accent_blue': (0.545, 0.718, 1.0, 1),        # #8BB7FF
    'text_primary': (0.957, 0.965, 0.980, 1),      # #F4F6FA
    'text_secondary': (0.627, 0.682, 0.753, 1),    # #A0AEC0
    'nav_bg_color': (0.106, 0.149, 0.220, 1),      # #1B2638
    'nav_border': (0.173, 0.227, 0.322, 1),        # #2C3A52
    'input_bg': (0.063, 0.094, 0.153, 1),          # #101827
    'chip_inactive_bg': (0.106, 0.149, 0.220, 1),
    'chip_inactive_text': (0.627, 0.682, 0.753, 1),
    'btn_pressed': (0.137, 0.192, 0.280, 1),
    'green_color': (0.224, 0.788, 0.541, 1),       # #39C98A
    'orange_color': (0.949, 0.651, 0.353, 1),      # #F2A65A
    'bg_color_hex': '101827',
    'card_color_hex': '1b2638',
    'text_primary_hex': 'f4f6fa',
    'text_secondary_hex': 'a0aec0',
    'accent_blue_hex': '8bb7ff',
    'primary_color_hex': '5689e8',
    'green_color_hex': '39c98a',
    'orange_color_hex': 'f2a65a',
}

LIGHT_THEME = {
    'bg_color': (0.949, 0.957, 0.973, 1),          # #F2F4F8 (Fondo claro limpio)
    'card_color': (1.0, 1.0, 1.0, 1),              # #FFFFFF (Tarjeta blanca pura)
    'card_border': (0.860, 0.890, 0.930, 1),       # #DCE3ED (Borde sutil)
    'primary_color': (0.220, 0.450, 0.880, 1),     # #3873E0 (Azul primario accesible)
    'primary_text': (1.0, 1.0, 1.0, 1),             # Texto blanco sobre botón primario
    'accent_blue': (0.180, 0.420, 0.820, 1),       # #2E6BD1 (Azul para íconos/enlaces)
    'text_primary': (0.070, 0.100, 0.160, 1),      # #121A29 (Texto muy oscuro legible)
    'text_secondary': (0.420, 0.480, 0.560, 1),    # #6B7B8F (Gris medio accesible)
    'nav_bg_color': (1.0, 1.0, 1.0, 1),            # #FFFFFF (Barra inferior blanca)
    'nav_border': (0.860, 0.890, 0.930, 1),        # #DCE3ED
    'input_bg': (0.965, 0.975, 0.985, 1),          # #F6F8FB
    'chip_inactive_bg': (0.900, 0.925, 0.955, 1),
    'chip_inactive_text': (0.350, 0.410, 0.500, 1),
    'btn_pressed': (0.910, 0.930, 0.960, 1),
    'green_color': (0.130, 0.650, 0.400, 1),       # #21A666
    'orange_color': (0.880, 0.500, 0.120, 1),      # #E0801E
    'bg_color_hex': 'f2f4f8',
    'card_color_hex': 'ffffff',
    'text_primary_hex': '121a29',
    'text_secondary_hex': '6b7b8f',
    'accent_blue_hex': '2e6bd1',
    'primary_color_hex': '3873e0',
    'green_color_hex': '21a666',
    'orange_color_hex': 'e0801e',
}

# Registrar fuente de íconos MaterialIcons con ruta relativa
base_dir = os.path.dirname(os.path.abspath(__file__))
font_path = os.path.join(base_dir, 'assets', 'fonts', 'MaterialIcons-Regular.ttf')
if os.path.exists(font_path):
    LabelBase.register(name='MaterialIcons', fn_regular=font_path)

# Poses de la mascota Choclito en img/ y consejos rápidos (fieles al prototipo HTML)
CHOCLITO_POSES = {
    'party': 'choclito_1.png',
    'hero': 'choclito_2.png',
    'think': 'choclito_3.png',
    'sad': 'choclito_4.png',
    'read': 'choclito_5.png',
    'cool': 'choclito_6.png',
    'sleep': 'choclito_7.png',
}

CHOCLITO_TIPS = [
    "Un repaso de 10 minutos hoy te ahorra horas mañana.",
    "Estudia en bloques de 25 minutos y descansa 5.",
    "Cada pequeño avance suma. ¡Yo te acompaño!",
    "Pedir ayuda a tiempo también es estudiar bien.",
]


def resolve_mascot_image(pose='cool'):
    """Resuelve de forma portable la ruta de una pose en img/ con fallback seguro."""
    img_dir = os.path.join(base_dir, 'img')
    filename = CHOCLITO_POSES.get(pose, CHOCLITO_POSES['cool'])
    candidate = os.path.join(img_dir, filename)
    if os.path.exists(candidate):
        return candidate
    for fallback_name in CHOCLITO_POSES.values():
        fallback_path = os.path.join(img_dir, fallback_name)
        if os.path.exists(fallback_path):
            return fallback_path
    return ''


class ChoclitoImage(RelativeLayout):
    """Ilustración de Choclito con ruta verificada y flotación suave sin desbordar."""
    pose = StringProperty('cool')
    icon_size = NumericProperty(84)
    image_source = StringProperty('')
    bob_y = NumericProperty(0.0)

    def __init__(self, **kwargs):
        self._anim = None
        super().__init__(**kwargs)
        self._update_source()
        self.bind(pose=self._on_pose_change)

    def _on_pose_change(self, *args):
        self._update_source()

    def _update_source(self):
        self.image_source = resolve_mascot_image(self.pose)
        if self.parent is not None and self.image_source and self._anim is None:
            self._start_bob()
        elif not self.image_source:
            self._stop_bob()

    def on_parent(self, instance, parent):
        if parent is not None and self.image_source:
            self._start_bob()
        else:
            self._stop_bob()

    def _start_bob(self):
        self._stop_bob()
        if not self.image_source:
            return
        anim = (
            Animation(bob_y=dp(3), duration=1.6, t='in_out_sine')
            + Animation(bob_y=-dp(3), duration=1.6, t='in_out_sine')
        )
        anim.repeat = True
        self._anim = anim
        anim.start(self)

    def _stop_bob(self):
        Animation.cancel_all(self, 'bob_y')
        self._anim = None
        self.bob_y = 0.0


class ChoclitoBanner(ButtonBehavior, BoxLayout):
    """Bloque mascota + burbuja de diálogo adaptativa (soporta alineación izquierda o derecha)."""
    pose = StringProperty('cool')
    message = StringProperty('')
    align_right = BooleanProperty(False)
    mascot_size = NumericProperty(84)
    inside_card = BooleanProperty(False)
    force_visible = BooleanProperty(False)
    visible_active = BooleanProperty(True)
    image_source = StringProperty('')

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._update_source()
        self.bind(pose=self._on_pose_change)

    def _on_pose_change(self, *args):
        self._update_source()

    def _update_source(self):
        self.image_source = resolve_mascot_image(self.pose)

    def on_kv_post(self, base_widget):
        self._sync_order()

    def on_align_right(self, *args):
        self._sync_order()

    def _sync_order(self):
        mascot_holder = self.ids.get('mascot_holder')
        bubble_box = self.ids.get('bubble_box')
        if not mascot_holder or not bubble_box:
            return
        self.clear_widgets()
        if self.align_right:
            self.add_widget(bubble_box)
            self.add_widget(mascot_holder)
        else:
            self.add_widget(mascot_holder)
            self.add_widget(bubble_box)


Factory.register('ChoclitoImage', cls=ChoclitoImage)
Factory.register('ChoclitoBanner', cls=ChoclitoBanner)

# Importar las clases de pantallas
from screens.welcome_screen import WelcomeScreen
from screens.home_screen import HomeScreen
from screens.subjects_screen import SubjectsScreen
from screens.detail_screen import DetailScreen
from screens.schedule_screen import ScheduleScreen
from screens.import_screen import ImportScreen
from screens.calc_screen import CalcScreen
from screens.progress_screen import ProgressScreen
from screens.diary_screen import DiaryScreen
from screens.remind_screen import RemindScreen
from screens.profile_screen import ProfileScreen
from screens.login_screen import LoginScreen


# Componentes y estilos globales en KV vinculados a la app de forma reactiva
GLOBAL_KV = """
#:import dp kivy.metrics.dp

<DarkCard@BoxLayout>:
    orientation: 'vertical'
    size_hint_y: None
    height: self.minimum_height
    padding: dp(14)
    spacing: dp(8)
    canvas.before:
        Color:
            rgba: app.card_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
        Color:
            rgba: app.card_border
        Line:
            rounded_rectangle: [self.x, self.y, self.width, self.height, dp(14)]
            width: dp(1)

<PrimaryButton@Button>:
    size_hint_y: None
    height: dp(46)
    background_normal: ''
    background_down: ''
    background_color: (0, 0, 0, 0)
    color: app.primary_text
    bold: True
    font_size: '15sp'
    canvas.before:
        Color:
            rgba: app.primary_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]

<GhostButton@Button>:
    size_hint_y: None
    height: dp(44)
    background_normal: ''
    background_down: ''
    background_color: (0, 0, 0, 0)
    color: app.accent_blue
    bold: True
    font_size: '14sp'
    canvas.before:
        Color:
            rgba: app.btn_pressed if self.state == 'down' else app.card_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
        Color:
            rgba: app.card_border
        Line:
            rounded_rectangle: [self.x, self.y, self.width, self.height, dp(14)]
            width: dp(1)

<DangerButton@Button>:
    size_hint_y: None
    height: dp(42)
    background_normal: ''
    background_down: ''
    background_color: (0, 0, 0, 0)
    color: app.orange_color
    font_size: '13sp'
    canvas.before:
        Color:
            rgba: app.btn_pressed if self.state == 'down' else app.card_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]
        Color:
            rgba: app.orange_color
        Line:
            rounded_rectangle: [self.x, self.y, self.width, self.height, dp(12)]
            width: dp(1)

<ChipButton@Button>:
    is_active: False
    background_normal: ''
    background_down: ''
    background_color: (0, 0, 0, 0)
    font_size: '12sp'
    bold: True
    color: app.bg_color if self.is_active else app.text_secondary
    canvas.before:
        Color:
            rgba: app.primary_color if self.is_active else app.card_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]
        Color:
            rgba: app.card_border
        Line:
            rounded_rectangle: [self.x, self.y, self.width, self.height, dp(12)]
            width: dp(1)

<StyledTextInput@TextInput>:
    size_hint_y: None
    height: dp(40)
    multiline: False
    background_normal: ''
    background_active: ''
    background_color: (0, 0, 0, 0)
    foreground_color: app.text_primary
    cursor_color: app.accent_blue
    hint_text_color: app.text_secondary
    padding: [dp(12), dp(8)]
    canvas.before:
        Color:
            rgba: app.input_bg
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]
        Color:
            rgba: app.primary_color if self.focus else app.card_border
        Line:
            rounded_rectangle: [self.x, self.y, self.width, self.height, dp(12)]
            width: dp(1)

<RoundedSwitch@BoxLayout>:
    active: False
    on_active: pass
    size_hint: (None, None)
    size: (dp(52), dp(28))
    padding: dp(2)
    canvas.before:
        Color:
            rgba: app.green_color if self.active else app.card_border
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
    Widget:
        size_hint: (None, None)
        size: (dp(22), dp(22))
        pos: (root.x + root.width - dp(24) if root.active else root.x + dp(2), root.y + dp(3))
        canvas:
            Color:
                rgba: (1, 1, 1, 1) if root.active else app.text_secondary
            Ellipse:
                pos: self.pos
                size: self.size
    Button:
        background_color: (0, 0, 0, 0)
        size_hint: (1, 1)
        on_release:
            root.active = not root.active
            root.dispatch('on_active', root.active)

<CustomProgressBar@Widget>:
    value: 0
    bar_color: (0.224, 0.788, 0.541, 1)
    size_hint_y: None
    height: dp(7)
    canvas:
        Color:
            rgba: app.input_bg
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(4)]
        Color:
            rgba: self.bar_color if self.value > 0 else (0, 0, 0, 0)
        RoundedRectangle:
            pos: self.pos
            size: (max(dp(8), self.width * min(1.0, max(0.0, self.value / 100.0))), self.height) if self.value > 0 else (0, 0)
            radius: [dp(4)]

<TileButton@Button>:
    icon_text: ""
    title_text: ""
    markup: True
    text: f"[size=24sp][font=MaterialIcons]{self.icon_text}[/font][/size]\\n[size=12sp]{self.title_text}[/size]"
    halign: 'center'
    valign: 'middle'
    background_normal: ''
    background_down: ''
    background_color: (0, 0, 0, 0)
    color: app.accent_blue
    bold: True
    canvas.before:
        Color:
            rgba: app.btn_pressed if self.state == 'down' else app.card_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
        Color:
            rgba: app.card_border
        Line:
            rounded_rectangle: [self.x, self.y, self.width, self.height, dp(14)]
            width: dp(1)

<ProfileLinkCard@ButtonBehavior+BoxLayout>:
    icon_text: ""
    link_title: ""
    size_hint_y: None
    height: dp(50)
    padding: [dp(14), 0]
    spacing: dp(12)
    canvas.before:
        Color:
            rgba: app.btn_pressed if self.state == 'down' else app.card_color
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(14)]
        Color:
            rgba: app.card_border
        Line:
            rounded_rectangle: [self.x, self.y, self.width, self.height, dp(14)]
            width: dp(1)
    Label:
        text: root.icon_text
        font_name: 'MaterialIcons'
        font_size: '22sp'
        color: app.accent_blue
        size_hint_x: None
        width: dp(26)
        halign: 'center'
        valign: 'middle'
    Label:
        text: root.link_title
        font_size: '14sp'
        color: app.text_primary
        halign: 'left'
        valign: 'middle'
        text_size: self.size
    Label:
        text: ""
        font_name: 'MaterialIcons'
        font_size: '18sp'
        color: app.text_secondary
        size_hint_x: None
        width: dp(20)
        halign: 'right'
        valign: 'middle'

<NavBar@BoxLayout>:
    size_hint_y: None
    height: dp(62)
    padding: [dp(6), dp(4)]
    spacing: dp(4)
    canvas.before:
        Color:
            rgba: app.nav_bg_color
        Rectangle:
            pos: self.pos
            size: self.size
        Color:
            rgba: app.nav_border
        Line:
            points: [self.x, self.top, self.right, self.top]
            width: dp(1)

    Button:
        markup: True
        text: f"[size=20sp][font=MaterialIcons][/font][/size]\\n[size=10sp]Inicio[/size]"
        halign: 'center'
        font_size: '11sp'
        background_normal: ''
        background_color: (0, 0, 0, 0)
        color: app.accent_blue if app.active_tab == 'home' else app.text_secondary
        bold: app.active_tab == 'home'
        on_release: app.go_screen('home', clear_history=True)

    Button:
        markup: True
        text: f"[size=20sp][font=MaterialIcons][/font][/size]\\n[size=10sp]Materias[/size]"
        halign: 'center'
        font_size: '11sp'
        background_normal: ''
        background_color: (0, 0, 0, 0)
        color: app.accent_blue if app.active_tab == 'subjects' else app.text_secondary
        bold: app.active_tab == 'subjects'
        on_release: app.go_screen('subjects', clear_history=True)

    Button:
        markup: True
        text: f"[size=20sp][font=MaterialIcons][/font][/size]\\n[size=10sp]Horario[/size]"
        halign: 'center'
        font_size: '11sp'
        background_normal: ''
        background_color: (0, 0, 0, 0)
        color: app.accent_blue if app.active_tab == 'schedule' else app.text_secondary
        bold: app.active_tab == 'schedule'
        on_release: app.go_screen('schedule', clear_history=True)

    Button:
        markup: True
        text: f"[size=20sp][font=MaterialIcons][/font][/size]\\n[size=10sp]Perfil[/size]"
        halign: 'center'
        font_size: '11sp'
        background_normal: ''
        background_color: (0, 0, 0, 0)
        color: app.accent_blue if app.active_tab == 'profile' else app.text_secondary
        bold: app.active_tab == 'profile'
        on_release: app.go_screen('profile', clear_history=True)

<ChoclitoImage>:
    size_hint: (None, None)
    size: (dp(self.icon_size), dp(self.icon_size) + dp(6))
    opacity: 1 if self.image_source else 0
    Image:
        source: root.image_source
        size_hint: (None, None)
        size: (dp(root.icon_size), dp(root.icon_size))
        pos: (0, dp(3) + root.bob_y)
        allow_stretch: True
        keep_ratio: True

<ChoclitoBanner>:
    orientation: 'horizontal'
    size_hint_y: None
    spacing: dp(12)
    visible_active: (root.force_visible or app.mascot_enabled) and bool(root.image_source)
    height: max(dp(root.mascot_size) + dp(6), bubble_lbl.texture_size[1] + dp(24)) if self.visible_active else 0
    opacity: 1 if self.visible_active else 0
    disabled: not self.visible_active
    on_release: app.show_choclito_tip()

    AnchorLayout:
        id: mascot_holder
        anchor_x: 'center'
        anchor_y: 'center'
        size_hint: (None, 1)
        width: dp(root.mascot_size) if root.visible_active else 0
        ChoclitoImage:
            pose: root.pose
            icon_size: root.mascot_size

    BoxLayout:
        id: bubble_box
        orientation: 'vertical'
        size_hint_y: None
        height: max(dp(root.mascot_size), bubble_lbl.texture_size[1] + dp(22)) if root.visible_active else 0
        pos_hint: {'center_y': 0.5}
        padding: [dp(14), dp(10)]
        canvas.before:
            Color:
                rgba: (app.input_bg if root.inside_card else app.card_color) if root.visible_active else (0, 0, 0, 0)
            RoundedRectangle:
                pos: self.pos
                size: self.size
                radius: [dp(14)]
            Color:
                rgba: app.card_border if root.visible_active else (0, 0, 0, 0)
            Line:
                rounded_rectangle: [self.x, self.y, self.width, self.height, dp(14)]
                width: dp(1)
            Line:
                points: ([self.right - dp(1), self.center_y + dp(6), self.right + dp(6), self.center_y, self.right - dp(1), self.center_y - dp(6)] if root.align_right else [self.x + dp(1), self.center_y + dp(6), self.x - dp(6), self.center_y, self.x + dp(1), self.center_y - dp(6)]) if root.visible_active else []
                width: dp(1)
            Color:
                rgba: (app.input_bg if root.inside_card else app.card_color) if root.visible_active else (0, 0, 0, 0)
            Triangle:
                points: ([self.right + dp(5), self.center_y, self.right - dp(2), self.center_y + dp(6), self.right - dp(2), self.center_y - dp(6)] if root.align_right else [self.x - dp(5), self.center_y, self.x + dp(2), self.center_y + dp(6), self.x + dp(2), self.center_y - dp(6)]) if root.visible_active else [0, 0, 0, 0, 0, 0]
        Label:
            id: bubble_lbl
            text: root.message
            markup: True
            font_size: '13sp'
            line_height: 1.25
            color: app.text_primary
            halign: 'left'
            valign: 'middle'
            text_size: (self.width, None)
"""



class DataStore:
    """Almacén central de datos con categorías sin pesos ni porcentajes."""
    DATA_FILE = os.path.join(base_dir, 'studymate_data.json')
    LEGACY_DATA_FILE = os.path.join(base_dir, 'calcubro_data.json')

    def __init__(self, data_dir=None):
        if data_dir and os.path.abspath(data_dir) != os.path.abspath(base_dir):
            os.makedirs(data_dir, exist_ok=True)
            self.DATA_FILE = os.path.join(data_dir, 'studymate_data.json')

        # Datos del perfil del estudiante
        self.student_name = ""
        self.student_career = ""
        self.student_semester = ""
        self.is_logged_in = False

        # Tema
        self.theme = "dark"
        self.custom_primary_color = None
        self.custom_primary_text = None
        self.custom_bg_image = ""
        self.bg_overlay_alpha = 0.68

        # Materias
        self.subjects = []

        # Horario semanal
        self.schedule = [[], [], [], [], []]

        # Materia activa
        self.active_subject = ""

        # Notificaciones y configuraciones
        self.global_notifications = True
        self.class_notifications = True
        self.mascot_enabled = True

        # Recordatorios y diario
        self.reminders = []
        self.diary_entries = []
        self.diary_questions = [
            "¿Cómo te fue hoy?",
            "¿Qué aprendiste?",
            "¿Qué te costó?",
            "¿Qué quieres mejorar?",
            "¿Cuál fue tu pequeño logro?"
        ]

        # Migrar desde rutas anteriores (ej. actualización de APK en Android) y cargar estado
        self._migrate_legacy_files()
        self.load_data()

    def _migrate_legacy_files(self):
        """Copia datos existentes desde la carpeta de la app si se usa un nuevo directorio persistente."""
        target_dir = os.path.dirname(os.path.abspath(self.DATA_FILE))
        if not os.path.exists(self.DATA_FILE):
            candidates = [
                os.path.join(base_dir, 'studymate_data.json'),
                self.LEGACY_DATA_FILE,
            ]
            for old_path in candidates:
                if os.path.abspath(old_path) != os.path.abspath(self.DATA_FILE) and os.path.exists(old_path):
                    try:
                        os.makedirs(target_dir, exist_ok=True)
                        shutil.copy2(old_path, self.DATA_FILE)
                        break
                    except Exception as e:
                        print(f"[DataStore] Error al migrar datos: {e}")

        if os.path.abspath(target_dir) != os.path.abspath(base_dir):
            old_notified = os.path.join(base_dir, 'notified_keys.json')
            new_notified = os.path.join(target_dir, 'notified_keys.json')
            if os.path.exists(old_notified) and not os.path.exists(new_notified):
                try:
                    shutil.copy2(old_notified, new_notified)
                except Exception:
                    pass

    def save_data(self):
        """Guarda todo el estado en un archivo JSON local con persistencia completa."""
        payload = {
            'student_name': self.student_name,
            'student_career': self.student_career,
            'student_semester': self.student_semester,
            'is_logged_in': self.is_logged_in,
            'theme': self.theme,
            'custom_primary_color': self.custom_primary_color,
            'custom_primary_text': self.custom_primary_text,
            'custom_bg_image': self.custom_bg_image,
            'bg_overlay_alpha': self.bg_overlay_alpha,
            'subjects': self.subjects,
            'schedule': self.schedule,
            'global_notifications': self.global_notifications,
            'class_notifications': self.class_notifications,
            'mascot_enabled': self.mascot_enabled,
            'reminders': self.reminders,
            'diary_entries': self.diary_entries
        }

        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.DATA_FILE)), exist_ok=True)
            with open(self.DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(
                    payload,
                    f,
                    ensure_ascii=False,
                    indent=2
                )

        except Exception as e:
            print(f"[DataStore] Error al guardar datos: {e}")

    def load_data(self):
        """Carga el estado previo desde el archivo JSON si existe."""
        target_path = (
            self.DATA_FILE
            if os.path.exists(self.DATA_FILE)
            else (
                self.LEGACY_DATA_FILE
                if os.path.exists(self.LEGACY_DATA_FILE)
                else None
            )
        )
        if not target_path:
            return

        try:
            with open(target_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.student_name = data.get('student_name', '')
            self.student_career = data.get('student_career', '')
            self.student_semester = data.get('student_semester', '')
            self.is_logged_in = data.get(
                'is_logged_in',
                bool(self.student_name)
            )
            self.theme = data.get('theme', 'dark')
            self.custom_primary_color = data.get('custom_primary_color', None)
            self.custom_primary_text = data.get('custom_primary_text', None)
            self.custom_bg_image = data.get('custom_bg_image', '')
            self.bg_overlay_alpha = float(data.get('bg_overlay_alpha', 0.68))
            self.subjects = data.get('subjects', [])
            self.schedule = data.get('schedule', [[], [], [], [], []])
            self.global_notifications = data.get('global_notifications', True)
            self.class_notifications = data.get('class_notifications', True)
            self.mascot_enabled = data.get('mascot_enabled', True)
            self.reminders = data.get('reminders', [])
            self.diary_entries = data.get('diary_entries', [])

            # Mantener las categorías y sus evaluaciones antiguas.
            # El peso ya no se utiliza.
            for subject in self.subjects:
                categories = subject.get('categories', [])

                for category in categories:
                    category.pop('w', None)

        except Exception as e:
            print(f"[DataStore] Error al cargar datos: {e}")

    def get_active_subject_obj(self):
        """Obtiene la materia seleccionada."""

        for subject in self.subjects:
            if subject.get('n') == self.active_subject:
                return subject

        return None

    def get_category_grades(self, cat_list):
        """Obtiene todas las calificaciones registradas en las categorías."""

        grades = []
        total_evaluations = 0

        for category in cat_list:
            evaluations = category.get('it', [])

            for evaluation in evaluations:
                total_evaluations += 1

                grade = evaluation.get('g')

                if grade is not None:
                    try:
                        grade = float(grade)

                        if 0 <= grade <= 10:
                            grades.append(grade)

                    except (ValueError, TypeError):
                        pass

        return grades, total_evaluations

    def calc_categories_for(self, cat_list):
        """
        Calcula el promedio sin pesos.
        Todas las evaluaciones tienen la misma importancia.
        """

        grades, total = self.get_category_grades(cat_list)

        if not grades or total == 0:
            return {
                'pts': 0.0,
                'ev': 0.0,
                'tot': 100.0 if total > 0 else 0.0,
                'pend': 100.0
            }

        average = sum(grades) / len(grades)

        progress = (len(grades) / total) * 100.0

        progress = min(100.0, max(0.0, progress))

        # Se conserva este formato para que las pantallas
        # que ya utilizaban estos valores sigan funcionando.
        points = average * progress / 100.0

        return {
            'pts': points,
            'ev': progress,
            'tot': 100.0,
            'pend': max(0.0, 100.0 - progress)
        }

    def get_subject_avg(self, subj):
        """Calcula el promedio simple de una materia."""

        categories = subj.get('categories', [])

        if categories:
            grades, total = self.get_category_grades(categories)

            if grades:
                return sum(grades) / len(grades)

            return 0.0

        # Compatibilidad con materias antiguas sin categorías.
        return float(subj.get('a', 0.0))

    def get_subject_progress(self, subj):
        """Calcula el porcentaje de evaluaciones calificadas."""

        categories = subj.get('categories', [])

        if categories:
            grades, total = self.get_category_grades(categories)

            if total == 0:
                return 0.0

            progress = (len(grades) / total) * 100.0

            return min(100.0, max(0.0, progress))

        # Compatibilidad con datos antiguos.
        return min(
            100.0,
            max(0.0, float(subj.get('p', 0.0)))
        )

    def get_general_avg(self):
        """Calcula el promedio general de todas las materias."""

        if not self.subjects:
            return 0.0

        averages = [
            self.get_subject_avg(subject)
            for subject in self.subjects
        ]

        return sum(averages) / len(averages)

    def get_general_adv(self):
        """Calcula el avance general de las materias."""

        if not self.subjects:
            return 0.0

        progress = [
            self.get_subject_progress(subject)
            for subject in self.subjects
        ]

        average = sum(progress) / len(progress)

        return min(100.0, max(0.0, average))

    def calc_need(self, goal, pts, pend, max_score=10.0):
        """Calcula la nota necesaria para alcanzar la meta."""

        if pend <= 0:
            if pts >= goal:
                return ('ok', '¡Meta alcanzada con éxito!')

            return (
                'wa',
                'No alcanzado (semestre finalizado)'
            )

        needed = (goal - pts) / (pend / 100.0)

        if needed > max_score:
            return (
                'wa',
                f'No alcanzable: necesitarías {needed:.2f} '
                f'(máx {max_score:.1f})'
            )

        if needed <= 0:
            return (
                'ok',
                '¡Meta asegurada! Ya la alcanzaste'
            )

        return (
            'ok',
            f'Necesitas {needed:.2f} en el {pend:.0f}% pendiente'
        )

TAB_MAP = {
    'welcome': 'home',
    'login': 'home',
    'home': 'home',
    'subjects': 'subjects',
    'detail': 'subjects',
    'schedule': 'schedule',
    'import_schedule': 'schedule',
    'calc': 'calc',
    'progress': 'progress',
    'diary': 'diary',
    'remind': 'remind',
    'profile': 'profile'
}

class StudyMateApp(App):
    active_tab = StringProperty('home')
    current_theme = StringProperty('dark')
    is_dark = BooleanProperty(True)
    mascot_enabled = BooleanProperty(True)

    # Propiedades reactivas de colores para bind en .kv
    bg_color = ColorProperty(DARK_THEME['bg_color'])
    screen_bg_color = ColorProperty(DARK_THEME['bg_color'])
    bg_image = StringProperty("")
    bg_overlay_alpha = NumericProperty(0.68)
    card_color = ColorProperty(DARK_THEME['card_color'])
    card_border = ColorProperty(DARK_THEME['card_border'])
    primary_color = ColorProperty(DARK_THEME['primary_color'])
    primary_text = ColorProperty(DARK_THEME['primary_text'])
    accent_blue = ColorProperty(DARK_THEME['accent_blue'])
    text_primary = ColorProperty(DARK_THEME['text_primary'])
    text_secondary = ColorProperty(DARK_THEME['text_secondary'])
    nav_bg_color = ColorProperty(DARK_THEME['nav_bg_color'])
    nav_border = ColorProperty(DARK_THEME['nav_border'])
    input_bg = ColorProperty(DARK_THEME['input_bg'])
    btn_pressed = ColorProperty(DARK_THEME['btn_pressed'])
    green_color = ColorProperty(DARK_THEME['green_color'])
    orange_color = ColorProperty(DARK_THEME['orange_color'])

    # Versiones hexadecimales para markup en textos f"[color={app.text_primary_hex}]..."
    bg_color_hex = StringProperty(DARK_THEME['bg_color_hex'])
    card_color_hex = StringProperty(DARK_THEME['card_color_hex'])
    text_primary_hex = StringProperty(DARK_THEME['text_primary_hex'])
    text_secondary_hex = StringProperty(DARK_THEME['text_secondary_hex'])
    accent_blue_hex = StringProperty(DARK_THEME['accent_blue_hex'])
    primary_color_hex = StringProperty(DARK_THEME['primary_color_hex'])
    green_color_hex = StringProperty(DARK_THEME['green_color_hex'])
    orange_color_hex = StringProperty(DARK_THEME['orange_color_hex'])

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        data_dir = self.user_data_dir if platform == 'android' else base_dir
        self.data_store = DataStore(data_dir=data_dir)
        self.history_stack = []
        self._notified_keys = set()
        self._last_tip_idx = -1

    def get_mascot_source(self, pose='cool'):
        """Retorna la ruta validada de una pose de Choclito desde img/."""
        return resolve_mascot_image(pose)

    def show_choclito_tip(self):
        """Muestra un consejo rápido de Choclito en un toast sin repetir el inmediato anterior."""
        if not CHOCLITO_TIPS:
            return
        candidates = [i for i in range(len(CHOCLITO_TIPS)) if i != self._last_tip_idx]
        idx = random.choice(candidates) if candidates else 0
        self._last_tip_idx = idx
        self.show_toast(CHOCLITO_TIPS[idx])

    def set_mascot_enabled(self, enabled):
        """Activa o desactiva la visibilidad de Choclito y persiste la preferencia."""
        enabled_bool = bool(enabled)
        self.mascot_enabled = enabled_bool
        if hasattr(self, 'data_store') and self.data_store:
            self.data_store.mascot_enabled = enabled_bool
            self.data_store.save_data()
        self.refresh_all_screens()

    def refresh_all_screens(self):
        """Refresca el contenido dinámico de las pantallas cargadas."""
        if not hasattr(self, 'sm') or not self.sm:
            return
        for screen in self.sm.screens:
            for meth in (
                'refresh_dashboard',
                'refresh_subjects',
                'refresh_detail',
                'refresh_classes',
                'refresh_reminders',
                'refresh_diary',
                'refresh_stats',
                'refresh_progress',
                'rebuild_grades_ui',
                'build_step_view',
                'refresh_view',
            ):
                if hasattr(screen, meth):
                    try:
                        getattr(screen, meth)()
                    except Exception:
                        pass
            if hasattr(screen, 'calculate_results'):
                try:
                    screen.calculate_results(silent=True)
                except Exception:
                    pass

    def build(self):
        self.title = "CalcuBro"
        self.mascot_enabled = getattr(self.data_store, 'mascot_enabled', True)

        # Cargar estilos globales
        Builder.load_string(GLOBAL_KV)

        # Cargar los 12 archivos .kv modulares
        kv_dir = os.path.join(base_dir, 'kv')
        kv_files = [
            'welcome.kv',
            'login.kv',
            'home.kv',
            'subjects.kv',
            'detail.kv',
            'schedule.kv',
            'import_schedule.kv',
            'calc.kv',
            'progress.kv',
            'diary.kv',
            'remind.kv',
            'profile.kv'
        ]

        for kv in kv_files:
            file_path = os.path.join(kv_dir, kv)
            if os.path.exists(file_path):
                Builder.load_file(file_path)

        # Contenedor raíz con imagen de fondo global, ScreenManager y Toast flotante
        self.root_layout = FloatLayout()

        self.bg_image_widget = Image(
            source="",
            fit_mode="cover",
            size_hint=(1, 1),
            opacity=0
        )
        self.bind(bg_image=self._on_bg_image_prop)
        self.root_layout.add_widget(self.bg_image_widget)

        self.sm = ScreenManager(transition=SlideTransition())
        self.sm.add_widget(WelcomeScreen(name='welcome'))
        self.sm.add_widget(LoginScreen(name='login'))
        self.sm.add_widget(HomeScreen(name='home'))
        self.sm.add_widget(SubjectsScreen(name='subjects'))
        self.sm.add_widget(DetailScreen(name='detail'))
        self.sm.add_widget(ScheduleScreen(name='schedule'))
        self.sm.add_widget(ImportScreen(name='import_schedule'))
        self.sm.add_widget(CalcScreen(name='calc'))
        self.sm.add_widget(ProgressScreen(name='progress'))
        self.sm.add_widget(DiaryScreen(name='diary'))
        self.sm.add_widget(RemindScreen(name='remind'))
        self.sm.add_widget(ProfileScreen(name='profile'))

        self.root_layout.add_widget(self.sm)

        # Widget Toast para mensajes emergentes
        self.toast_label = Label(
            text="",
            size_hint=(0.88, None),
            height='48dp',
            pos_hint={'center_x': 0.5, 'y': 0.11},
            color=(0.063, 0.094, 0.153, 1),
            font_size='13sp',
            bold=True,
            halign='center',
            valign='middle',
            opacity=0
        )
        self.toast_label.bind(size=lambda inst, val: setattr(inst, 'text_size', (val[0] - 20, val[1])))
        with self.toast_label.canvas.before:
            from kivy.graphics import Color, RoundedRectangle
            self.toast_color = Color(0.224, 0.788, 0.541, 0)
            self.toast_rect = RoundedRectangle(pos=self.toast_label.pos, size=self.toast_label.size, radius=[12])
            self.toast_label.bind(
                pos=lambda obj, val: setattr(self.toast_rect, 'pos', val),
                size=lambda obj, val: setattr(self.toast_rect, 'size', val)
            )

        self.root_layout.add_widget(self.toast_label)

        # Aplicar la imagen de fondo y el tema guardados en el DataStore
        saved_bg = getattr(self.data_store, 'custom_bg_image', '')
        self.bg_overlay_alpha = float(getattr(self.data_store, 'bg_overlay_alpha', 0.68))
        if saved_bg and os.path.exists(saved_bg):
            self.bg_image = saved_bg
        saved_theme = getattr(self.data_store, 'theme', 'dark')
        self.apply_theme(saved_theme)

        # Solicitar permiso de notificaciones (Android 13+) e iniciar servicio en segundo plano
        from services.notifications import (
            request_android_notification_permission,
            start_android_notification_service,
        )
        request_android_notification_permission()
        start_android_notification_service(self.data_store.DATA_FILE)

        # Iniciar verificación periódica de recordatorios y próximas clases
        Clock.schedule_once(self.check_due_notifications, 2.0)
        Clock.schedule_interval(self.check_due_notifications, 30.0)

        return self.root_layout

    def apply_theme(self, theme_name):
        """Aplica la paleta de colores reactiva de forma inmediata y actualiza Window.clearcolor."""
        palette = LIGHT_THEME if theme_name == 'light' else DARK_THEME
        self.current_theme = theme_name
        self.is_dark = (theme_name == 'dark')

        self.bg_color = palette['bg_color']
        self.card_color = palette['card_color']
        self.card_border = palette['card_border']
        self.primary_color = palette['primary_color']
        self.primary_text = palette['primary_text']
        self.accent_blue = palette['accent_blue']
        self.text_primary = palette['text_primary']
        self.text_secondary = palette['text_secondary']
        self.nav_bg_color = palette['nav_bg_color']
        self.nav_border = palette['nav_border']
        self.input_bg = palette['input_bg']
        self.btn_pressed = palette['btn_pressed']
        self.green_color = palette['green_color']
        self.orange_color = palette['orange_color']

        self.bg_color_hex = palette['bg_color_hex']
        self.card_color_hex = palette['card_color_hex']
        self.text_primary_hex = palette['text_primary_hex']
        self.text_secondary_hex = palette['text_secondary_hex']
        self.accent_blue_hex = palette['accent_blue_hex']
        self.primary_color_hex = palette['primary_color_hex']
        self.green_color_hex = palette['green_color_hex']
        self.orange_color_hex = palette['orange_color_hex']

        Window.clearcolor = palette['bg_color']
        self._update_screen_bg_color()

        # Si existen colores personalizados definidos por el usuario, mantenerlos activos
        if hasattr(self, 'data_store') and self.data_store:
            if getattr(self.data_store, 'custom_primary_color', None):
                c = self.data_store.custom_primary_color
                self.primary_color = (c[0], c[1], c[2], c[3] if len(c) > 3 else 1.0)
                r, g, b = self.primary_color[:3]
                self.primary_color_hex = f"{int(round(r*255)):02x}{int(round(g*255)):02x}{int(round(b*255)):02x}"
            if getattr(self.data_store, 'custom_primary_text', None):
                t = self.data_store.custom_primary_text
                self.primary_text = (t[0], t[1], t[2], t[3] if len(t) > 3 else 1.0)

        if hasattr(self, 'data_store') and self.data_store:
            self.data_store.theme = theme_name
            self.data_store.save_data()

        # Refrescar pantallas activas con contenido dinámico
        self.refresh_all_screens()

    def toggle_theme(self):
        new_theme = 'light' if self.current_theme == 'dark' else 'dark'
        self.apply_theme(new_theme)
        return new_theme

    def set_custom_primary_colors(self, box_color, text_color):
        """Establece y persiste colores personalizados para los recuadros de énfasis y su tipografía."""
        b_rgba = (box_color[0], box_color[1], box_color[2], box_color[3] if len(box_color) > 3 else 1.0)
        t_rgba = (text_color[0], text_color[1], text_color[2], text_color[3] if len(text_color) > 3 else 1.0)
        self.primary_color = b_rgba
        self.primary_text = t_rgba
        r, g, b = b_rgba[:3]
        self.primary_color_hex = f"{int(round(r*255)):02x}{int(round(g*255)):02x}{int(round(b*255)):02x}"

        if hasattr(self, 'data_store') and self.data_store:
            self.data_store.custom_primary_color = list(b_rgba)
            self.data_store.custom_primary_text = list(t_rgba)
            self.data_store.save_data()

        # Refrescar pantallas
        if hasattr(self, 'sm') and self.sm:
            for screen in self.sm.screens:
                for meth in ('refresh_dashboard', 'refresh_subjects', 'refresh_classes', 'refresh_reminders', 'refresh_diary', 'refresh_progress', 'rebuild_grades_ui', 'refresh_view'):
                    if hasattr(screen, meth):
                        try:
                            getattr(screen, meth)()
                        except Exception:
                            pass

    def reset_custom_primary_colors(self):
        """Restaura los colores predeterminados del tema actual para los recuadros y texto."""
        if hasattr(self, 'data_store') and self.data_store:
            self.data_store.custom_primary_color = None
            self.data_store.custom_primary_text = None
            self.data_store.save_data()
        self.apply_theme(self.current_theme)

    def _on_bg_image_prop(self, instance, value):
        if hasattr(self, 'bg_image_widget'):
            if value and os.path.exists(value):
                self.bg_image_widget.source = value
                self.bg_image_widget.reload()
                self.bg_image_widget.opacity = 1
            else:
                self.bg_image_widget.source = ""
                self.bg_image_widget.opacity = 0
        self._update_screen_bg_color()

    def _update_screen_bg_color(self):
        """Usa fondo sólido cuando no hay imagen y tinte semitransparente cuando hay foto de fondo."""
        r, g, b = self.bg_color[:3]
        if self.bg_image and os.path.exists(self.bg_image):
            self.screen_bg_color = (r, g, b, float(self.bg_overlay_alpha))
        else:
            self.screen_bg_color = (r, g, b, 1.0)

    def set_bg_image(self, image_path):
        """Copia la imagen elegida a una ruta persistente y la aplica como fondo global."""
        if not image_path or not os.path.exists(image_path):
            return False
        target_dir = (
            os.path.dirname(os.path.abspath(self.data_store.DATA_FILE))
            if platform == 'android' and hasattr(self, 'data_store') and self.data_store
            else os.path.join(base_dir, 'assets')
        )
        os.makedirs(target_dir, exist_ok=True)
        _, ext = os.path.splitext(image_path)
        ext = ext.lower() if ext else '.png'
        dest_path = os.path.join(target_dir, f'user_bg{ext}')
        try:
            if os.path.abspath(image_path) != os.path.abspath(dest_path):
                shutil.copy2(image_path, dest_path)
        except Exception:
            dest_path = image_path

        self.bg_image = dest_path
        if hasattr(self, 'data_store') and self.data_store:
            self.data_store.custom_bg_image = dest_path
            self.data_store.save_data()
        return True

    def set_bg_overlay_alpha(self, alpha):
        """Ajusta la opacidad del filtro sobre la imagen de fondo para legibilidad."""
        self.bg_overlay_alpha = max(0.15, min(0.92, float(alpha)))
        self._update_screen_bg_color()
        if hasattr(self, 'data_store') and self.data_store:
            self.data_store.bg_overlay_alpha = float(self.bg_overlay_alpha)
            self.data_store.save_data()

    def clear_bg_image(self):
        """Quita la imagen de fondo personalizada y vuelve al fondo sólido del tema."""
        self.bg_image = ""
        if hasattr(self, 'data_store') and self.data_store:
            self.data_store.custom_bg_image = ""
            self.data_store.save_data()
        self._update_screen_bg_color()

    def go_screen(self, screen_name, clear_history=False, direction='left'):
        if clear_history:
            self.history_stack.clear()
        elif self.sm.current != screen_name and self.sm.current != 'welcome':
            self.history_stack.append(self.sm.current)

        self.active_tab = TAB_MAP.get(screen_name, 'home')
        self.sm.transition.direction = direction
        self.sm.current = screen_name

    def go_back(self, direction='right'):
        if self.history_stack:
            prev = self.history_stack.pop()
            self.active_tab = TAB_MAP.get(prev, 'home')
            self.sm.transition.direction = direction
            self.sm.current = prev
        else:
            self.go_screen('home', clear_history=True, direction=direction)

    def check_due_notifications(self, dt=0, now=None):
        """Revisa recordatorios activos y próximas clases del día para disparar avisos en la app."""
        if not hasattr(self, 'data_store') or not self.data_store:
            return

        from services.notifications import collect_due_notifications

        alerts = collect_due_notifications(
            global_notifications=self.data_store.global_notifications,
            class_notifications=getattr(self.data_store, 'class_notifications', True),
            reminders=self.data_store.reminders,
            schedule=self.data_store.schedule,
            notified_keys=self._notified_keys,
            now=now,
        )
        for title, msg in alerts:
            self.trigger_notification_alert(title, msg)

    def trigger_notification_alert(self, title, message):
        """Muestra el aviso dentro de la app; en Android la notificación nativa la envía el servicio."""
        from services.notifications import send_native_notification

        if hasattr(self, 'toast_label'):
            self.show_toast(message, duration=4.5)
        if platform != 'android':
            send_native_notification(title, message)

    def show_toast(self, message, duration=1.8):
        self.toast_label.text = message
        self.toast_label.opacity = 1
        self.toast_color.a = 1
        Clock.unschedule(self._hide_toast)
        Clock.schedule_once(self._hide_toast, duration)

    def _hide_toast(self, dt):
        self.toast_label.opacity = 0
        self.toast_color.a = 0


# Compatibilidad retroactiva con imports de CalcuBroApp
CalcuBroApp = StudyMateApp

if __name__ == '__main__':
    StudyMateApp().run()
