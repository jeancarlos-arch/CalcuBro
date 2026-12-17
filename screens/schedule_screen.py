
import datetime
import re
from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.modalview import ModalView
from kivy.uix.spinner import Spinner
from kivy.properties import StringProperty, NumericProperty, BooleanProperty
from kivy.app import App
from services.notifications import parse_time_range


def classify_day_classes(classes, now_minutes=None):
    """Clasifica las clases del día según la hora actual."""
    if now_minutes is None:
        now = datetime.datetime.now()
        now_minutes = now.hour * 60 + now.minute

    statuses = {}
    parsed = []

    for idx, cls in enumerate(classes):
        rng = parse_time_range(cls.get('h', ''))
        parsed.append((idx, rng))
        statuses[idx] = 'unknown'

    ongoing_indices = []
    upcoming_items = []

    for idx, rng in parsed:
        if rng is None:
            continue

        start_m, end_m = rng

        if start_m <= now_minutes < end_m:
            statuses[idx] = 'ongoing'
            ongoing_indices.append((start_m, idx))
        elif now_minutes < start_m:
            upcoming_items.append((start_m, idx))
        else:
            statuses[idx] = 'finished'

    upcoming_items.sort(key=lambda item: item[0])
    ongoing_indices.sort(key=lambda item: item[0])

    if upcoming_items:
        statuses[upcoming_items[0][1]] = 'next'

    if ongoing_indices:
        active_idx = ongoing_indices[0][1]
        next_idx = upcoming_items[0][1] if upcoming_items else None
    elif upcoming_items:
        active_idx = upcoming_items[0][1]
        next_idx = upcoming_items[1][1] if len(upcoming_items) > 1 else None
    else:
        has_any_parsed = any(rng is not None for _, rng in parsed)

        if not has_any_parsed and classes:
            active_idx = 0
            next_idx = 1 if len(classes) > 1 else None
        else:
            active_idx = None
            next_idx = None

    return statuses, active_idx, next_idx


def make_rounded_btn(text, bg_color, text_color=None, height='44dp', bold=True):
    """Crea un botón con esquinas redondeadas usando canvas."""
    from kivy.metrics import dp

    app = App.get_running_app()

    if text_color is None:
        text_color = app.primary_text if app else (0.063, 0.094, 0.153, 1)

    btn = Button(
        text=text,
        size_hint_y=None,
        height=height,
        background_normal='',
        background_down='',
        background_color=(0, 0, 0, 0),
        color=text_color,
        bold=bold,
        font_size='14sp'
    )

    from kivy.graphics import Color, RoundedRectangle

    with btn.canvas.before:
        Color(*bg_color)
        rect = RoundedRectangle(pos=btn.pos, size=btn.size, radius=[dp(12)])

        btn.bind(
            pos=lambda obj, val, r=rect: setattr(r, 'pos', val),
            size=lambda obj, val, r=rect: setattr(r, 'size', val)
        )

    return btn


class ClassModal(ModalView):

    def __init__(self, day_index, class_index, on_save_cb, on_delete_cb=None, **kwargs):
        super().__init__(**kwargs)

        self.size_hint = (0.9, 0.7)
        self.auto_dismiss = True
        self.background_color = (0, 0, 0, 0.75)

        self.day_index = day_index
        self.class_index = class_index
        self.on_save_cb = on_save_cb
        self.on_delete_cb = on_delete_cb

        app = App.get_running_app()
        store = app.data_store if app else None
        class_data = {}

        if store and 0 <= day_index < len(store.schedule):
            day_classes = store.schedule[day_index]

            if 0 <= class_index < len(day_classes):
                class_data = day_classes[class_index]

        card_bg = app.card_color if app else (0.106, 0.149, 0.220, 1)
        card_border = app.card_border if app else (0.173, 0.227, 0.322, 1)
        input_bg = app.input_bg if app else (0.063, 0.094, 0.153, 1)
        text_p = app.text_primary if app else (0.957, 0.965, 0.980, 1)
        text_s = app.text_secondary if app else (0.627, 0.682, 0.753, 1)
        primary_c = app.primary_color if app else (0.337, 0.537, 0.910, 1)
        primary_txt = app.primary_text if app else (0.063, 0.094, 0.153, 1)
        orange_c = app.orange_color if app else (0.949, 0.651, 0.353, 1)
        accent_b = app.accent_blue if app else (0.545, 0.718, 1.0, 1)

        root = BoxLayout(orientation='vertical', padding=16, spacing=10)

        with root.canvas.before:
            from kivy.graphics import Color, RoundedRectangle, Line

            Color(*card_bg)
            rect = RoundedRectangle(pos=root.pos, size=root.size, radius=[14])

            Color(*card_border)
            line = Line(
                rounded_rectangle=[root.x, root.y, root.width, root.height, 14],
                width=1
            )

            def update_root(obj, val, r=rect, l=line):
                r.pos = obj.pos
                r.size = obj.size
                l.rounded_rectangle = [obj.x, obj.y, obj.width, obj.height, 14]

            root.bind(pos=update_root, size=update_root)

        title = "Editar clase" if class_index >= 0 else "Agregar clase"

        root.add_widget(Label(
            text=f"[b]{title}[/b]",
            markup=True,
            font_size='18sp',
            size_hint_y=None,
            height='32dp',
            color=text_p
        ))

        subject_names = [
            s.get('n', '') for s in store.subjects if s.get('n')
        ] if store else []

        if subject_names:
            root.add_widget(Label(
                text="Seleccionar de tus materias:",
                size_hint_y=None,
                height='18dp',
                halign='left',
                color=text_s
            ))

            default_sp = (
                class_data.get('n', '')
                if class_data.get('n') in subject_names
                else "Elegir de tus materias..."
            )

            self.sp_subject = Spinner(
                text=default_sp,
                values=subject_names,
                size_hint_y=None,
                height='38dp',
                background_color=card_bg,
                color=text_p
            )

            self.sp_subject.bind(
                text=lambda inst, val: setattr(self.txt_name, 'text', val)
                if val in subject_names else None
            )

            root.add_widget(self.sp_subject)

        root.add_widget(Label(
            text="Nombre de la materia *",
            size_hint_y=None,
            height='18dp',
            halign='left',
            color=text_s
        ))

        self.txt_name = TextInput(
            text=str(class_data.get('n', '')),
            hint_text="Ej: Programación II",
            multiline=False,
            size_hint_y=None,
            height='38dp',
            background_normal='',
            background_color=input_bg,
            foreground_color=text_p,
            cursor_color=accent_b
        )

        root.add_widget(self.txt_name)

        root.add_widget(Label(
            text="Horario (ej: 08:00 – 10:00) *",
            size_hint_y=None,
            height='18dp',
            halign='left',
            color=text_s
        ))

        self.txt_time = TextInput(
            text=str(class_data.get('h', '08:00 – 10:00')),
            hint_text="08:00 – 10:00",
            multiline=False,
            size_hint_y=None,
            height='38dp',
            background_normal='',
            background_color=input_bg,
            foreground_color=text_p,
            cursor_color=accent_b
        )

        root.add_widget(self.txt_time)

        root.add_widget(Label(
            text="Aula o enlace virtual",
            size_hint_y=None,
            height='18dp',
            halign='left',
            color=text_s
        ))

        self.txt_room = TextInput(
            text=str(class_data.get('a', 'Aula 101')),
            hint_text="Ej: Lab 3, Aula B-204, Zoom",
            multiline=False,
            size_hint_y=None,
            height='38dp',
            background_normal='',
            background_color=input_bg,
            foreground_color=text_p,
            cursor_color=accent_b
        )

        root.add_widget(self.txt_room)

        btn_save = make_rounded_btn(
            "Guardar clase", primary_c, primary_txt, height='44dp'
        )
        btn_save.bind(on_release=self.save)
        root.add_widget(btn_save)

        if class_index >= 0:
            btn_del = make_rounded_btn(
                "Eliminar clase", card_bg, orange_c,
                height='40dp', bold=False
            )
            btn_del.bind(on_release=self.delete)
            root.add_widget(btn_del)

        btn_cancel = make_rounded_btn(
            "Cancelar", card_bg, accent_b,
            height='40dp', bold=False
        )
        btn_cancel.bind(on_release=self.dismiss)
        root.add_widget(btn_cancel)

        self.add_widget(root)

    def save(self, *args):
        name = self.txt_name.text.strip()
        time_str = self.txt_time.text.strip()
        room = self.txt_room.text.strip()

        if not name or not time_str:
            App.get_running_app().show_toast(
                "Materia y horario son obligatorios"
            )
            return

        if self.on_save_cb:
            self.on_save_cb(
                self.day_index, self.class_index,
                name, time_str, room
            )

        self.dismiss()

    def delete(self, *args):
        if self.on_delete_cb:
            self.on_delete_cb(self.day_index, self.class_index)

        self.dismiss()


class ScheduleScreen(Screen):

    week_range_text = StringProperty("")
    current_day_idx = NumericProperty(0)
    class_reminder_active = BooleanProperty(True)

    d0_text = StringProperty("Lun\n--")
    d1_text = StringProperty("Mar\n--")
    d2_text = StringProperty("Mié\n--")
    d3_text = StringProperty("Jue\n--")
    d4_text = StringProperty("Vie\n--")

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.week_offset = 0
        self.day_names = [
            "Lunes", "Martes", "Miércoles", "Jueves", "Viernes"
        ]

    def on_pre_enter(self, *args):
        app = App.get_running_app()

        if app and hasattr(app, 'data_store'):
            self.class_reminder_active = bool(
                getattr(app.data_store, 'class_notifications', True)
            )

        today_wd = datetime.date.today().weekday()

        if self.week_offset == 0:
            self.current_day_idx = min(today_wd, 4)

        self.update_week_text()
        self.refresh_classes()

    def get_monday_of_current_view(self):
        today = datetime.date.today()
        monday = today - datetime.timedelta(days=today.weekday())
        monday += datetime.timedelta(weeks=self.week_offset)
        return monday

    def update_week_text(self):
        months_es = [
            "ene", "feb", "mar", "abr", "may", "jun",
            "jul", "ago", "sep", "oct", "nov", "dic"
        ]

        mon = self.get_monday_of_current_view()
        fri = mon + datetime.timedelta(days=4)

        m_str1 = months_es[mon.month - 1]
        m_str2 = months_es[fri.month - 1]

        if mon.month == fri.month:
            self.week_range_text = (
                f"{mon.day} – {fri.day} {m_str1} {mon.year}"
            )
        else:
            self.week_range_text = (
                f"{mon.day} {m_str1} – {fri.day} {m_str2} {mon.year}"
            )

        d_names = ["Lun", "Mar", "Mié", "Jue", "Vie"]
        chips_texts = []

        for i in range(5):
            d_date = mon + datetime.timedelta(days=i)
            chips_texts.append(f"{d_names[i]}\n{d_date.day}")

        self.d0_text = chips_texts[0]
        self.d1_text = chips_texts[1]
        self.d2_text = chips_texts[2]
        self.d3_text = chips_texts[3]
        self.d4_text = chips_texts[4]

    def prev_week(self):
        self.week_offset -= 1
        self.update_week_text()
        self.refresh_classes()

    def next_week(self):
        self.week_offset += 1
        self.update_week_text()
        self.refresh_classes()

    def select_day(self, day_index):
        self.current_day_idx = day_index
        self.refresh_classes()

    def refresh_classes(self):
        app = App.get_running_app()

        if not app or not hasattr(app, 'data_store'):
            return

        store = app.data_store
        container = self.ids.get('classes_container')

        if not container:
            return

        container.clear_widgets()

        if 0 <= self.current_day_idx < len(store.schedule):
            classes = store.schedule[self.current_day_idx]
        else:
            classes = []

        card_bg = app.card_color
        card_border = app.card_border
        text_p = app.text_primary
        text_s = app.text_secondary
        accent_b = app.accent_blue
        green_hex = app.green_color_hex
        blue_hex = app.accent_blue_hex

        if not classes:
            from kivy.factory import Factory

            day_name = self.day_names[self.current_day_idx]
            has_any_class = any(bool(day_list) for day_list in store.schedule)

            empty_box = BoxLayout(
                orientation='vertical',
                size_hint_y=None,
                padding=[14, 12],
                spacing=6
            )
            empty_box.bind(minimum_height=empty_box.setter('height'))

            with empty_box.canvas.before:
                from kivy.graphics import Color, RoundedRectangle, Line

                Color(*card_bg)
                r_c = RoundedRectangle(
                    pos=empty_box.pos,
                    size=empty_box.size,
                    radius=[12]
                )

                Color(*card_border)
                l_c = Line(
                    rounded_rectangle=[
                        empty_box.x, empty_box.y,
                        empty_box.width, empty_box.height, 12
                    ],
                    width=1
                )

                empty_box.bind(
                    pos=lambda obj, val, r=r_c, l=l_c: (
                        setattr(r, 'pos', val),
                        setattr(l, 'rounded_rectangle', [
                            obj.x, obj.y, obj.width, obj.height, 12
                        ])
                    ),
                    size=lambda obj, val, r=r_c, l=l_c: (
                        setattr(r, 'size', val),
                        setattr(l, 'rounded_rectangle', [
                            obj.x, obj.y, obj.width, obj.height, 12
                        ])
                    )
                )

            if getattr(app, 'mascot_enabled', True) and app.get_mascot_source('sleep'):
                if not has_any_class:
                    sleep_msg = (
                        "Aún no tienes clases en tu horario. "
                        "Toca '+ Agregar clase' o importa una foto para comenzar."
                    )
                else:
                    sleep_msg = (
                        f"Hoy no hay clases el {day_name}. "
                        "¡Buen momento para descansar o repasar un poquito!"
                    )

                banner = Factory.ChoclitoBanner(
                    pose='sleep',
                    message=sleep_msg,
                    mascot_size=76,
                    inside_card=True
                )
                empty_box.add_widget(banner)

            else:
                lbl1 = Label(
                    text=f"[b]Sin clases programadas para el {day_name}[/b]",
                    markup=True,
                    color=text_p,
                    font_size='14sp',
                    size_hint_y=None,
                    height='24dp',
                    halign='left'
                )
                lbl1.bind(size=lbl1.setter('text_size'))

                sub_msg = (
                    "Toca '+ Agregar clase' para registrar tu horario de este día."
                    if has_any_class
                    else "Sin clases registradas. Toca '+ Agregar clase' o importa una foto de tu horario."
                )

                lbl2 = Label(
                    text=sub_msg,
                    color=text_s,
                    font_size='12sp',
                    size_hint_y=None,
                    height='36dp',
                    halign='left'
                )
                lbl2.bind(size=lbl2.setter('text_size'))

                empty_box.add_widget(lbl1)
                empty_box.add_widget(lbl2)

            container.add_widget(empty_box)
            return

        is_today = (
            self.week_offset == 0
            and self.current_day_idx == datetime.date.today().weekday()
        )

        statuses, _, _ = (
            classify_day_classes(classes)
            if is_today else ({}, None, None)
        )

        subject_map = {
            s.get('n', '').strip().lower(): s.get('n', '')
            for s in store.subjects if s.get('n')
        }

        sec_hex = app.text_secondary_hex

        for idx, c in enumerate(classes):
            tag_text = ""

            if is_today:
                st = statuses.get(idx, 'unknown')

                if st == 'ongoing':
                    tag_text = f" [color={green_hex}]· En curso[/color]"
                elif st == 'next':
                    tag_text = f" [color={blue_hex}]· Próxima[/color]"
                elif st == 'finished':
                    tag_text = f" [color={sec_hex}]· Finalizada[/color]"

            card = BoxLayout(
                orientation='vertical',
                size_hint_y=None,
                height='86dp',
                padding=[14, 10],
                spacing=4
            )

            with card.canvas.before:
                from kivy.graphics import Color, RoundedRectangle, Line

                Color(*card_bg)
                r_bg = RoundedRectangle(
                    pos=card.pos,
                    size=card.size,
                    radius=[12]
                )

                Color(*card_border)
                l_bg = Line(
                    rounded_rectangle=[
                        card.x, card.y, card.width, card.height, 12
                    ],
                    width=1
                )

                def _update_c(obj, val, r=r_bg, l=l_bg):
                    r.pos = obj.pos
                    r.size = obj.size
                    l.rounded_rectangle = [
                        obj.x, obj.y, obj.width, obj.height, 12
                    ]

                card.bind(pos=_update_c, size=_update_c)

            top_row = BoxLayout(size_hint_y=None, height='20dp')

            lbl_time = Label(
                text=f"[font=MaterialIcons][/font]  {c.get('h', '')}{tag_text}",
                markup=True,
                color=accent_b,
                font_size='12sp',
                halign='left',
                valign='middle'
            )
            lbl_time.bind(size=lbl_time.setter('text_size'))
            top_row.add_widget(lbl_time)

            from kivy.metrics import dp

            lbl_name = Label(
                text=f"[b]{c.get('n', '')}[/b]",
                markup=True,
                color=text_p,
                font_size='15sp',
                halign='left',
                valign='top',
                size_hint_y=None,
                height=dp(24)
            )
            lbl_name.bind(width=lambda inst, val: setattr(inst, 'text_size', (val, None)))
            lbl_name.bind(texture_size=lambda inst, ts: setattr(inst, 'height', max(dp(24), ts[1])))

            room_str = (
                f"[font=MaterialIcons][/font]  Aula: {c.get('a', '')}"
                if c.get('a')
                else "[font=MaterialIcons][/font]  Aula no especificada"
            )

            lbl_room = Label(
                text=room_str,
                markup=True,
                color=text_s,
                font_size='12sp',
                halign='left',
                valign='middle',
                size_hint_y=None,
                height='18dp'
            )
            lbl_room.bind(size=lbl_room.setter('text_size'))

            card.add_widget(top_row)
            card.add_widget(lbl_name)
            card.add_widget(lbl_room)

            from kivy.uix.relativelayout import RelativeLayout

            rl = RelativeLayout(size_hint_y=None, height=dp(86))
            lbl_name.bind(
                height=lambda inst, h, c_box=card, r_box=rl: (
                    setattr(c_box, 'height', max(dp(86), h + dp(66))),
                    setattr(r_box, 'height', max(dp(86), h + dp(66))),
                )
            )

            btn_click = Button(
                background_color=(0, 0, 0, 0),
                size_hint=(1, 1)
            )
            btn_click.bind(
                on_release=lambda x, i=idx: self.open_class_modal(i)
            )

            rl.add_widget(card)
            rl.add_widget(btn_click)

            matched_subj = subject_map.get(
                c.get('n', '').strip().lower()
            )

            if matched_subj:
                from kivy.metrics import dp

                btn_notes = Button(
                    text="[font=MaterialIcons]\ue873[/font] Notas",
                    markup=True,
                    font_size='11sp',
                    bold=True,
                    size_hint=(None, None),
                    size=(dp(72), dp(26)),
                    pos_hint={'right': 0.97, 'top': 0.90},
                    background_normal='',
                    background_down='',
                    background_color=(0, 0, 0, 0),
                    color=accent_b
                )

                with btn_notes.canvas.before:
                    from kivy.graphics import Color, RoundedRectangle, Line

                    Color(*app.btn_pressed)
                    rn = RoundedRectangle(
                        pos=btn_notes.pos,
                        size=btn_notes.size,
                        radius=[dp(8)]
                    )

                    Color(*card_border)
                    ln = Line(
                        rounded_rectangle=[
                            btn_notes.x, btn_notes.y,
                            btn_notes.width, btn_notes.height, dp(8)
                        ],
                        width=1
                    )

                    btn_notes.bind(
                        pos=lambda obj, val, r=rn, l=ln: (
                            setattr(r, 'pos', val),
                            setattr(l, 'rounded_rectangle', [
                                obj.x, obj.y, obj.width, obj.height, dp(8)
                            ])
                        ),
                        size=lambda obj, val, r=rn, l=ln: (
                            setattr(r, 'size', val),
                            setattr(l, 'rounded_rectangle', [
                                obj.x, obj.y, obj.width, obj.height, dp(8)
                            ])
                        )
                    )

                btn_notes.bind(
                    on_release=lambda x, sname=matched_subj:
                    self.open_subject_detail(sname)
                )

                rl.add_widget(btn_notes)

            container.add_widget(rl)

    def open_subject_detail(self, subject_name):
        app = App.get_running_app()

        if app and hasattr(app, 'data_store'):
            app.data_store.active_subject = subject_name
            app.go_screen('detail')

    def open_class_modal(self, class_index=-1):
        modal = ClassModal(
            day_index=self.current_day_idx,
            class_index=class_index,
            on_save_cb=self.save_class,
            on_delete_cb=self.delete_class
        )
        modal.open()

    def save_class(self, day_idx, class_idx, name, time_str, room):
        store = App.get_running_app().data_store

        while len(store.schedule) <= day_idx:
            store.schedule.append([])

        day_classes = store.schedule[day_idx]

        if 0 <= class_idx < len(day_classes):
            day_classes[class_idx] = {
                'n': name,
                'h': time_str,
                'a': room
            }
            App.get_running_app().show_toast(
                f"Clase '{name}' actualizada"
            )
        else:
            day_classes.append({
                'n': name,
                'h': time_str,
                'a': room
            })
            App.get_running_app().show_toast(
                f"Clase '{name}' agregada"
            )

        store.save_data()
        self.refresh_classes()

    def delete_class(self, day_idx, class_idx):
        store = App.get_running_app().data_store

        if 0 <= day_idx < len(store.schedule):
            day_classes = store.schedule[day_idx]

            if 0 <= class_idx < len(day_classes):
                removed = day_classes.pop(class_idx)
                store.save_data()

                App.get_running_app().show_toast(
                    f"Clase '{removed.get('n', '')}' eliminada"
                )

                self.refresh_classes()

    def confirm_clear_week(self):
        app = App.get_running_app()
        store = app.data_store

        total_classes = sum(len(day) for day in store.schedule)
        total_subjects = len(store.subjects)

        if total_classes == 0 and total_subjects == 0:
            app.show_toast("El horario y las materias ya están vacíos")
            return

        modal = ModalView(
            size_hint=(0.88, None),
            height='230dp',
            auto_dismiss=False,
            background='',
            background_color=(0, 0, 0, 0),
            overlay_color=(0, 0, 0, 0.72)
        )

        content = BoxLayout(
            orientation='vertical',
            padding=18,
            spacing=12
        )
        with content.canvas.before:
            from kivy.graphics import Color, RoundedRectangle, Line
            Color(*app.card_color)
            m_rect = RoundedRectangle(pos=content.pos, size=content.size, radius=[16])
            Color(*app.card_border)
            m_line = Line(
                rounded_rectangle=[content.x, content.y, content.width, content.height, 16],
                width=1.2
            )

            def _upd_modal(obj, val, r=m_rect, l=m_line):
                r.pos = obj.pos
                r.size = obj.size
                l.rounded_rectangle = [obj.x, obj.y, obj.width, obj.height, 16]

            content.bind(pos=_upd_modal, size=_upd_modal)

        lbl_title = Label(
            text="[b]¿Vaciar horario semanal?[/b]",
            markup=True,
            font_size='18sp',
            color=app.text_primary,
            halign='center',
            valign='middle',
            size_hint_y=None,
            height='30dp'
        )
        lbl_title.bind(size=lbl_title.setter('text_size'))
        content.add_widget(lbl_title)

        lbl_desc = Label(
            text=(
                f"Se eliminarán las {total_classes} clases "
                "del horario semanal, todas tus materias "
                f"({total_subjects}) y sus calificaciones. "
                "Esta acción no se puede deshacer."
            ),
            color=app.text_secondary,
            font_size='13sp',
            halign='center',
            valign='middle'
        )
        lbl_desc.bind(width=lambda inst, w: setattr(inst, 'text_size', (w, None)))
        content.add_widget(lbl_desc)

        buttons = BoxLayout(
            size_hint_y=None,
            height='44dp',
            spacing=10
        )

        btn_cancel = Button(
            text="Cancelar",
            background_normal='',
            background_down='',
            background_color=(0, 0, 0, 0),
            color=app.text_primary,
            bold=True,
            font_size='14sp'
        )
        with btn_cancel.canvas.before:
            from kivy.graphics import Color as BC1, RoundedRectangle as BR1
            BC1(*app.card_border)
            r_c1 = BR1(pos=btn_cancel.pos, size=btn_cancel.size, radius=[10])
            btn_cancel.bind(
                pos=lambda o, v, r=r_c1: setattr(r, 'pos', v),
                size=lambda o, v, r=r_c1: setattr(r, 'size', v)
            )

        btn_confirm = Button(
            text="Vaciar horario",
            background_normal='',
            background_down='',
            background_color=(0, 0, 0, 0),
            color=app.bg_color,
            bold=True,
            font_size='14sp'
        )
        with btn_confirm.canvas.before:
            from kivy.graphics import Color as BC2, RoundedRectangle as BR2
            BC2(*app.orange_color)
            r_c2 = BR2(pos=btn_confirm.pos, size=btn_confirm.size, radius=[10])
            btn_confirm.bind(
                pos=lambda o, v, r=r_c2: setattr(r, 'pos', v),
                size=lambda o, v, r=r_c2: setattr(r, 'size', v)
            )

        btn_cancel.bind(on_release=modal.dismiss)

        def clear_confirmed(*args):
            modal.dismiss()
            self.clear_week_schedule()

        btn_confirm.bind(on_release=clear_confirmed)

        buttons.add_widget(btn_cancel)
        buttons.add_widget(btn_confirm)

        content.add_widget(buttons)
        modal.add_widget(content)
        modal.open()

    def clear_week_schedule(self):
        app = App.get_running_app()
        store = app.data_store

        # Eliminar todas las clases del horario
        store.schedule[:] = [[] for _ in range(5)]

        # Eliminar todas las materias y sus calificaciones
        store.subjects.clear()

        # Limpiar la materia seleccionada
        store.active_subject = ''

        # Guardar los cambios
        store.save_data()

        # Actualizar la pantalla del horario
        self.refresh_classes()

        # Actualizar la pantalla de materias
        if hasattr(app, 'sm') and app.sm.has_screen('subjects'):
            app.sm.get_screen('subjects').refresh_subjects()

        app.show_toast(
            "Horario, materias y calificaciones eliminados correctamente"
        )

    def toggle_reminder(self, is_active=None):
        new_val = (
            not self.class_reminder_active
            if is_active is None
            else bool(is_active)
        )

        if new_val == self.class_reminder_active:
            return

        self.class_reminder_active = new_val
        app = App.get_running_app()

        if app and hasattr(app, 'data_store'):
            app.data_store.class_notifications = self.class_reminder_active
            app.data_store.save_data()

        msg = (
            "Recordatorios de clase activados (30 min antes)"
            if self.class_reminder_active
            else "Recordatorios de clase desactivados"
        )

        if app:
            app.show_toast(msg)

    def go_import(self):
        App.get_running_app().go_screen('import_schedule')
