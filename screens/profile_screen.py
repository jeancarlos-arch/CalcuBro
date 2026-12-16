import os
import colorsys
from kivy.uix.screenmanager import Screen
from kivy.properties import BooleanProperty, StringProperty
from kivy.app import App
from kivy.uix.modalview import ModalView
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.slider import Slider
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.colorpicker import ColorWheel
from kivy.metrics import dp


class ImagePickerModal(ModalView):
    """Selector de imagen integrado en Kivy como respaldo multiplataforma."""

    def __init__(self, on_select_cb=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (0.94, 0.84)
        self.auto_dismiss = True
        self.background_color = (0, 0, 0, 0.75)
        self.on_select_cb = on_select_cb

        app = App.get_running_app()
        card_bg = app.card_color if app else (0.106, 0.149, 0.220, 1)
        card_border = app.card_border if app else (0.173, 0.227, 0.322, 1)
        text_p = app.text_primary if app else (0.957, 0.965, 0.980, 1)
        text_s = app.text_secondary if app else (0.627, 0.682, 0.753, 1)
        primary_c = app.primary_color if app else (0.337, 0.537, 0.910, 1)
        primary_txt = app.primary_text if app else (1, 1, 1, 1)

        root = BoxLayout(orientation='vertical', padding=dp(14), spacing=dp(10))
        with root.canvas.before:
            from kivy.graphics import Color, RoundedRectangle, Line
            Color(*card_bg)
            rect = RoundedRectangle(pos=root.pos, size=root.size, radius=[dp(16)])
            Color(*card_border)
            line = Line(rounded_rectangle=[root.x, root.y, root.width, root.height, dp(16)], width=dp(1))

            def update_bg(obj, val, r_inst=rect, l_inst=line):
                r_inst.pos = obj.pos
                r_inst.size = obj.size
                l_inst.rounded_rectangle = [obj.x, obj.y, obj.width, obj.height, dp(16)]
            root.bind(pos=update_bg, size=update_bg)

        lbl = Label(
            text="[font=MaterialIcons]\ue3f4[/font]  [b]Elige una imagen de fondo[/b]",
            markup=True, font_size='15sp', color=text_p,
            size_hint_y=None, height=dp(30), halign='left', valign='middle'
        )
        lbl.bind(size=lbl.setter('text_size'))
        root.add_widget(lbl)

        pictures_dir = os.path.expanduser('~/Pictures')
        start_dir = pictures_dir if os.path.isdir(pictures_dir) else os.path.expanduser('~')
        self.fc = FileChooserIconView(
            path=start_dir,
            filters=['*.png', '*.jpg', '*.jpeg', '*.webp', '*.bmp']
        )
        root.add_widget(self.fc)

        btns = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(10))
        btn_ok = Button(
            text="[font=MaterialIcons]\ue876[/font]  Usar imagen", markup=True,
            font_size='13sp', bold=True, background_normal='', background_down='',
            background_color=(0, 0, 0, 0), color=primary_txt
        )
        with btn_ok.canvas.before:
            from kivy.graphics import Color, RoundedRectangle
            Color(*primary_c)
            r_ok = RoundedRectangle(pos=btn_ok.pos, size=btn_ok.size, radius=[dp(10)])
            btn_ok.bind(pos=lambda i, v, r=r_ok: setattr(r, 'pos', v),
                        size=lambda i, v, r=r_ok: setattr(r, 'size', v))
        btn_ok.bind(on_release=self._confirm)

        btn_cancel = Button(
            text="Cancelar", font_size='13sp', size_hint_x=0.4,
            background_normal='', background_down='', background_color=(0, 0, 0, 0), color=text_s
        )
        with btn_cancel.canvas.before:
            from kivy.graphics import Color, RoundedRectangle
            Color(*card_border)
            r_c = RoundedRectangle(pos=btn_cancel.pos, size=btn_cancel.size, radius=[dp(10)])
            btn_cancel.bind(pos=lambda i, v, r=r_c: setattr(r, 'pos', v),
                            size=lambda i, v, r=r_c: setattr(r, 'size', v))
        btn_cancel.bind(on_release=self.dismiss)

        btns.add_widget(btn_ok)
        btns.add_widget(btn_cancel)
        root.add_widget(btns)
        self.add_widget(root)

    def _confirm(self, *args):
        if self.fc.selection and self.on_select_cb:
            self.on_select_cb(self.fc.selection[0])
            self.dismiss()
        else:
            app = App.get_running_app()
            if app:
                app.show_toast("Selecciona una imagen primero")


class ColorWheelModal(ModalView):
    """Modal simple con rueda cromática circular y control de brillo para elegir un color."""

    def __init__(self, title="Elige un color", current_color=(0.337, 0.537, 0.910, 1.0),
                 paired_color=None, target='box', on_apply_cb=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (0.92, 0.80)
        self.auto_dismiss = True
        self.background_color = (0, 0, 0, 0.75)
        self.on_apply_cb = on_apply_cb
        self.target = target

        # Extraer HSV inicial del color actual para inicializar el tono, saturación y brillo
        r, g, b = current_color[:3]
        self._hue, self._sat, init_val = colorsys.rgb_to_hsv(r, g, b)
        self.picked_color = [r, g, b, 1.0]

        app = App.get_running_app()
        if paired_color is not None:
            self.paired_color = list(paired_color)
        elif app:
            self.paired_color = list(app.primary_text if target == 'box' else app.primary_color)
        else:
            self.paired_color = [1.0, 1.0, 1.0, 1.0] if target == 'box' else [0.337, 0.537, 0.910, 1.0]
        card_bg = app.card_color if app else (0.106, 0.149, 0.220, 1)
        card_border = app.card_border if app else (0.173, 0.227, 0.322, 1)
        text_p = app.text_primary if app else (0.957, 0.965, 0.980, 1)
        text_s = app.text_secondary if app else (0.627, 0.682, 0.753, 1)

        root = BoxLayout(orientation='vertical', padding=dp(14), spacing=dp(10))
        with root.canvas.before:
            from kivy.graphics import Color, RoundedRectangle, Line
            Color(*card_bg)
            rect = RoundedRectangle(pos=root.pos, size=root.size, radius=[dp(16)])
            Color(*card_border)
            line = Line(rounded_rectangle=[root.x, root.y, root.width, root.height, dp(16)], width=dp(1))

            def update_bg(obj, val, r_inst=rect, l_inst=line):
                r_inst.pos = obj.pos
                r_inst.size = obj.size
                l_inst.rounded_rectangle = [obj.x, obj.y, obj.width, obj.height, dp(16)]
            root.bind(pos=update_bg, size=update_bg)

        # Título
        lbl = Label(
            text=f"[font=MaterialIcons]\ue3b8[/font]  [b]{title}[/b]",
            markup=True, font_size='15sp', color=text_p,
            size_hint_y=None, height=dp(30),
            halign='left', valign='middle'
        )
        lbl.bind(size=lbl.setter('text_size'))
        root.add_widget(lbl)

        # Previsualización combinada real (recuadro + letra)
        init_bg = self.picked_color if self.target == 'box' else self.paired_color
        init_fg = self.paired_color if self.target == 'box' else self.picked_color

        self.preview_box = BoxLayout(size_hint_y=None, height=dp(42), padding=[dp(12), dp(6)], spacing=dp(10))
        with self.preview_box.canvas.before:
            from kivy.graphics import Color, RoundedRectangle
            self.preview_color_inst = Color(*init_bg)
            self.preview_rect = RoundedRectangle(pos=self.preview_box.pos, size=self.preview_box.size, radius=[dp(10)])
            self.preview_box.bind(
                pos=lambda inst, val: setattr(self.preview_rect, 'pos', val),
                size=lambda inst, val: setattr(self.preview_rect, 'size', val)
            )
        self.preview_label = Label(
            text="[font=MaterialIcons]\ue878[/font]  [b]Vista previa real[/b]  ·  Recuadro y letra",
            markup=True, font_size='13sp',
            color=init_fg,
            halign='center', valign='middle'
        )
        self.preview_label.bind(size=self.preview_label.setter('text_size'))
        self.preview_box.add_widget(self.preview_label)
        root.add_widget(self.preview_box)

        # Rueda cromática circular
        self.wheel = ColorWheel()
        self.wheel.bind(color=self.on_wheel_color)
        root.add_widget(self.wheel)

        # Control de Brillo / Oscuridad (evita que los colores salgan demasiado iluminados o neón)
        brightness_row = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(8))
        lbl_brillo = Label(
            text="[font=MaterialIcons]\ue3aa[/font]  Brillo:",
            markup=True, font_size='12sp', color=text_s,
            size_hint_x=None, width=dp(72), halign='left', valign='middle'
        )
        lbl_brillo.bind(size=lbl_brillo.setter('text_size'))
        self.brightness_slider = Slider(min=0.05, max=1.0, value=max(0.05, init_val), step=0.01)
        self.brightness_slider.bind(value=self.on_brightness_change)
        self.lbl_brillo_pct = Label(
            text=f"{int(round(self.brightness_slider.value * 100))}%",
            font_size='12sp', color=text_p,
            size_hint_x=None, width=dp(40), halign='right', valign='middle'
        )
        self.lbl_brillo_pct.bind(size=self.lbl_brillo_pct.setter('text_size'))
        brightness_row.add_widget(lbl_brillo)
        brightness_row.add_widget(self.brightness_slider)
        brightness_row.add_widget(self.lbl_brillo_pct)
        root.add_widget(brightness_row)

        # Botones
        btns = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(10))

        btn_apply = Button(
            text="[font=MaterialIcons]\ue876[/font]  Aplicar", markup=True,
            font_size='14sp', bold=True,
            background_normal='', background_down='', background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1)
        )
        with btn_apply.canvas.before:
            from kivy.graphics import Color, RoundedRectangle
            Color(0.337, 0.537, 0.910, 1)
            r_a = RoundedRectangle(pos=btn_apply.pos, size=btn_apply.size, radius=[dp(10)])
            btn_apply.bind(pos=lambda i, v, rect_a=r_a: setattr(rect_a, 'pos', v),
                           size=lambda i, v, rect_a=r_a: setattr(rect_a, 'size', v))
        btn_apply.bind(on_release=self.apply_color)

        btn_cancel = Button(
            text="Cancelar", font_size='13sp',
            size_hint_x=0.4,
            background_normal='', background_down='', background_color=(0, 0, 0, 0),
            color=text_s
        )
        with btn_cancel.canvas.before:
            from kivy.graphics import Color, RoundedRectangle
            Color(*card_border)
            r_c = RoundedRectangle(pos=btn_cancel.pos, size=btn_cancel.size, radius=[dp(10)])
            btn_cancel.bind(pos=lambda i, v, rect_c=r_c: setattr(rect_c, 'pos', v),
                            size=lambda i, v, rect_c=r_c: setattr(rect_c, 'size', v))
        btn_cancel.bind(on_release=self.dismiss)

        btns.add_widget(btn_apply)
        btns.add_widget(btn_cancel)
        root.add_widget(btns)

        self.add_widget(root)

    def _update_picked_from_hsv(self):
        v = self.brightness_slider.value
        r, g, b = colorsys.hsv_to_rgb(self._hue, self._sat, v)
        self.picked_color = [r, g, b, 1.0]
        if self.target == 'box':
            self.preview_color_inst.rgba = self.picked_color
        else:
            self.preview_label.color = self.picked_color
        self.lbl_brillo_pct.text = f"{int(round(v * 100))}%"

    def on_wheel_color(self, instance, value):
        """Actualiza tono y saturación desde la rueda y conserva el brillo elegido."""
        r, g, b = value[:3]
        self._hue, self._sat, _ = colorsys.rgb_to_hsv(r, g, b)
        self._update_picked_from_hsv()

    def on_brightness_change(self, instance, value):
        """Ajusta el brillo del color seleccionado sin perder el tono."""
        self._update_picked_from_hsv()

    def apply_color(self, *args):
        if self.on_apply_cb:
            self.on_apply_cb(tuple(self.picked_color))
        self.dismiss()


class LogoutConfirmModal(ModalView):
    """Modal de confirmación antes de cerrar la sesión del estudiante."""

    def __init__(self, on_confirm_cb=None, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (0.88, None)
        self.height = dp(220)
        self.auto_dismiss = True
        self.background_color = (0, 0, 0, 0.75)
        self.on_confirm_cb = on_confirm_cb

        app = App.get_running_app()
        card_bg = app.card_color if app else (0.106, 0.149, 0.220, 1)
        card_border = app.card_border if app else (0.173, 0.227, 0.322, 1)
        text_p = app.text_primary if app else (0.957, 0.965, 0.980, 1)
        text_s = app.text_secondary if app else (0.627, 0.682, 0.753, 1)
        orange_c = app.orange_color if app else (0.949, 0.651, 0.353, 1)
        accent_b = app.accent_blue if app else (0.545, 0.718, 1.0, 1)

        root = BoxLayout(orientation='vertical', padding=dp(16), spacing=dp(12))
        with root.canvas.before:
            from kivy.graphics import Color, RoundedRectangle, Line
            Color(*card_bg)
            rect = RoundedRectangle(pos=root.pos, size=root.size, radius=[dp(16)])
            Color(*card_border)
            line = Line(rounded_rectangle=[root.x, root.y, root.width, root.height, dp(16)], width=dp(1))

            def update_bg(obj, val, r_inst=rect, l_inst=line):
                r_inst.pos = obj.pos
                r_inst.size = obj.size
                l_inst.rounded_rectangle = [obj.x, obj.y, obj.width, obj.height, dp(16)]
            root.bind(pos=update_bg, size=update_bg)

        lbl_title = Label(
            text="[b]¿Cerrar sesión?[/b]", markup=True, font_size='17sp',
            color=text_p, size_hint_y=None, height=dp(28), halign='left', valign='middle'
        )
        lbl_title.bind(size=lbl_title.setter('text_size'))
        root.add_widget(lbl_title)

        lbl_msg = Label(
            text="Se limpiarán tu nombre, carrera y semestre para volver a la bienvenida. Tus materias, horario, notas y diario se mantendrán guardados.",
            font_size='13sp', color=text_s, halign='left', valign='top'
        )
        lbl_msg.bind(size=lbl_msg.setter('text_size'))
        root.add_widget(lbl_msg)

        btns = BoxLayout(size_hint_y=None, height=dp(42), spacing=dp(10))
        btn_cancel = Button(
            text="Cancelar", font_size='13sp', bold=True,
            background_normal='', background_down='', background_color=(0, 0, 0, 0),
            color=accent_b
        )
        with btn_cancel.canvas.before:
            from kivy.graphics import Color, RoundedRectangle, Line
            Color(*card_bg)
            r_cn = RoundedRectangle(pos=btn_cancel.pos, size=btn_cancel.size, radius=[dp(10)])
            Color(*card_border)
            l_cn = Line(rounded_rectangle=[btn_cancel.x, btn_cancel.y, btn_cancel.width, btn_cancel.height, dp(10)], width=dp(1))
            btn_cancel.bind(
                pos=lambda i, v, r=r_cn, l=l_cn: (setattr(r, 'pos', v), setattr(l, 'rounded_rectangle', [i.x, i.y, i.width, i.height, dp(10)])),
                size=lambda i, v, r=r_cn, l=l_cn: (setattr(r, 'size', v), setattr(l, 'rounded_rectangle', [i.x, i.y, i.width, i.height, dp(10)]))
            )
        btn_cancel.bind(on_release=self.dismiss)

        btn_ok = Button(
            text="Cerrar sesión", font_size='13sp', bold=True,
            background_normal='', background_down='', background_color=(0, 0, 0, 0),
            color=(1, 1, 1, 1)
        )
        with btn_ok.canvas.before:
            from kivy.graphics import Color, RoundedRectangle
            Color(*orange_c)
            r_ok = RoundedRectangle(pos=btn_ok.pos, size=btn_ok.size, radius=[dp(10)])
            btn_ok.bind(pos=lambda i, v, r=r_ok: setattr(r, 'pos', v),
                        size=lambda i, v, r=r_ok: setattr(r, 'size', v))
        btn_ok.bind(on_release=self._confirm)

        btns.add_widget(btn_cancel)
        btns.add_widget(btn_ok)
        root.add_widget(btns)
        self.add_widget(root)

    def _confirm(self, *args):
        self.dismiss()
        if self.on_confirm_cb:
            self.on_confirm_cb()


class ProfileScreen(Screen):
    notifications_enabled = BooleanProperty(True)
    mascot_enabled = BooleanProperty(True)
    is_dark_theme = BooleanProperty(True)
    user_name = StringProperty("Estudiante")
    user_career_sem = StringProperty("Toca abajo para registrar tus datos")
    avatar_initial = StringProperty("\ue7fd")
    avatar_is_icon = BooleanProperty(True)

    def on_pre_enter(self, *args):
        app = App.get_running_app()
        if app:
            self.is_dark_theme = (app.current_theme == 'dark')
            if hasattr(app, 'data_store'):
                store = app.data_store
                self.notifications_enabled = bool(store.global_notifications)
                self.mascot_enabled = bool(getattr(store, 'mascot_enabled', True))

                name = store.student_name.strip() if store.student_name else ""
                if name:
                    self.user_name = name
                    self.avatar_initial = name[0].upper()
                    self.avatar_is_icon = False
                else:
                    self.user_name = "Estudiante"
                    self.avatar_initial = "\ue7fd"
                    self.avatar_is_icon = True

                career = store.student_career.strip() if store.student_career else ""
                sem = store.student_semester.strip() if store.student_semester else ""
                if career and sem:
                    self.user_career_sem = f"{career} · {sem}"
                elif career or sem:
                    self.user_career_sem = f"{career}{sem}"
                else:
                    self.user_career_sem = "Toca abajo para registrar tus datos"

    def open_box_color_wheel(self):
        """Abre la rueda cromática para el color del recuadro."""
        app = App.get_running_app()
        modal = ColorWheelModal(
            title="Color del recuadro",
            current_color=tuple(app.primary_color),
            paired_color=tuple(app.primary_text),
            target='box',
            on_apply_cb=self._apply_box_color
        )
        modal.open()

    def open_text_color_wheel(self):
        """Abre la rueda cromática para el color de la letra."""
        app = App.get_running_app()
        modal = ColorWheelModal(
            title="Color de la letra",
            current_color=tuple(app.primary_text),
            paired_color=tuple(app.primary_color),
            target='text',
            on_apply_cb=self._apply_text_color
        )
        modal.open()

    def _apply_box_color(self, rgba):
        app = App.get_running_app()
        if app:
            app.set_custom_primary_colors(rgba, app.primary_text)
            app.show_toast("Color del recuadro actualizado")

    def _apply_text_color(self, rgba):
        app = App.get_running_app()
        if app:
            app.set_custom_primary_colors(app.primary_color, rgba)
            app.show_toast("Color de la letra actualizado")

    def reset_colors(self):
        app = App.get_running_app()
        if app:
            app.reset_custom_primary_colors()
            app.show_toast("Colores restablecidos por defecto")

    def open_bg_image_picker(self):
        """Abre la galería nativa (Android/Windows) o el selector integrado de Kivy."""
        # 1. Intentar plyer (galería nativa en Android/móvil)
        try:
            from plyer import filechooser
            filechooser.open_file(
                on_selection=lambda sel: self._apply_bg_image(sel[0]) if sel else None,
                filters=[("Imágenes", "*.png", "*.jpg", "*.jpeg", "*.webp")]
            )
            return
        except Exception:
            pass

        # 2. Intentar explorador nativo de Windows/Desktop con tkinter
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes('-topmost', True)
            pictures_dir = os.path.expanduser('~/Pictures')
            init_dir = pictures_dir if os.path.isdir(pictures_dir) else os.path.expanduser('~')
            file_path = filedialog.askopenfilename(
                initialdir=init_dir,
                title="Elige una imagen de fondo",
                filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp")]
            )
            root.destroy()
            if file_path:
                self._apply_bg_image(file_path)
            return
        except Exception:
            pass

        # 3. Respaldo integrado en Kivy
        ImagePickerModal(on_select_cb=self._apply_bg_image).open()

    def _apply_bg_image(self, image_path):
        app = App.get_running_app()
        if app and image_path:
            if app.set_bg_image(image_path):
                app.show_toast("Imagen de fondo aplicada")
            else:
                app.show_toast("No se pudo cargar la imagen")

    def clear_bg_image(self):
        app = App.get_running_app()
        if app:
            app.clear_bg_image()
            app.show_toast("Imagen de fondo quitada")

    def on_bg_overlay_change(self, val):
        app = App.get_running_app()
        if app:
            app.set_bg_overlay_alpha(val)

    def set_theme_mode(self, theme_mode):
        app = App.get_running_app()
        if app:
            app.apply_theme(theme_mode)
            self.is_dark_theme = (theme_mode == 'dark')
            app.show_toast(f"Modo {'Oscuro' if self.is_dark_theme else 'Claro'} activado")

    def toggle_theme_switch(self, is_dark):
        if bool(is_dark) == bool(self.is_dark_theme):
            return
        theme_mode = 'dark' if is_dark else 'light'
        self.set_theme_mode(theme_mode)

    def toggle_mascot(self, is_active):
        new_val = bool(is_active)
        if new_val == bool(self.mascot_enabled):
            return
        self.mascot_enabled = new_val
        app = App.get_running_app()
        if app:
            app.set_mascot_enabled(new_val)
            app.show_toast("Choclito activado" if new_val else "Choclito ocultado")

    def toggle_notifications(self, is_active):
        new_val = bool(is_active)
        if new_val == bool(self.notifications_enabled):
            return
        self.notifications_enabled = new_val
        app = App.get_running_app()
        if app and hasattr(app, 'data_store'):
            app.data_store.global_notifications = new_val
            app.data_store.save_data()
        msg = "Notificaciones activadas" if new_val else "Notificaciones desactivadas"
        if app:
            app.show_toast(msg)

    def confirm_logout(self):
        LogoutConfirmModal(on_confirm_cb=self.perform_logout).open()

    def perform_logout(self):
        app = App.get_running_app()
        if not app or not hasattr(app, 'data_store'):
            return
        store = app.data_store
        store.is_logged_in = False
        store.student_name = ""
        store.student_career = ""
        store.student_semester = ""
        store.save_data()
        app.show_toast("Sesión cerrada")
        app.go_screen('welcome', clear_history=True, direction='right')

    def navigate(self, screen_name):
        app = App.get_running_app()
        app.go_screen(screen_name)
