"""Utilidades para leer y copiar imágenes desde rutas locales o content:// URIs en Android."""

import os
import shutil


def copy_image_to_local(source_uri_or_path, dest_path):
    """Copia una imagen local o content:// URI de Android a dest_path y retorna dest_path o None."""
    if not source_uri_or_path:
        return None

    os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
    src = str(source_uri_or_path)

    if os.path.exists(src):
        if os.path.abspath(src) != os.path.abspath(dest_path):
            shutil.copy2(src, dest_path)
        return dest_path

    if src.startswith('content://'):
        try:
            from jnius import autoclass
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Uri = autoclass('android.net.Uri')
            resolver = PythonActivity.mActivity.getContentResolver()
            in_stream = resolver.openInputStream(Uri.parse(src))
            if in_stream is None:
                return None
            buf = bytearray(8192)
            with open(dest_path, 'wb') as out_f:
                while True:
                    read_len = in_stream.read(buf)
                    if read_len <= 0:
                        break
                    out_f.write(bytes(buf[:read_len]))
            in_stream.close()
            return dest_path if os.path.exists(dest_path) else None
        except Exception as exc:
            print(f"[android_media] Error leyendo content URI: {exc}")
            return None

    return None
