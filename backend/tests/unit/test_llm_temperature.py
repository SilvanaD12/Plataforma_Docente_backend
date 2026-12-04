"""LLM_TEMPERATURE: temperatura opcional de las llamadas de texto a Gemini (recursos y plan).

Sin definir, el cuerpo del pedido no lleva `temperature` y Gemini usa la suya, como antes. Definida, va en
`generationConfig` de los recursos y del plan. Sin red: respuestas HTTP falsas.
"""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from platform5e.infrastructure.llm.gemini_language_model import GeminiLanguageModel
from platform5e.infrastructure.llm.language_model_factory import create_generators
from platform5e.infrastructure.settings import llm_temperature
from tests.unit.test_gemini_schema_per_type import type_context

ANSWER = {"candidates": [{"content": {"parts": [{"text": '{"recursos": []}'}]}, "finishReason": "STOP"}]}
PLAN_PROMPT = SimpleNamespace(system="Arma el plan.", user="Unidad 1", schema={"type": "OBJECT"})


class Recorder:
    """Guarda el cuerpo de cada pedido y responde un JSON válido."""

    def __init__(self) -> None:
        self.bodies: list[dict[str, Any]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.bodies.append(json.loads(request.content))
        return httpx.Response(200, json=ANSWER)


def model(recorder: Recorder, temperature: float | None) -> GeminiLanguageModel:
    return GeminiLanguageModel("gemini", "clave-de-prueba", model="gemini-3.5-flash-lite",
                               client=httpx.Client(transport=httpx.MockTransport(recorder)), temperature=temperature)


def config(recorder: Recorder) -> dict[str, Any]:
    return recorder.bodies[-1]["generationConfig"]


@pytest.mark.parametrize(
    ("value", "expected"),
    [(None, None), ("", None), ("0", 0.0), ("0.7", 0.7), ("2", 2.0), ("2.5", None), ("-1", None), ("tibia", None)],
)
def test_the_setting_is_optional_and_between_0_and_2(value: str | None, expected: float | None):
    environment = {} if value is None else {"LLM_TEMPERATURE": value}
    assert llm_temperature(environment) == expected


def test_without_the_setting_no_temperature_is_sent():
    recorder = Recorder()
    gemini = model(recorder, None)
    gemini.generate(type_context("explicacion"))
    gemini.draft_plan(PLAN_PROMPT)
    assert len(recorder.bodies) == 2
    assert all("temperature" not in body["generationConfig"] for body in recorder.bodies)


def test_with_the_setting_the_temperature_is_sent_for_resources_and_plans():
    recorder = Recorder()
    gemini = model(recorder, 0.0)
    gemini.generate(type_context("explicacion"))
    assert config(recorder)["temperature"] == 0.0
    gemini.draft_plan(PLAN_PROMPT)
    assert config(recorder)["temperature"] == 0.0


def test_the_factory_reads_the_setting():
    base = {"LLM_PROVIDER": "gemini", "LLM_API_KEY": "k"}
    assert create_generators({**base, "LLM_TEMPERATURE": "0"})[0].temperature == 0.0
    assert create_generators(base)[0].temperature is None
