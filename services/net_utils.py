"""Utilidades de red y contexto SSL compatible con Android (python-for-android)."""

import ssl


def get_ssl_context():
    """Retorna un SSLContext usando el bundle de certifi cuando está disponible."""
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except Exception:
        return ssl.create_default_context()
