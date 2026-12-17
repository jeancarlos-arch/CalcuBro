"""Utilidades de archivos, galería y lectura de content:// URIs en Android."""

import os
import shutil


def copy_image_to_local(source_uri_or_path, dest_path):
    """Copia una imagen local o content:// URI de Android a dest_path y retorna dest_path o None."""
    if not source_uri_or_path:
        return None

    try:
        os.makedirs(os.path.dirname(os.path.abspath(dest_path)), exist_ok=True)
    except Exception as exc:
        print(f"[android_media] Error creando carpeta destino: {exc}")
        return None

    src = str(source_uri_or_path)

    if src.startswith('content://'):
        try:
            from jnius import autoclass
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Uri = autoclass('android.net.Uri')
            BuildVersion = autoclass('android.os.Build$VERSION')
            resolver = PythonActivity.mActivity.getContentResolver()
            in_stream = resolver.openInputStream(Uri.parse(src))
            if in_stream is None:
                return None

            try:
                if BuildVersion.SDK_INT >= 26:
                    Files = autoclass('java.nio.file.Files')
                    Paths = autoclass('java.nio.file.Paths')
                    StandardCopyOption = autoclass('java.nio.file.StandardCopyOption')
                    JavaString = autoclass('java.lang.String')
                    Files.copy(
                        in_stream,
                        Paths.get(JavaString(dest_path)),
                        StandardCopyOption.REPLACE_EXISTING,
                    )
                else:
                    BitmapFactory = autoclass('android.graphics.BitmapFactory')
                    CompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')
                    FileOutputStream = autoclass('java.io.FileOutputStream')
                    JavaString = autoclass('java.lang.String')
                    bmp = BitmapFactory.decodeStream(in_stream)
                    if bmp is None:
                        return None
                    out_s = FileOutputStream(JavaString(dest_path))
                    bmp.compress(CompressFormat.JPEG, 92, out_s)
                    out_s.flush()
                    out_s.close()
            finally:
                try:
                    in_stream.close()
                except Exception:
                    pass

            return dest_path if os.path.exists(dest_path) and os.path.getsize(dest_path) > 0 else None
        except Exception as exc:
            print(f"[android_media] Error leyendo content URI: {exc}")
            return None

    try:
        if os.path.exists(src):
            if os.path.abspath(src) != os.path.abspath(dest_path):
                shutil.copy2(src, dest_path)
            return dest_path
    except Exception as exc:
        print(f"[android_media] Error copiando archivo local: {exc}")
        return None

    return None


def launch_android_gallery(on_uri_selected, request_code=9103):
    """Abre el selector nativo de Android (ACTION_OPEN_DOCUMENT) que da acceso content:// sin permiso de storage."""
    from kivy.clock import Clock
    from jnius import autoclass
    from android import activity  # pyright: ignore[reportMissingImports]

    PythonActivity = autoclass('org.kivy.android.PythonActivity')
    Intent = autoclass('android.content.Intent')
    Activity = autoclass('android.app.Activity')
    JavaString = autoclass('java.lang.String')

    def _on_result(req_code, res_code, intent_data):
        if req_code != request_code:
            return
        try:
            activity.unbind(on_activity_result=_on_result)
        except Exception:
            pass
        if res_code == Activity.RESULT_OK and intent_data is not None:
            uri = intent_data.getData()
            if uri is not None:
                uri_str = uri.toString()
                Clock.schedule_once(lambda dt: on_uri_selected(uri_str), 0)

    activity.bind(on_activity_result=_on_result)
    intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
    intent.addCategory(Intent.CATEGORY_OPENABLE)
    intent.setType(JavaString('image/*'))
    intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
    PythonActivity.mActivity.startActivityForResult(intent, request_code)
