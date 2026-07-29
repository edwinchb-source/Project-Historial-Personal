from __future__ import annotations


def api_version_admite_escritura(version: object) -> bool:
    """Acepta la API de escritura Etapa 9 y revisiones posteriores 3.0-alphaN."""
    normalized = str(version or "").strip().lower()
    prefix = "3.0-alpha"
    if not normalized.startswith(prefix):
        return False
    suffix = normalized[len(prefix):]
    if not suffix.isdigit():
        return False
    return int(suffix) >= 9
