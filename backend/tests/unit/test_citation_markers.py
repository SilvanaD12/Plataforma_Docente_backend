"""Marcadores internos de cita: no llegan al estudiante en ningún formato de exportación (observación 3)."""
import io
import zipfile

import pytest

from platform5e.infrastructure.exporters.citation_markers import (
    strip_citation_markers,
    strip_citation_markers_deep,
)
from platform5e.infrastructure.exporters.moodle_xml_exporter import MoodleXmlExporter
from platform5e.infrastructure.exporters.scorm_package_exporter import (
    ScormPackageExporter,
)
from platform5e.infrastructure.exporters.unit_document_exporter import (
    UnitDocumentExporter,
)

COURSE = {"code": "RED-150", "name": "Redes", "term": "2026-II"}
UNIT = {"number": 1, "title": "Capa de transporte", "outcomes": []}

# Texto tal como salió en la exportación de producción del 18/12/2026 (PR #121, red-150-unidad-1-moodle.xml).
PRODUCTION_FEEDBACK = (
    "Incorrecto. IP es un protocolo de la capa de internet no orientado a conexión, y el saludo de tres vías "
    "es un mecanismo propio de TCP en la capa de transporte [F1, F3, F5]."
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (PRODUCTION_FEEDBACK, PRODUCTION_FEEDBACK.replace(" [F1, F3, F5]", "")),
        ("Según [F1], UDP no confirma.", "Según, UDP no confirma."),
        ("UDP no confirma (F2).", "UDP no confirma."),
        ("F1: UDP no confirma.", "UDP no confirma."),
        ("UDP no confirma [F1;F2].", "UDP no confirma."),
        ("UDP no confirma [F1 y F2].", "UDP no confirma."),
        ("UDP no confirma [f1, f2].", "UDP no confirma."),
        ("UDP no confirma (F1, F2, F6).", "UDP no confirma."),
    ],
)
def test_strips_single_and_listed_markers(raw, expected):
    assert strip_citation_markers(raw) == expected


def test_keeps_a_bare_f1_that_is_not_a_citation():
    assert strip_citation_markers("La generación F1 y la F2 de Mendel.") == "La generación F1 y la F2 de Mendel."


def test_deep_cleanup_only_touches_texts_with_markers():
    data = {"statements": [{"feedback": "No confirma [F1, F2].", "text": "  UDP  confirma  "}], "total": 3}
    assert strip_citation_markers_deep(data) == {
        "statements": [{"feedback": "No confirma.", "text": "  UDP  confirma  "}],
        "total": 3,
    }


ITEM = {
    "id": "r-lista", "stage": "evaluate", "type": "item_opcion_multiple", "title": "TCP o IP",
    "createdAt": "2026-12-18T00:00", "outcomeId": None,
    "body": "¿Qué protocolo usa el saludo de tres vías? [F1, F3]",
    "citations": [{"claim": "TCP usa el saludo de tres vías [F1, F3, F5].", "fragmentIds": ["f1"]}],
    "evidence": [{"id": "f1", "text": "TCP establece la conexión con tres mensajes.", "documentName": "tcp.pdf", "location": "p. 1"}],
    "options": [
        {"id": "a", "text": "TCP", "isCorrect": True, "feedback": "Correcto [F1, F3].", "decision": "pendiente"},
        {"id": "b", "text": "IP", "isCorrect": False, "feedback": PRODUCTION_FEEDBACK, "decision": "aceptado"},
        {"id": "c", "text": "UDP", "isCorrect": False, "feedback": "No usa conexión (F2, F6).", "decision": "aceptado"},
    ],
}
TRUE_FALSE = {
    "id": "r-vf", "stage": "evaluate", "type": "verdadero_falso", "title": "Verdadero o falso",
    "createdAt": "2026-12-18T00:01", "body": "", "options": None, "evidence": [], "citations": [],
    "structure": {"statements": [{"text": "UDP confirma la entrega [F2].", "isTrue": False,
                                  "feedback": "UDP no confirma [F1, F2]."}]},
}


def _has_marker(text: str) -> bool:
    return "[F" in text or "(F" in text


def test_moodle_xml_has_no_listed_markers():
    content = MoodleXmlExporter().export([ITEM, TRUE_FALSE], COURSE, UNIT).content.decode()
    assert not _has_marker(content)
    assert "es un mecanismo propio de TCP en la capa de transporte." in content


def test_scorm_package_has_no_markers_in_any_page():
    content = ScormPackageExporter().export([ITEM, TRUE_FALSE], COURSE, UNIT).content
    archive = zipfile.ZipFile(io.BytesIO(content))
    pages = [archive.read(name).decode() for name in archive.namelist() if name.startswith("sco/")]
    assert pages and not any(_has_marker(page) for page in pages)


def test_unit_document_has_no_markers():
    content = UnitDocumentExporter().export([ITEM, TRUE_FALSE], COURSE, UNIT).content.decode()
    assert not _has_marker(content)
