"""Servicio en segundo plano para disparar notificaciones de StudyMate aunque la app esté cerrada."""

import datetime
import json
import os
import sys
import time

# Asegurar que la raíz del proyecto esté en sys.path al ejecutarse como servicio Buildozer/p4a
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from services.notifications import (
    collect_due_notifications,
    get_notified_log_path,
    load_notified_keys,
    save_notified_keys,
    send_native_notification,
)


def resolve_data_file():
    """Obtiene la ruta persistente de studymate_data.json compartida con la app principal."""
    arg_path = os.environ.get('PYTHON_SERVICE_ARGUMENT', '').strip()
    if arg_path:
        return arg_path

    if 'ANDROID_ARGUMENT' in os.environ or 'PYTHON_SERVICE_ARGUMENT' in os.environ:
        try:
            from jnius import autoclass
            service = autoclass('org.kivy.android.PythonService').mService
            if service:
                files_dir = service.getApplicationContext().getFilesDir().getAbsolutePath()
                return os.path.join(files_dir, 'studymate_data.json')
            activity = autoclass('org.kivy.android.PythonActivity').mActivity
            if activity:
                files_dir = activity.getFilesDir().getAbsolutePath()
                return os.path.join(files_dir, 'studymate_data.json')
        except Exception as exc:
            print(f"[StudyMateNotifier] Error resolviendo ruta Android: {exc}")

    return os.path.join(BASE_DIR, 'studymate_data.json')


def start_android_foreground_service():
    """Promueve el servicio a primer plano (foreground) en Android para evitar que el sistema lo cierre."""
    try:
        from jnius import autoclass
        service = autoclass('org.kivy.android.PythonService').mService
        if not service:
            return False

        if hasattr(service, 'setAutoRestartService'):
            service.setAutoRestartService(True)

        context = service.getApplicationContext()
        version = autoclass('android.os.Build$VERSION')
        NotificationBuilder = autoclass('android.app.Notification$Builder')
        NotificationManager = autoclass('android.app.NotificationManager')
        JavaString = autoclass('java.lang.String')

        channel_id = 'studymate_bg_channel'
        if version.SDK_INT >= 26:
            NotificationChannel = autoclass('android.app.NotificationChannel')
            nm = context.getSystemService(context.NOTIFICATION_SERVICE)
            channel = NotificationChannel(
                JavaString(channel_id),
                JavaString('StudyMate Recordatorios'),
                NotificationManager.IMPORTANCE_LOW,
            )
            nm.createNotificationChannel(channel)
            builder = NotificationBuilder(context, JavaString(channel_id))
        else:
            builder = NotificationBuilder(context)

        icon_id = context.getApplicationInfo().icon
        builder.setContentTitle(JavaString('StudyMate activo'))
        builder.setContentText(JavaString('Monitoreando tus recordatorios y clases'))
        builder.setSmallIcon(icon_id)
        builder.setOngoing(True)
        service.startForeground(101, builder.build())
        return True
    except Exception as exc:
        print(f"[StudyMateNotifier] Error startForeground: {exc}")
        return False


def run_service_loop(poll_interval=30):
    """Bucle principal del servicio en segundo plano."""
    start_android_foreground_service()
    data_file = resolve_data_file()
    log_path = get_notified_log_path(data_file)

    while True:
        try:
            today_str = datetime.date.today().strftime("%Y-%m-%d")
            notified_keys = load_notified_keys(log_path, today_str=today_str)
            before_count = len(notified_keys)

            if os.path.exists(data_file):
                with open(data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                alerts = collect_due_notifications(
                    global_notifications=data.get('global_notifications', True),
                    class_notifications=data.get('class_notifications', True),
                    reminders=data.get('reminders', []),
                    schedule=data.get('schedule', [[], [], [], [], []]),
                    notified_keys=notified_keys,
                    include_keys=True,
                    commit_keys=False,
                )
                for key, title, msg in alerts:
                    if send_native_notification(title, msg):
                        notified_keys.add(key)
                if len(notified_keys) != before_count:
                    save_notified_keys(log_path, notified_keys, today_str=today_str)
        except Exception as exc:
            print(f"[StudyMateNotifier] Error en ciclo de servicio: {exc}")

        time.sleep(poll_interval)


if __name__ == '__main__':
    run_service_loop()
