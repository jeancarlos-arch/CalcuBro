import os
import threading
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.spinner import Spinner
from kivy.properties import NumericProperty, StringProperty
from kivy.clock import Clock
from kivy.utils import platform
from kivy.app import App
from services.schedule_ocr import extract_schedule_from_image


class ImportScreen(Screen):
    current_step = NumericProperty(0)  # 0, 1, 2, 3
    step_subtitle = StringProperty("Paso 1 de 4")

    # Imagen elegida y datos reconocidos
    selected_image_path = StringProperty("")
    raw_ocr_text = StringProperty("")
    ocr_error_message = StringProperty("")
    recognized_classes = []

    def on_pre_enter(self, *args):
        self.selected_image_path = ""
        self.raw_ocr_text = ""
        self.ocr_error_message = ""
        self.recognized_classes = []
        self.set_step(0)

    def set_step(self, step):
        self.current_step = step
        self.step_subtitle = f"Paso {min(step + 1, 4)} de 4"
        self.build_step_view()

    def build_step_view(self):
        app = App.get_running_app()
        container = self.ids.get('step_container')
        if not container:
            return
        container.clear_widgets()

        card_bg = app.card_color if app else (0.106, 0.149, 0.220, 1)
        card_border = app.card_border if app else (0.173, 0.227, 0.322, 1)
        input_bg = app.input_bg if app else (0.063, 0.094, 0.153, 1)
        text_p = app.text_primary if app else (0.957, 0.965, 0.980, 1)
        text_s = app.text_secondary if app else (0.627, 0.682, 0.753, 1)
        primary_c = app.primary_color if app else (0.337, 0.537, 0.910, 1)
        primary_txt = app.primary_text if app else (0.063, 0.094, 0.153, 1)
        accent_b = app.accent_blue if app else (0.545, 0.718, 1.0, 1)
        orange_hex = app.orange_color_hex if app else 'f2a65a'

        if self.current_step == 0:
            # Paso 0: Selección de archivo / foto
            btn_gal = Button(text="[font=MaterialIcons][/font]   Elegir de la galería", markup=True,
                             size_hint_y=None, height='54dp',
                             background_normal='', background_color=card_bg,
                             color=accent_b, bold=True, font_size='15sp')
            with btn_gal.canvas.before:
                from kivy.graphics import Color, RoundedRectangle, Line
                Color(*card_bg)
                r1 = RoundedRectangle(pos=btn_gal.pos, size=btn_gal.size, radius=[12])
                Color(*card_border)
                l1 = Line(rounded_rectangle=[btn_gal.x, btn_gal.y, btn_gal.width, btn_gal.height, 12], width=1)
                btn_gal.bind(pos=lambda obj, val, r=r1, l=l1: (setattr(r, 'pos', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])),
                             size=lambda obj, val, r=r1, l=l1: (setattr(r, 'size', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])))
            btn_gal.bind(on_release=lambda x: self.pick_from_gallery())

            btn_cam = Button(text="[font=MaterialIcons][/font]   Tomar una fotografía", markup=True,
                             size_hint_y=None, height='54dp',
                             background_normal='', background_color=card_bg,
                             color=accent_b, bold=True, font_size='15sp')
            with btn_cam.canvas.before:
                from kivy.graphics import Color, RoundedRectangle, Line
                Color(*card_bg)
                r2 = RoundedRectangle(pos=btn_cam.pos, size=btn_cam.size, radius=[12])
                Color(*card_border)
                l2 = Line(rounded_rectangle=[btn_cam.x, btn_cam.y, btn_cam.width, btn_cam.height, 12], width=1)
                btn_cam.bind(pos=lambda obj, val, r=r2, l=l2: (setattr(r, 'pos', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])),
                             size=lambda obj, val, r=r2, l=l2: (setattr(r, 'size', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])))
            btn_cam.bind(on_release=lambda x: self.take_photo())

            lbl_tip = Label(text="Consejo: una foto nítida y de frente mejora el reconocimiento.",
                            color=text_s, font_size='12sp', size_hint_y=None, height='30dp')

            container.add_widget(btn_gal)
            container.add_widget(btn_cam)
            container.add_widget(lbl_tip)

        elif self.current_step == 1:
            # Paso 1: Previsualización de la imagen real seleccionada
            preview_card = BoxLayout(orientation='vertical', size_hint_y=None, height='240dp', padding=12, spacing=8)
            with preview_card.canvas.before:
                from kivy.graphics import Color, RoundedRectangle, Line
                Color(*card_bg)
                r_c = RoundedRectangle(pos=preview_card.pos, size=preview_card.size, radius=[12])
                Color(*card_border)
                l_c = Line(rounded_rectangle=[preview_card.x, preview_card.y, preview_card.width, preview_card.height, 12], width=1)
                preview_card.bind(pos=lambda obj, val, r=r_c, l=l_c: (setattr(r, 'pos', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])),
                                 size=lambda obj, val, r=r_c, l=l_c: (setattr(r, 'size', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])))

            img_name = os.path.basename(self.selected_image_path) if self.selected_image_path else "Sin imagen"
            lbl_pv = Label(text=f"Vista previa · {img_name}", color=text_s,
                           font_size='12sp', size_hint_y=None, height='20dp', halign='left')
            lbl_pv.bind(size=lbl_pv.setter('text_size'))

            body_box = BoxLayout(padding=6)
            with body_box.canvas.before:
                from kivy.graphics import Color as BColor, RoundedRectangle as BRect, Line as BLine
                BColor(*input_bg)
                b_r = BRect(pos=body_box.pos, size=body_box.size, radius=[8])
                BColor(*card_border)
                b_l = BLine(rounded_rectangle=[body_box.x, body_box.y, body_box.width, body_box.height, 8], width=1)
                body_box.bind(pos=lambda obj, val, r=b_r, l=b_l: (setattr(r, 'pos', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 8])),
                              size=lambda obj, val, r=b_r, l=b_l: (setattr(r, 'size', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 8])))
            if self.selected_image_path and os.path.exists(self.selected_image_path):
                body_box.add_widget(Image(source=self.selected_image_path, allow_stretch=True, keep_ratio=True))
            else:
                lbl_body = Label(text="Selecciona una imagen válida para continuar.", color=text_p, font_size='12sp')
                body_box.add_widget(lbl_body)

            preview_card.add_widget(lbl_pv)
            preview_card.add_widget(body_box)

            btn_ocr = Button(text="Reconocer horario", size_hint_y=None, height='46dp',
                             background_normal='', background_color=primary_c,
                             color=primary_txt, bold=True, font_size='15sp')
            with btn_ocr.canvas.before:
                from kivy.graphics import Color, RoundedRectangle
                Color(*primary_c)
                r_o = RoundedRectangle(pos=btn_ocr.pos, size=btn_ocr.size, radius=[12])
                btn_ocr.bind(pos=lambda obj, val, r=r_o: setattr(r, 'pos', val),
                             size=lambda obj, val, r=r_o: setattr(r, 'size', val))
            btn_ocr.bind(on_release=lambda x: self.start_ocr())

            btn_change = Button(text="Elegir otra imagen", size_hint_y=None, height='40dp',
                                background_normal='', background_color=card_bg,
                                color=accent_b)
            with btn_change.canvas.before:
                from kivy.graphics import Color, RoundedRectangle, Line
                Color(*card_bg)
                r_ch = RoundedRectangle(pos=btn_change.pos, size=btn_change.size, radius=[12])
                Color(*card_border)
                l_ch = Line(rounded_rectangle=[btn_change.x, btn_change.y, btn_change.width, btn_change.height, 12], width=1)
                btn_change.bind(pos=lambda obj, val, r=r_ch, l=l_ch: (setattr(r, 'pos', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])),
                                size=lambda obj, val, r=r_ch, l=l_ch: (setattr(r, 'size', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])))
            btn_change.bind(on_release=lambda x: self.set_step(0))

            container.add_widget(preview_card)
            container.add_widget(btn_ocr)
            container.add_widget(btn_change)

        elif self.current_step == 2:
            # Paso 2: Procesamiento
            proc_card = BoxLayout(orientation='vertical', size_hint_y=None, height='140dp', padding=20)
            with proc_card.canvas.before:
                from kivy.graphics import Color, RoundedRectangle, Line
                Color(*card_bg)
                r_c = RoundedRectangle(pos=proc_card.pos, size=proc_card.size, radius=[12])
                Color(*card_border)
                l_c = Line(rounded_rectangle=[proc_card.x, proc_card.y, proc_card.width, proc_card.height, 12], width=1)
                proc_card.bind(pos=lambda obj, val, r=r_c, l=l_c: (setattr(r, 'pos', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])),
                               size=lambda obj, val, r=r_c, l=l_c: (setattr(r, 'size', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])))

            lbl_proc = Label(text="Reconociendo materias, días, horas y aulas...\n\nPor favor espera unos segundos.",
                             color=accent_b, font_size='14sp', halign='center', valign='middle')
            lbl_proc.bind(size=lbl_proc.setter('text_size'))
            proc_card.add_widget(lbl_proc)
            container.add_widget(proc_card)

        elif self.current_step == 3:
            # Paso 3: Revisión y confirmación
            if self.ocr_error_message:
                lbl_err = Label(text=f"[color={orange_hex}][b]{self.ocr_error_message}[/b][/color]",
                                markup=True, font_size='12sp', size_hint_y=None, height='36dp', halign='left')
                lbl_err.bind(size=lbl_err.setter('text_size'))
                container.add_widget(lbl_err)

            lbl_rev = Label(text="Revisa y corrige los datos. Nada se guarda hasta que confirmes.",
                            color=text_s, font_size='12sp', size_hint_y=None, height='24dp', halign='left')
            lbl_rev.bind(size=lbl_rev.setter('text_size'))
            container.add_widget(lbl_rev)

            self.form_inputs = []
            days_names = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes']

            for i, q in enumerate(self.recognized_classes):
                c_card = BoxLayout(orientation='vertical', size_hint_y=None, height='190dp', padding=12, spacing=6)
                with c_card.canvas.before:
                    from kivy.graphics import Color, RoundedRectangle, Line
                    Color(*card_bg)
                    r_c = RoundedRectangle(pos=c_card.pos, size=c_card.size, radius=[12])
                    Color(*card_border)
                    l_c = Line(rounded_rectangle=[c_card.x, c_card.y, c_card.width, c_card.height, 12], width=1)
                    c_card.bind(pos=lambda obj, val, r=r_c, l=l_c: (setattr(r, 'pos', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])),
                                size=lambda obj, val, r=r_c, l=l_c: (setattr(r, 'size', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])))

                if q.get('fl'):
                    lbl_warn = Label(text=f"[color={orange_hex}][b]Revisar: baja confianza en el aula[/b][/color]",
                                     markup=True, font_size='11sp', size_hint_y=None, height='16dp', halign='left')
                    lbl_warn.bind(size=lbl_warn.setter('text_size'))
                    c_card.add_widget(lbl_warn)

                # Materia
                c_card.add_widget(Label(text="Materia", font_size='11sp', color=text_s, size_hint_y=None, height='16dp', halign='left'))
                txt_n = TextInput(text=q.get('n', ''), multiline=False, size_hint_y=None, height='34dp',
                                  background_normal='', background_color=input_bg, foreground_color=text_p, cursor_color=accent_b)
                c_card.add_widget(txt_n)

                # Fila Día y Aula
                row_mid = BoxLayout(size_hint_y=None, height='34dp', spacing=10)
                sp_day = Spinner(text=days_names[q.get('d', 0)], values=days_names, size_hint_x=0.5,
                                 background_color=card_bg, color=text_p)
                txt_a = TextInput(text=q.get('a', ''), multiline=False, size_hint_x=0.5,
                                  background_normal='', background_color=input_bg, foreground_color=text_p, cursor_color=accent_b)
                row_mid.add_widget(sp_day)
                row_mid.add_widget(txt_a)
                c_card.add_widget(row_mid)

                # Horario
                c_card.add_widget(Label(text="Horario", font_size='11sp', color=text_s, size_hint_y=None, height='16dp', halign='left'))
                txt_h = TextInput(text=q.get('h', ''), multiline=False, size_hint_y=None, height='34dp',
                                  background_normal='', background_color=input_bg, foreground_color=text_p, cursor_color=accent_b)
                c_card.add_widget(txt_h)

                self.form_inputs.append({'n': txt_n, 'd': sp_day, 'a': txt_a, 'h': txt_h})
                container.add_widget(c_card)

            btn_conf = Button(text="Confirmar y guardar horario", size_hint_y=None, height='46dp',
                              background_normal='', background_color=primary_c,
                              color=primary_txt, bold=True, font_size='15sp')
            with btn_conf.canvas.before:
                from kivy.graphics import Color, RoundedRectangle
                Color(*primary_c)
                r_cf = RoundedRectangle(pos=btn_conf.pos, size=btn_conf.size, radius=[12])
                btn_conf.bind(pos=lambda obj, val, r=r_cf: setattr(r, 'pos', val),
                              size=lambda obj, val, r=r_cf: setattr(r, 'size', val))
            btn_conf.bind(on_release=lambda x: self.confirm_save())

            btn_disc = Button(text="Descartar", size_hint_y=None, height='40dp',
                              background_normal='', background_color=card_bg,
                              color=accent_b)
            with btn_disc.canvas.before:
                from kivy.graphics import Color, RoundedRectangle, Line
                Color(*card_bg)
                r_dc = RoundedRectangle(pos=btn_disc.pos, size=btn_disc.size, radius=[12])
                Color(*card_border)
                l_dc = Line(rounded_rectangle=[btn_disc.x, btn_disc.y, btn_disc.width, btn_disc.height, 12], width=1)
                btn_disc.bind(pos=lambda obj, val, r=r_dc, l=l_dc: (setattr(r, 'pos', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])),
                              size=lambda obj, val, r=r_dc, l=l_dc: (setattr(r, 'size', val), setattr(l, 'rounded_rectangle', [obj.x, obj.y, obj.width, obj.height, 12])))
            btn_disc.bind(on_release=lambda x: self.discard())

            container.add_widget(btn_conf)
            container.add_widget(btn_disc)

    def pick_from_gallery(self):
        """Abre el selector nativo de Android (sin errores de permisos), explorador (Windows) o modal de Kivy."""
        if platform == 'android':
            try:
                from services.android_media import launch_android_gallery
                launch_android_gallery(self._on_image_selected, request_code=9104)
                return
            except Exception as exc:
                app = App.get_running_app()
                if app:
                    app.show_toast(f"No se pudo abrir la galería: {exc}")
                return

        try:
            from plyer import filechooser
            filechooser.open_file(
                on_selection=lambda sel: Clock.schedule_once(lambda dt: self._on_image_selected(sel[0]), 0) if sel else None,
                filters=[("Imágenes", "*.png", "*.jpg", "*.jpeg", "*.webp")]
            )
            return
        except Exception:
            pass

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
                title="Elige la imagen del horario",
                filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp")]
            )
            root.destroy()
            if file_path:
                self._on_image_selected(file_path)
            return
        except Exception:
            pass

        from screens.profile_screen import ImagePickerModal
        ImagePickerModal(on_select_cb=self._on_image_selected).open()

    def take_photo(self):
        """Usa la cámara nativa en Android con MediaStore URI o abre el selector de archivo en PC."""
        if platform == 'android':
            try:
                from android.permissions import Permission, check_permission, request_permissions  # pyright: ignore[reportMissingImports]
                cam_perm = getattr(Permission, 'CAMERA', 'android.permission.CAMERA')
                perms_needed = []
                if not check_permission(cam_perm):
                    perms_needed.append(cam_perm)

                # En Android <= 9 (API <= 28), MediaStore requiere WRITE_EXTERNAL_STORAGE
                from jnius import autoclass
                BuildVersion = autoclass('android.os.Build$VERSION')
                if BuildVersion.SDK_INT <= 28:
                    write_perm = getattr(Permission, 'WRITE_EXTERNAL_STORAGE', 'android.permission.WRITE_EXTERNAL_STORAGE')
                    if not check_permission(write_perm):
                        perms_needed.append(write_perm)

                if perms_needed:
                    def _on_perm_result(permissions, grants):
                        if any(p == cam_perm and g for p, g in zip(permissions, grants)) or check_permission(cam_perm):
                            Clock.schedule_once(lambda dt: self._launch_android_camera(), 0)
                        else:
                            Clock.schedule_once(
                                lambda dt: App.get_running_app().show_toast("Se necesita permiso de cámara para tomar la foto"),
                                0,
                            )
                    request_permissions(perms_needed, _on_perm_result)
                    return

                self._launch_android_camera()
                return
            except Exception as exc:
                app = App.get_running_app()
                if app:
                    app.show_toast(f"No se pudo abrir la cámara: {exc}")
                return

        app = App.get_running_app()
        if app:
            app.show_toast("Cámara nativa disponible en celular; elige una captura de tu PC")
        self.pick_from_gallery()

    def _launch_android_camera(self):
        """Lanza ACTION_IMAGE_CAPTURE usando content:// URI de MediaStore (compatible Android 7-15)."""
        try:
            import time
            from jnius import autoclass, cast
            from android import activity  # pyright: ignore[reportMissingImports]
            from services.android_media import copy_image_to_local

            REQUEST_CAMERA_CAPTURE = 9102
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Intent = autoclass('android.content.Intent')
            MediaStore = autoclass('android.provider.MediaStore')
            MediaImages = autoclass('android.provider.MediaStore$Images$Media')
            ContentValues = autoclass('android.content.ContentValues')
            BuildVersion = autoclass('android.os.Build$VERSION')
            JavaString = autoclass('java.lang.String')

            current_activity = PythonActivity.mActivity
            resolver = current_activity.getContentResolver()

            values = ContentValues()
            values.put(JavaString('_display_name'), JavaString(f'calcubro_horario_{int(time.time())}.jpg'))
            values.put(JavaString('mime_type'), JavaString('image/jpeg'))
            if BuildVersion.SDK_INT >= 29:
                values.put(JavaString('relative_path'), JavaString('Pictures/CalcuBro'))
            image_uri = resolver.insert(MediaImages.EXTERNAL_CONTENT_URI, values)
            if image_uri is None:
                raise RuntimeError("No se pudo crear archivo temporal en MediaStore")

            image_uri_str = image_uri.toString()

            def _on_activity_result(request_code, result_code, intent_data):
                if request_code != REQUEST_CAMERA_CAPTURE:
                    return
                try:
                    activity.unbind(on_activity_result=_on_activity_result)
                except Exception:
                    pass

                try:
                    Activity = autoclass('android.app.Activity')
                    if result_code != Activity.RESULT_OK:
                        try:
                            resolver.delete(image_uri, None, None)
                        except Exception:
                            pass
                        return

                    app = App.get_running_app()
                    target_dir = app.user_data_dir if app else os.path.dirname(os.path.abspath(__file__))
                    os.makedirs(target_dir, exist_ok=True)
                    photo_path = os.path.join(target_dir, 'horario_captura.jpg')
                    copied = copy_image_to_local(image_uri_str, photo_path)
                    if copied:
                        Clock.schedule_once(lambda dt: self._on_image_selected(copied), 0)
                    else:
                        Clock.schedule_once(
                            lambda dt: App.get_running_app().show_toast("No se pudo leer la foto capturada"),
                            0,
                        )
                except Exception as copy_exc:
                    err_txt = str(copy_exc)
                    Clock.schedule_once(
                        lambda dt: App.get_running_app().show_toast(f"Error guardando foto: {err_txt}"),
                        0,
                    )

            activity.bind(on_activity_result=_on_activity_result)
            cam_intent = Intent(MediaStore.ACTION_IMAGE_CAPTURE)
            cam_intent.putExtra(JavaString(MediaStore.EXTRA_OUTPUT), cast('android.os.Parcelable', image_uri))
            cam_intent.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION)
            current_activity.startActivityForResult(cam_intent, REQUEST_CAMERA_CAPTURE)
        except Exception as exc:
            err_txt = str(exc)
            Clock.schedule_once(
                lambda dt: App.get_running_app().show_toast(f"No se pudo abrir la cámara: {err_txt}"),
                0,
            )

    def _on_image_selected(self, image_path):
        resolved = image_path
        if image_path and str(image_path).startswith('content://'):
            from services.android_media import copy_image_to_local
            app = App.get_running_app()
            target_dir = app.user_data_dir if app else os.path.dirname(os.path.abspath(__file__))
            dest = os.path.join(target_dir, 'horario_galeria.jpg')
            resolved = copy_image_to_local(image_path, dest)

        if resolved and os.path.exists(resolved):
            self.selected_image_path = resolved
            self.set_step(1)
        else:
            app = App.get_running_app()
            if app:
                app.show_toast("No se seleccionó ninguna imagen válida")

    def start_ocr(self):
        if not self.selected_image_path or not os.path.exists(self.selected_image_path):
            app = App.get_running_app()
            if app:
                app.show_toast("Primero selecciona una imagen")
            self.set_step(0)
            return

        self.ocr_error_message = ""
        self.raw_ocr_text = ""
        self.set_step(2)
        threading.Thread(target=self._run_ocr_worker, args=(self.selected_image_path,), daemon=True).start()

    def _run_ocr_worker(self, image_path):
        classes, raw_text, err_msg = extract_schedule_from_image(image_path)
        Clock.schedule_once(lambda dt: self.finish_ocr(classes, raw_text, err_msg), 0)

    def finish_ocr(self, classes, raw_text='', err_msg=None):
        self.raw_ocr_text = raw_text or ''
        self.ocr_error_message = err_msg or ''
        if classes:
            self.recognized_classes = classes
        else:
            if not self.ocr_error_message:
                self.ocr_error_message = "No se detectaron clases automáticamente; complétalas manualmente."
            self.recognized_classes = [{'n': '', 'd': 0, 'h': '08:00 – 10:00', 'a': '', 'fl': 1}]
        self.set_step(3)

    def confirm_save(self):
        days_names = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes']

        app = App.get_running_app()
        store = app.data_store

        # Normalizar nombres para comparar sin distinguir mayúsculas
        def normalizar(texto):
            return ' '.join(str(texto).strip().casefold().split())

        # 1. Eliminar materias duplicadas que ya estén guardadas
        existing_subjects = set()
        unique_subjects = []

        for subject in store.subjects:
            name = normalizar(subject.get('n', ''))

            if name and name not in existing_subjects:
                unique_subjects.append(subject)
                existing_subjects.add(name)

        store.subjects[:] = unique_subjects

        # 2. Eliminar clases duplicadas del horario
        for day_classes in store.schedule:
            existing_classes = set()
            unique_classes = []

            for item in day_classes:
                class_name = normalizar(item.get('n', ''))
                class_hours = normalizar(item.get('h', ''))

                class_key = (class_name, class_hours)

                if class_key not in existing_classes:
                    unique_classes.append(item)
                    existing_classes.add(class_key)

            day_classes[:] = unique_classes

        # 3. Guardar las clases reconocidas
        for form in self.form_inputs:
            raw_name = form['n'].text.strip()

            if not raw_name:
                continue

            name = raw_name
            day_text = form['d'].text
            day_idx = days_names.index(day_text) if day_text in days_names else 0

            room = form['a'].text.strip() or "Aula"
            hours = form['h'].text.strip() or "08:00 – 10:00"

            # Evitar clases repetidas en el mismo día y horario
            if day_idx < len(store.schedule):
                existing_classes = {
                    (
                        normalizar(item.get('n', '')),
                        normalizar(item.get('h', ''))
                    )
                    for item in store.schedule[day_idx]
                }

                class_key = (normalizar(name), normalizar(hours))

                if class_key not in existing_classes:
                    store.schedule[day_idx].append({
                        'n': name,
                        'h': hours,
                        'a': room
                    })

                    store.schedule[day_idx].sort(
                        key=lambda item: item.get('h', '')
                    )

            # Registrar la materia solamente una vez
            subject_key = normalizar(name)

            if subject_key not in existing_subjects:
                new_subject = {
                    'n': name,
                    'teacher': '',
                    'pmin': 7.0,
                    'pgoal': 8.5,
                    'a': 0.0,
                    'p': 0.0,
                    'categories': []
                }

                store.subjects.append(new_subject)
                existing_subjects.add(subject_key)

        # 4. Guardar los cambios
        store.save_data()

        # 5. Actualizar la pantalla de materias
        if hasattr(app, 'sm') and app.sm.has_screen('subjects'):
            app.sm.get_screen('subjects').refresh_subjects()

        app.show_toast("Horario y materias guardados correctamente")
        app.go_screen('schedule', clear_history=True)

    def discard(self):
        App.get_running_app().go_screen('schedule')
