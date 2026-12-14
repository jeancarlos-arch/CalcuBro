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

from services.notifications import collect_due_notifications, send_native_notification


def resolve_data_file():
    """Obtiene la ruta de studymate_data.json pasada por argumento o usa la ruta por defecto."""
    arg_path = os.environ.get('PYTHON_SERVICE_ARGUMENT', '').strip()
    if arg_path:
        return arg_path
    return os.path.join(BASE_DIR, 'studymate_data.json')


def run_service_loop(poll_interval=30):
    """Bucle principal del servicio en segundo plano."""
    data_file = resolve_data_file()
    notified_keys = set()
    last_cleanup_date = datetime.date.today()

    while True:
        try:
            today = datetime.date.today()
            if today != last_cleanup_date:
                notified_keys.clear()
                last_cleanup_date = today

            if os.path.exists(data_file):
                with open(data_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                alerts = collect_due_notifications(
                    global_notifications=data.get('global_notifications', True),
                    class_notifications=data.get('class_notifications', True),
                    reminders=data.get('reminders', []),
                    schedule=data.get('schedule', [[], [], [], [], []]),
                    notified_keys=notified_keys,
                )
                for title, msg in alerts:
                    send_native_notification(title, msg)
        except Exception as exc:
            print(f"[StudyMateNotifier] Error en ciclo de servicio: {exc}")

        time.sleep(poll_interval)


if __name__ == '__main__':
    run_service_loop()
