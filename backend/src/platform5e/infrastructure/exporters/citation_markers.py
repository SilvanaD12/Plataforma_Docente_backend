"""Limpieza de los marcadores internos de cita (F1, F2…) en el texto que sale de la plataforma.

El generador cita los fragmentos del material con marcadores como [F1], (F2), F3: o listas como
[F1, F3, F5]. Sirven dentro de la plataforma para enlazar cada afirmación con su evidencia, pero no
deben llegar al estudiante en Moodle XML, SCORM ni en el documento HTML.

Solo se quitan los marcadores entre corchetes o paréntesis y la forma «F1:» al inicio de una idea.
Un «F1» suelto (por ejemplo, la generación F1 en genética) se conserva.
"""
from __future__ import annotations

import re

_ID = r"F\d+"
_SEP = r"\s*(?:,|;|y|–|-)\s*"
_LIST = rf"{_ID}(?:{_SEP}{_ID})*"
CITATION_MARKER_RE = re.compile(
    rf"(?:\[\s*{_LIST}\s*\]|\(\s*{_LIST}\s*\)|\b{_ID}\s*:)",
    re.IGNORECASE,
)


def strip_citation_markers(text: object) -> str:
    """Devuelve el texto sin marcadores de cita y sin los espacios que dejan."""
    if not text:
        return ""
    cleaned = CITATION_MARKER_RE.sub(" ", str(text))
    cleaned = re.sub(r"\s+([.,;:!?])", r"\1", cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    return cleaned.strip()


def strip_citation_markers_deep(value: object) -> object:
    """Igual que strip_citation_markers, en cada texto de un dict o una lista (solo cambia los que tienen marcas)."""
    if isinstance(value, str):
        return strip_citation_markers(value) if CITATION_MARKER_RE.search(value) else value
    if isinstance(value, dict):
        return {key: strip_citation_markers_deep(item) for key, item in value.items()}
    if isinstance(value, list):
        return [strip_citation_markers_deep(item) for item in value]
    return value


def strip_citation_markers_paragraphs(text: object) -> str:
    """Como strip_citation_markers, pero conserva los saltos de párrafo del texto."""
    return "\n\n".join(strip_citation_markers(part) for part in re.split(r"\n{2,}", str(text or "")))
