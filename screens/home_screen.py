import datetime
from kivy.uix.screenmanager import Screen
from kivy.properties import StringProperty, NumericProperty
from kivy.app import App
<<<<<<< HEAD
from kivy.uix.button import Button
from kivy.graphics import Color, RoundedRectangle
from screens.bot_modal import BotAssistantModal
=======
from screens.schedule_screen import classify_day_classes
>>>>>>> origin/jomar


class HomeScreen(Screen):
    greeting_text = StringProperty("Buenos días")
    student_subtitle = StringProperty("")
    choclito_pose = StringProperty("cool")
    choclito_bubble_text = StringProperty("¡Hola! Revisa tu día y sigue sumando avances.")

    # Horario dinámico de hoy
    active_class_name = StringProperty("Sin clases programadas")
    active_class_room = StringProperty("Toca para abrir tu horario")
    active_class_time = StringProperty("Día libre")
    next_class_info = StringProperty("Registra tus clases en la pestaña Horario")

    # Progreso de materias dinámico
    subjects_count_text = StringProperty("0 materias registradas")
    progress_percent = NumericProperty(0)
    progress_avg_text = StringProperty("0.00")
    motivational_text = StringProperty("¡Vas muy bien, cada paso cuenta!")

    # Pendientes de hoy
    reminders_count_text = StringProperty("0 actividades")
    reminders_summary_text = StringProperty("No tienes pendientes programados")

    def on_pre_enter(self, *args):
        self.refresh_dashboard()

    def refresh_dashboard(self):
        app = App.get_running_app()
        if not app or not hasattr(app, 'data_store'):
            return

        store = app.data_store

        # 1. Datos del estudiante y saludo según la hora
        now = datetime.datetime.now()
        if 5 <= now.hour < 12:
            saludo = "Buenos días"
        elif 12 <= now.hour < 19:
            saludo = "Buenas tardes"
        else:
            saludo = "Buenas noches"

        raw_name = store.student_name.strip() if store.student_name else ""
<<<<<<< HEAD
=======
        if raw_name:
            first_name = raw_name.split()[0]
            self.greeting_text = f"{saludo}, {first_name}"
>>>>>>> origin/jomar
        first_name = raw_name.split()[0] if raw_name else ""
        if first_name:
            self.greeting_text = f"Buenos días, {first_name}"
        else:
            self.greeting_text = saludo

        career = store.student_career.strip() if store.student_career else ""
        semester = store.student_semester.strip() if store.student_semester else ""
        if career and semester:
            self.student_subtitle = f"{career} · {semester}"
        elif career or semester:
            self.student_subtitle = f"{career}{semester}"
        else:
            self.student_subtitle = ""

        # 2. Horario inteligente del día actual
        weekday = now.weekday()
        day_idx = min(weekday, 4)  # 0 a 4 (Lunes a Viernes)
        day_names = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
        today_name = day_names[day_idx] if weekday < 5 else "Fin de semana"

        if weekday < 5 and day_idx < len(store.schedule) and store.schedule[day_idx]:
            classes = store.schedule[day_idx]
            statuses, active_idx, next_idx = classify_day_classes(classes, now.hour * 60 + now.minute)

            if active_idx is not None:
                active_c = classes[active_idx]
                st = statuses.get(active_idx, 'unknown')
                badge = "EN CURSO" if st == 'ongoing' else ("PRÓXIMA" if st == 'next' else "")
                time_label = f"{today_name} · {badge} · {active_c.get('h', '')}" if badge else f"{today_name} · {active_c.get('h', '')}"

                self.active_class_name = active_c.get('n', 'Clase')
                self.active_class_room = f"Aula: {active_c.get('a', 'Por definir')}"
                self.active_class_time = time_label

                if next_idx is not None:
                    next_c = classes[next_idx]
                    prefix = "Siguiente" if st == 'ongoing' else "Después"
                    self.next_class_info = f"{prefix}: {next_c.get('n', '')} · {next_c.get('h', '')}"
                else:
                    self.next_class_info = "Última clase del día" if st == 'ongoing' else "Única clase pendiente hoy"
            else:
                self.active_class_time = f"{today_name} · Clases completadas"
                self.active_class_name = "¡Terminaste tus clases de hoy!"
                # Buscar primera clase del siguiente día hábil
                next_day_info = None
                for offset in range(1, 6):
                    cand_idx = (day_idx + offset) % 5
                    if cand_idx < len(store.schedule) and store.schedule[cand_idx]:
                        first_next = store.schedule[cand_idx][0]
                        label_day = "Mañana" if (day_idx + 1 < 5 and offset == 1) else day_names[cand_idx]
                        next_day_info = f"{label_day}: {first_next.get('n', '')} · {first_next.get('h', '')}"
                        break
                self.active_class_room = next_day_info or "Descansa o revisa tus pendientes"
                self.next_class_info = "Toca para ver tu horario semanal"
        else:
            self.active_class_name = "Sin clases programadas para hoy"
            self.active_class_room = "Toca para ver o agregar clases en tu horario"
            self.active_class_time = f"{today_name} · Sin horario activo"
            self.next_class_info = "Organiza tu semana en la pestaña Horario"

        # 3. Pendientes de hoy (Recordatorios)
        active_rems = [r for r in store.reminders if r.get('on', 0)] or store.reminders
        cnt = len(active_rems)
        if active_rems:
            self.reminders_count_text = f"{cnt} {'actividad' if cnt == 1 else 'actividades'}"
            top2 = active_rems[:2]
            self.reminders_summary_text = "\n".join([f"• {r.get('t', '')} · {r.get('d', '')}" for r in top2])
        else:
            self.reminders_count_text = "0 actividades"
            self.reminders_summary_text = "No tienes pendientes para hoy. ¡Todo al día!"

        # 4. Materias y progreso general del semestre
        subjects = store.subjects
        count = len(subjects)
        self.subjects_count_text = f"{count} {'materia' if count == 1 else 'materias'} en curso"

        if subjects:
            avg = store.get_general_avg()
            adv = store.get_general_adv()
            self.progress_percent = int(round(adv))
            self.progress_avg_text = f"{avg:.2f}"
            self.motivational_text = f"Promedio general {avg:.2f}. ¡Vas muy bien, cada paso cuenta!"
        else:
            avg = None
            self.progress_percent = 0
            self.progress_avg_text = "0.00"
            self.motivational_text = "Registra tus materias para monitorear tu progreso académico."

        # 5. Mensaje y pose dinámica de Choclito adaptado al estado real del usuario
        has_schedule = any(bool(day) for day in store.schedule)
        has_any_data = bool(subjects or store.reminders or has_schedule or store.diary_entries)
        name_suffix = f", {first_name}" if first_name else ""
        pending_phrase = (
            "no tienes pendientes activos"
            if cnt == 0
            else f"tienes {cnt} {'pendiente' if cnt == 1 else 'pendientes'}"
        )

        if not has_any_data:
            self.choclito_pose = "hero"
            self.choclito_bubble_text = (
                f"¡Hola{name_suffix}! Tu espacio está listo. Agrega tus materias, horario o recordatorios para empezar."
            )
        elif avg is not None:
            if adv > 0 and avg < 7.0:
                self.choclito_pose = "think"
                self.choclito_bubble_text = (
                    f"Hoy {pending_phrase} y tu promedio es {avg:.2f}. Un repaso a tiempo ayuda mucho{name_suffix}."
                )
            elif adv > 0 and avg >= 9.0 and cnt == 0:
                self.choclito_pose = "party"
                self.choclito_bubble_text = (
                    f"¡Sin pendientes y con {avg:.2f} de promedio! Sigue así{name_suffix}."
                )
            else:
                self.choclito_pose = "cool"
                self.choclito_bubble_text = (
                    f"Hoy {pending_phrase} y vas con {avg:.2f} de promedio. ¡Tú puedes{name_suffix}!"
                )
        else:
            self.choclito_pose = "cool"
            self.choclito_bubble_text = (
                f"Hoy {pending_phrase}. Registra tus materias para ver tu promedio{name_suffix}."
            )

    def navigate(self, screen_name):
        app = App.get_running_app()
<<<<<<< HEAD
        app.go_screen(screen_name)

    def on_kv_post(self, base_widget):
        super().on_kv_post(base_widget)
        btn = Button(
            text="\ue0b7",
            font_name="MaterialIcons",
            font_size="26sp",
            size_hint=(None, None),
            size=("54dp", "54dp"),
            pos_hint={"right": 0.94, "y": 0.11},
            background_normal="",
            background_color=(0, 0, 0, 0),
            color=(0.063, 0.094, 0.153, 1),
        )
        with btn.canvas.before:
            Color(0.337, 0.537, 0.910, 1)
            rect = RoundedRectangle(pos=btn.pos, size=btn.size, radius=[27])
            btn.bind(
                pos=lambda obj, val: setattr(rect, "pos", val),
                size=lambda obj, val: setattr(rect, "size", val),
            )
        btn.bind(on_release=lambda *a: self.open_bot_assistant())
        self.add_widget(btn)

    def open_bot_assistant(self):
        BotAssistantModal(on_data_updated=self.refresh_dashboard).open()
=======
        app.go_screen(screen_name)
>>>>>>> origin/jomar
