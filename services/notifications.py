"""Utilidades compartidas de notificaciones para StudyMate (app principal y servicio Android)."""

import datetime
import json
import os
import re

CLASS_REMINDER_LEAD_MINUTES = 30


def parse_reminder_datetime(desc_str, now=None):
    """Interpreta fecha y hora desde textos como 'Hoy · 20:00', 'Mañana · 09:30', 'Lun · 14:00' o '30/11 · 18:00'."""
    if not desc_str:
        return None
    if now is None:
        now = datetime.datetime.now()

    time_match = re.search(r'(\d{1,2}):(\d{2})', str(desc_str))
    if not time_match:
        return None
    hour, minute = int(time_match.group(1)), int(time_match.group(2))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None

    low = str(desc_str).lower()
    target_date = now.date()

    if 'mañana' in low or 'manana' in low:
        target_date = now.date() + datetime.timedelta(days=1)
    elif 'hoy' in low:
        target_date = now.date()
    else:
        date_match = re.search(r'(\d{1,2})/(\d{1,2})', low)
        if date_match:
            day, month = int(date_match.group(1)), int(date_match.group(2))
            try:
                target_date = datetime.date(now.year, month, day)
            except ValueError:
                return None
        else:
            weekdays = {
                'lun': 0, 'mar': 1, 'mié': 2, 'mie': 2,
                'jue': 3, 'vie': 4, 'sáb': 5, 'sab': 5, 'dom': 6
            }
            for token, wd in weekdays.items():
                if token in low:
                    delta = (wd - now.weekday()) % 7
                    target_date = now.date() + datetime.timedelta(days=delta)
                    break

    return datetime.datetime(target_date.year, target_date.month, target_date.day, hour, minute)


def parse_time_range(time_str):
    """Extrae (start_minutes, end_minutes) desde un texto como '08:00 – 10:00'."""
    if not time_str:
        return None
    matches = re.findall(r'(\d{1,2}):(\d{2})', str(time_str))
    if not matches:
        return None
    try:
        sh, sm = int(matches[0][0]), int(matches[0][1])
        if not (0 <= sh <= 23 and 0 <= sm <= 59):
            return None
        start_min = sh * 60 + sm
        if len(matches) >= 2:
            eh, em = int(matches[1][0]), int(matches[1][1])
            if not (0 <= eh <= 23 and 0 <= em <= 59):
                return None
            end_min = eh * 60 + em
        else:
            end_min = start_min + 60
        if end_min <= start_min:
            end_min = start_min + 60
        return (start_min, end_min)
    except Exception:
        return None


def collect_due_notifications(
    global_notifications,
    class_notifications,
    reminders,
    schedule,
    notified_keys,
    now=None,
    class_lead_minutes=CLASS_REMINDER_LEAD_MINUTES,
    include_keys=False,
    commit_keys=True,
):
    """Retorna alertas pendientes de recordatorios y clases próximas sin duplicar avisos."""
    if not global_notifications:
        return []

    now = now or datetime.datetime.now()
    alerts = []

    # 1. Revisar recordatorios programados
    for item in reminders or []:
        if not item.get('on', 0):
            continue
        target_dt = parse_reminder_datetime(item.get('d', ''), now=now)
        if target_dt is None:
            continue
        lead_min = int(item.get('m', 30))
        trigger_dt = target_dt - datetime.timedelta(minutes=lead_min)
        if trigger_dt <= now <= target_dt + datetime.timedelta(minutes=5):
            title = item.get('t', 'Actividad')
            key = ('rem', title, target_dt.strftime("%Y-%m-%d %H:%M"))
            if key not in notified_keys:
                if commit_keys:
                    notified_keys.add(key)
                rem_min = max(0, int((target_dt - now).total_seconds() // 60))
                msg = f"Recordatorio: {title} (en {rem_min} min)" if rem_min > 0 else f"Recordatorio ahora: {title}"
                alerts.append((key, "Recordatorio StudyMate", msg) if include_keys else ("Recordatorio StudyMate", msg))

    # 2. Revisar clases próximas de hoy (solo si el interruptor de clases está activo)
    if class_notifications:
        weekday = now.weekday()
        if weekday < 5 and schedule and weekday < len(schedule):
            for cls in schedule[weekday]:
                rng = parse_time_range(cls.get('h', ''))
                if not rng:
                    continue
                start_min = rng[0]
                class_dt = now.replace(hour=start_min // 60, minute=start_min % 60, second=0, microsecond=0)
                trigger_dt = class_dt - datetime.timedelta(minutes=class_lead_minutes)
                if trigger_dt <= now <= class_dt:
                    cls_name = cls.get('n', 'Clase')
                    key = ('cls', cls_name, class_dt.strftime("%Y-%m-%d %H:%M"))
                    if key not in notified_keys:
                        if commit_keys:
                            notified_keys.add(key)
                        rem_min = max(0, int((class_dt - now).total_seconds() // 60))
                        room = cls.get('a', '')
                        room_txt = f" · {room}" if room else ""
                        msg = f"Clase próxima: {cls_name} en {rem_min} min{room_txt}"
                        alerts.append((key, "Clase próxima", msg) if include_keys else ("Clase próxima", msg))

    return alerts


def _send_android_native_notification(title, message):
    """Envía notificación nativa en Android 12+ usando NotificationChannel y FLAG_IMMUTABLE."""
    try:
        from jnius import autoclass
        try:
            context = autoclass('org.kivy.android.PythonService').mService
            if context is None:
                raise AttributeError("mService is None")
        except Exception:
            context = autoclass('org.kivy.android.PythonActivity').mActivity

        app_ctx = context.getApplicationContext()
        version = autoclass('android.os.Build$VERSION')
        NotificationBuilder = autoclass('android.app.Notification$Builder')
        NotificationManager = autoclass('android.app.NotificationManager')
        PendingIntent = autoclass('android.app.PendingIntent')
        Intent = autoclass('android.content.Intent')
        JavaString = autoclass('java.lang.String')

        channel_id = 'studymate_alerts_channel'
        nm = app_ctx.getSystemService(app_ctx.NOTIFICATION_SERVICE)
        if version.SDK_INT >= 26:
            NotificationChannel = autoclass('android.app.NotificationChannel')
            channel = NotificationChannel(
                JavaString(channel_id),
                JavaString('Recordatorios y Clases'),
                NotificationManager.IMPORTANCE_HIGH,
            )
            nm.createNotificationChannel(channel)
            builder = NotificationBuilder(app_ctx, JavaString(channel_id))
        else:
            builder = NotificationBuilder(app_ctx)

        launch_intent = app_ctx.getPackageManager().getLaunchIntentForPackage(app_ctx.getPackageName())
        if launch_intent is not None:
            flags = getattr(PendingIntent, 'FLAG_UPDATE_CURRENT', 134217728)
            if version.SDK_INT >= 23:
                flags |= getattr(PendingIntent, 'FLAG_IMMUTABLE', 67108864)
            pending_intent = PendingIntent.getActivity(app_ctx, 0, launch_intent, flags)
            builder.setContentIntent(pending_intent)

        icon_id = app_ctx.getApplicationInfo().icon
        builder.setContentTitle(JavaString(str(title)))
        builder.setContentText(JavaString(str(message)))
        builder.setSmallIcon(icon_id)
        builder.setAutoCancel(True)

        notif_id = abs(hash((title, message))) % 100000 + 200
        nm.notify(notif_id, builder.build())
        return True
    except Exception as exc:
        print(f"[Notifications] Error en notificación nativa Android: {exc}")
        return False


def _is_android():
    if 'ANDROID_ARGUMENT' in os.environ or 'PYTHON_SERVICE_ARGUMENT' in os.environ:
        return True
    try:
        from kivy.utils import platform
        return platform == 'android'
    except Exception:
        return False


def send_native_notification(title, message):
    """Envía una notificación nativa usando API Android (en celular) o plyer (en escritorio)."""
    if _is_android():
        return _send_android_native_notification(title, message)

    try:
        from plyer import notification
        notification.notify(
            title=title,
            message=message,
            app_name="StudyMate",
            timeout=6,
        )
        return True
    except Exception as exc:
        print(f"[Notifications] Error en plyer: {exc}")
        return False


def request_android_notification_permission():
    """Solicita el permiso POST_NOTIFICATIONS en Android 13+ (API 33+) sin afectar escritorio."""
    try:
        from kivy.utils import platform
        if platform != 'android':
            return
        from jnius import autoclass
        version = autoclass('android.os.Build$VERSION')
        if version.SDK_INT < 33:
            return
        from android.permissions import Permission, check_permission, request_permissions
        perm = getattr(Permission, 'POST_NOTIFICATIONS', 'android.permission.POST_NOTIFICATIONS')
        if not check_permission(perm):
            request_permissions([perm])
    except Exception as exc:
        print(f"[Notifications] No se pudo solicitar permiso en Android: {exc}")


def start_android_notification_service(data_file_path):
    """Inicia el servicio en segundo plano de Buildozer/p4a cuando la app corre en Android."""
    try:
        from kivy.utils import platform
        if platform != 'android':
            return False
        from jnius import autoclass
        m_activity = autoclass('org.kivy.android.PythonActivity').mActivity
        service = autoclass('org.studymate.studymate.ServiceStudymatenotifier')
        service.start(m_activity, str(data_file_path or ''))
        return True
    except Exception as exc:
        print(f"[Notifications] No se pudo iniciar el servicio en segundo plano: {exc}")
        return False


def get_notified_log_path(data_file_path):
    """Retorna la ruta del archivo compartido de avisos enviados junto a studymate_data.json."""
    base_dir = os.path.dirname(os.path.abspath(data_file_path)) if data_file_path else os.getcwd()
    return os.path.join(base_dir, 'notified_keys.json')


def load_notified_keys(log_path, today_str=None):
    """Carga las claves de notificaciones ya enviadas hoy para evitar duplicados entre app y servicio."""
    today_str = today_str or datetime.date.today().strftime("%Y-%m-%d")
    if not log_path or not os.path.exists(log_path):
        return set()
    try:
        with open(log_path, 'r', encoding='utf-8') as f:
            payload = json.load(f)
        if payload.get('date') != today_str:
            return set()
        return {tuple(item) for item in payload.get('keys', []) if isinstance(item, list)}
    except Exception:
        return set()


def save_notified_keys(log_path, keys, today_str=None):
    """Guarda las claves de notificaciones enviadas hoy de forma compartida."""
    if not log_path:
        return
    today_str = today_str or datetime.date.today().strftime("%Y-%m-%d")
    try:
        payload = {'date': today_str, 'keys': [list(k) for k in keys]}
        with open(log_path, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False)
    except Exception:
        pass
