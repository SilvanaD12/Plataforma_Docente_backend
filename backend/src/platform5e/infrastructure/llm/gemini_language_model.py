"""
Generador de recursos pedagógicos con modelos LLM vía HTTP (HU-018).
Soporta proveedores: Gemini, Anthropic y OpenAI (o compatibles como Groq/OpenRouter).
"""

from __future__ import annotations

import logging
import re
import time
from copy import deepcopy
from typing import Any

import httpx

from platform5e.application.ports.outbound.language_model_port import ResourceGeneratorPort
from platform5e.application.services.generation.prompt_drafting import (
    build_prompt_instructions,
    parse_json_response,
)
from platform5e.application.services.provider_errors import redact_secrets
from platform5e.infrastructure.llm.call_deadline import (
    DEFAULT_CALL_DEADLINE_SECONDS,
    CallDeadlineExceeded,
    post_with_deadline,
    seconds_label,
)

DEFAULT_MODELS: dict[str, str] = {
    "gemini": "gemini-3.5-flash-lite",  # 3.8-flash: 503, 429 y ReadTimeout en el plan gratuito (piloto GEN-P4, 17/12/2026); 2.5-flash: 404
    "anthropic": "claude-sonnet-5-5",
    "openai": "gpt-5.4-mini",
}
PROVIDER_DISPLAY_NAMES: dict[str, str] = {
    "gemini": "Gemini",
    "anthropic": "Anthropic",
    "openai": "OpenAI",
}
DEFAULT_BASE_URLS: dict[str, str] = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta",
    "anthropic": "https://api.anthropic.com",
    "openai": "https://api.openai.com/v1",
}
RETRY_PROMPT_SUFFIX: str = (
    "\n\nTu respuesta anterior no era JSON válido. Responde solo con el objeto JSON pedido."
)
# Caracteres del comienzo y del final de una respuesta inválida que se guardan en el registro.
INVALID_TEXT_PREVIEW_CHARS: int = 300
ATTEMPTS: int = 2

logger = logging.getLogger("platform5e.llm")

_STRING_TYPE: dict[str, str] = {"type": "STRING"}
_TAGS_ARRAY_TYPE: dict[str, Any] = {"type": "ARRAY", "items": _STRING_TYPE}

def _object_list(*fields: str, flags: tuple[str, ...] = ()) -> dict[str, Any]:
    properties: dict[str, Any] = {name: _STRING_TYPE for name in fields}
    properties.update({name: {"type": "BOOLEAN"} for name in flags})
    return {"type": "ARRAY", "items": {"type": "OBJECT", "properties": properties}}


# Contenido estructurado de los recursos visuales, de audio e interactivos (todos los campos son opcionales).
_STRUCTURE_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "guion": _STRING_TYPE,
        "descripcion_imagen": _STRING_TYPE,
        "texto_alternativo": _STRING_TYPE,
        "leyenda": _STRING_TYPE,
        "central": _STRING_TYPE,
        "nodos": _object_list("etiqueta", "detalle"),
        "puntos": _object_list("titulo", "texto"),
        "pasos": _object_list("titulo", "texto"),
        "pasos_guiados": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "titulo": _STRING_TYPE,
                    "consigna": _STRING_TYPE,
                    "pregunta": _STRING_TYPE,
                    "fragmentos": _TAGS_ARRAY_TYPE,
                },
            },
        },
        "predicciones": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "pregunta": _STRING_TYPE,
                    "correcta": _STRING_TYPE,
                    "otra": _STRING_TYPE,
                    "extra": _STRING_TYPE,
                    "revelacion": _STRING_TYPE,
                    "fragmentos": _TAGS_ARRAY_TYPE,
                },
            },
        },
        "materiales": _TAGS_ARRAY_TYPE,
        "minutos_estimados": {"type": "INTEGER"},
        "espacio": _STRING_TYPE,
        "situacion": _STRING_TYPE,
        "consigna": _STRING_TYPE,
        "criterios": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "criterio": _STRING_TYPE,
                    "fragmentos": _TAGS_ARRAY_TYPE,
                },
            },
        },
        "pares": _object_list("termino", "definicion"),
        "secuencia": _TAGS_ARRAY_TYPE,
        "afirmaciones": _object_list("texto", "retroalimentacion", flags=("verdadera",)),
        "espacios": _object_list("oracion", "respuesta"),
    },
}

# Esquema estructurado para Gemini
GEMINI_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "recursos": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "titulo": _STRING_TYPE,
                    "contenido": _STRING_TYPE,
                    "citas": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "afirmacion": _STRING_TYPE,
                                "fragmentos": _TAGS_ARRAY_TYPE,
                            },
                            "required": ["afirmacion", "fragmentos"],
                        },
                    },
                    "alternativas": {
                        "type": "ARRAY",
                        "items": {
                            "type": "OBJECT",
                            "properties": {
                                "texto": _STRING_TYPE,
                                "correcta": {"type": "BOOLEAN"},
                                "retroalimentacion": _STRING_TYPE,
                                "fragmentos": _TAGS_ARRAY_TYPE,
                            },
                            "required": ["texto", "correcta", "retroalimentacion", "fragmentos"],
                        },
                    },
                    "estructura": _STRUCTURE_SCHEMA,
                },
                "required": ["titulo", "contenido", "citas", "alternativas"],
            },
        }
    },
    "required": ["recursos"],
}


# Esquema propio de la actividad kinestésica (T073). Con el esquema compartido, todos los campos de «estructura» son
# opcionales y gemini-3.5-flash-lite los devolvía vacíos: la actividad se rechazaba sin pasos, tiempo ni espacio. Aquí
# son obligatorios y con límites. `minItems` y `maxItems` van como texto: así los documenta el esquema de Gemini (int64).
# Los demás tipos siguen con GEMINI_RESPONSE_SCHEMA sin cambios.
_KINESTHETIC_STRUCTURE_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "pasos_guiados": {
            "type": "ARRAY",
            "minItems": "3",
            "maxItems": "5",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "titulo": _STRING_TYPE,
                    "consigna": _STRING_TYPE,
                    "pregunta": _STRING_TYPE,  # opcional: la pregunta de cierre del paso
                    "fragmentos": {**_TAGS_ARRAY_TYPE, "maxItems": "3"},
                },
                "required": ["titulo", "consigna", "fragmentos"],
            },
        },
        "minutos_estimados": {"type": "INTEGER"},
        "espacio": _STRING_TYPE,
        "materiales": {**_TAGS_ARRAY_TYPE, "maxItems": "8"},
    },
    "required": ["pasos_guiados", "minutos_estimados", "espacio", "materiales"],
}


# Ítem de opción múltiple (T027 (a), spec 006). Con el esquema compartido, las alternativas no declaraban
# `error_conceptual`: Gemini solo devuelve los campos declarados, así que ningún distractor traía su error conceptual y
# `_validate_alternatives` los descartaba todos (rechazo «structure», con plan y sin plan, en la medición de P4). Aquí
# cada alternativa exige texto, correcta, retroalimentación, error conceptual y fragmentos, y su número es el pedido.
_MCQ_OPTION_SCHEMA: dict[str, Any] = {
    "type": "OBJECT",
    "properties": {
        "texto": _STRING_TYPE,
        "correcta": {"type": "BOOLEAN"},
        "retroalimentacion": _STRING_TYPE,
        # En la clave correcta no se usa; se pide igual porque el esquema no distingue la correcta de los distractores.
        "error_conceptual": _STRING_TYPE,
        "fragmentos": _TAGS_ARRAY_TYPE,
    },
    "required": ["texto", "correcta", "retroalimentacion", "error_conceptual", "fragmentos"],
}
MCQ_TYPE: str = "item_opcion_multiple"


def _limit_resources(schema: dict[str, Any], quantity: int | None) -> None:
    if isinstance(quantity, int) and not isinstance(quantity, bool) and quantity > 0:
        schema["properties"]["recursos"]["maxItems"] = str(quantity)


def response_schema(
    resource_type: str | None, quantity: int | None = None, option_count: int | None = None
) -> dict[str, Any]:
    """Esquema de respuesta de Gemini para el tipo pedido. La actividad kinestésica y el ítem de opción múltiple tienen
    uno propio, que limita «recursos» a la cantidad pedida; los demás tipos reciben GEMINI_RESPONSE_SCHEMA tal cual."""
    if resource_type == MCQ_TYPE:
        schema = deepcopy(GEMINI_RESPONSE_SCHEMA)
        _limit_resources(schema, quantity)
        options = schema["properties"]["recursos"]["items"]["properties"]["alternativas"]
        options["items"] = deepcopy(_MCQ_OPTION_SCHEMA)
        if isinstance(option_count, int) and not isinstance(option_count, bool) and option_count > 1:
            options["minItems"] = options["maxItems"] = str(option_count)
        return schema
    if resource_type != "actividad_kinestesica":
        return GEMINI_RESPONSE_SCHEMA
    schema = deepcopy(GEMINI_RESPONSE_SCHEMA)
    resources = schema["properties"]["recursos"]
    if isinstance(quantity, int) and not isinstance(quantity, bool) and quantity > 0:
        resources["maxItems"] = str(quantity)
    item = resources["items"]
    item["properties"]["estructura"] = deepcopy(_KINESTHETIC_STRUCTURE_SCHEMA)
    item["required"] = [*item["required"], "estructura"]
    return schema


class AIProviderError(Exception):
    """Excepción para errores de conectividad, cuota o respuestas inválidas del proveedor de IA.

    El mensaje (para el registro) puede traer el texto del proveedor, con las claves ocultas. `public_reason` es lo
    único que se guarda o se devuelve al docente: nunca lleva el texto del proveedor (revisión del PR #43). Si quien
    lanza el error no lo indica, es genérico."""

    def __init__(self, message: str, status_code: int | None = None, public_reason: str | None = None) -> None:
        super().__init__(redact_secrets(message))
        self.status_code = status_code
        generic = f"el proveedor respondió {status_code}" if status_code else "el proveedor no respondió"
        self.public_reason = redact_secrets(public_reason or generic)


class InvalidModelResponse(ValueError):
    """El texto del modelo no es JSON válido. El mensaje solo trae el diagnóstico (finishReason, tokens y caracteres),
    así que también es el motivo público."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.public_reason = message


def _grouped(number: int) -> str:
    """65536 -> «65 536»."""
    return f"{number:,}".replace(",", " ")


def response_details(text: str, finish_reason: str | None, output_tokens: int | None) -> str:
    """Diagnóstico corto de una respuesta: por qué terminó, cuántos tokens y cuántos caracteres tiene."""
    parts = [f"finishReason {finish_reason}"] if finish_reason else []
    if isinstance(output_tokens, int) and not isinstance(output_tokens, bool):
        parts.append(f"{_grouped(output_tokens)} tokens")
    parts.append(f"{_grouped(len(text))} caracteres")
    return ", ".join(parts)


class GeminiLanguageModel(ResourceGeneratorPort):
    """Adaptador de infraestructura que implementa la generación con modelos de lenguaje por API REST."""

    uses_ai: bool = True

    def __init__(
        self,
        provider: str,
        api_key: str,
        model: str | None = None,
        base_url: str | None = None,
        timeout: float = 60.0,
        client: httpx.Client | None = None,
        call_deadline_seconds: float = DEFAULT_CALL_DEADLINE_SECONDS,
        temperature: float | None = None,
    ) -> None:
        if provider not in DEFAULT_MODELS:
            raise ValueError(
                f"Proveedor de IA desconocido: {provider}. Usa gemini, anthropic u openai."
            )
        self.provider = provider
        self.model = model or DEFAULT_MODELS[provider]
        self._api_key = api_key
        self._base_url = (base_url or DEFAULT_BASE_URLS[provider]).rstrip("/")
        self._client = client or httpx.Client(timeout=timeout)
        # QA-06: tiempo límite total de cada generate(), con el reintento por JSON inválido y el de esquema incluidos.
        self.call_deadline_seconds = call_deadline_seconds
        # LLM_TEMPERATURE: solo se envía si está definida; si no, Gemini usa su temperatura por defecto.
        self.temperature = temperature
        self._enforce_schema = provider == "gemini"
        self.description = f"{PROVIDER_DISPLAY_NAMES[provider]} · {self.model}"

    def generate(self, context: dict[str, Any]) -> dict[str, Any]:
        """Envía el contexto estructurado y extrae el JSON validado."""
        system_instruction, user_prompt = build_prompt_instructions(context)
        request = context.get("solicitud") or {}
        schema = response_schema(request.get("tipo"), request.get("cantidad"), request.get("alternativas"))
        deadline = time.monotonic() + self.call_deadline_seconds
        try:
            parsed_data = self._complete_json(system_instruction, user_prompt, schema, attempt=1, deadline=deadline)
        except ValueError:
            # Si también falla el reintento, su error (con su diagnóstico) es el que se informa. Usa el mismo límite.
            parsed_data = self._complete_json(
                system_instruction, user_prompt + RETRY_PROMPT_SUFFIX, schema, attempt=2, deadline=deadline
            )

        return parsed_data if isinstance(parsed_data, dict) else {"recursos": parsed_data}

    def draft_plan(self, prompt: Any) -> Any:
        """GEN-P1 (`PlanDrafterPort`): el plan en una sola llamada, con su esquema de respuesta y el mismo tiempo límite
        total de QA-06 (el reintento por JSON inválido comparte el plazo)."""
        deadline = time.monotonic() + self.call_deadline_seconds
        try:
            return self._complete_json(prompt.system, prompt.user, prompt.schema, attempt=1, deadline=deadline)
        except ValueError:
            return self._complete_json(
                prompt.system, prompt.user + RETRY_PROMPT_SUFFIX, prompt.schema, attempt=2, deadline=deadline
            )

    def _complete_json(
        self, system_instruction: str, user_prompt: str, schema: dict[str, Any], attempt: int,
        deadline: float | None = None,
    ) -> Any:
        """Pide la respuesta y la lee como JSON. Si no lo es, el error dice por qué terminó la respuesta y cuánto
        medía (un JSON cortado por el límite de tokens termina con finishReason MAX_TOKENS), y el registro guarda su
        comienzo y su final. Nunca se registran la clave ni el prompt."""
        raw_text, finish_reason, output_tokens = self._complete(system_instruction, user_prompt, schema, deadline)
        try:
            return parse_json_response(raw_text)
        except ValueError as exc:
            details = response_details(raw_text, finish_reason, output_tokens)
            logger.warning(
                "%s: respuesta que no es JSON válido (intento %d de %d; %s). Comienzo: %r · Final: %r",
                self.description,
                attempt,
                ATTEMPTS,
                details,
                redact_secrets(raw_text[:INVALID_TEXT_PREVIEW_CHARS]),
                redact_secrets(raw_text[-INVALID_TEXT_PREVIEW_CHARS:]),
            )
            raise InvalidModelResponse(f"{str(exc).rstrip('.')} ({details}).") from exc

    def _complete(
        self, system_instruction: str, user_prompt: str, schema: dict[str, Any] | None = None,
        deadline: float | None = None,
    ) -> tuple[str, str | None, int | None]:
        """Invoca el endpoint del proveedor. Devuelve el texto y, si el proveedor los informa (Gemini), por qué terminó
        la respuesta (finishReason) y cuántos tokens tiene; si no, None."""
        if self.provider == "gemini":
            generation_config: dict[str, Any] = {"responseMimeType": "application/json"}
            if self._enforce_schema:
                generation_config["responseSchema"] = schema or GEMINI_RESPONSE_SCHEMA
            if self.temperature is not None:
                generation_config["temperature"] = self.temperature

            try:
                response_data = self._post_request(
                    f"{self._base_url}/models/{self.model}:generateContent",
                    {"x-goog-api-key": self._api_key},
                    {
                        "systemInstruction": {"parts": [{"text": system_instruction}]},
                        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                        "generationConfig": generation_config,
                    },
                    deadline,
                )
            except AIProviderError as exc:
                if exc.status_code != 400 or not self._enforce_schema:
                    raise
                self._enforce_schema = False  # El modelo rechazó el esquema: reintento en JSON libre
                return self._complete(system_instruction, user_prompt, schema, deadline)

            candidates = response_data.get("candidates") or []
            if not candidates:
                block_reason = (response_data.get("promptFeedback") or {}).get(
                    "blockReason", "sin candidatos"
                )
                # blockReason es un valor fijo de Gemini (SAFETY, OTHER…); si no lo parece, no se muestra.
                shown = f" ({block_reason})" if re.fullmatch(r"[A-Z_]{1,40}", str(block_reason)) else ""
                raise AIProviderError(
                    f"Gemini no devolvió texto ({block_reason}).", public_reason=f"Gemini no devolvió texto{shown}."
                )
            parts = (candidates[0].get("content") or {}).get("parts") or []
            text = "".join(part.get("text", "") for part in parts if not part.get("thought"))
            output_tokens = (response_data.get("usageMetadata") or {}).get("candidatesTokenCount")
            return text, candidates[0].get("finishReason"), output_tokens

        if self.provider == "anthropic":
            response_data = self._post_request(
                f"{self._base_url}/v1/messages",
                {"x-api-key": self._api_key, "anthropic-version": "2023-06-01"},
                {
                    "model": self.model,
                    "max_tokens": 8000,
                    "system": system_instruction,
                    "messages": [{"role": "user", "content": user_prompt}],
                },
                deadline,
            )
            text = "".join(
                block.get("text", "")
                for block in response_data.get("content", [])
                if block.get("type") == "text"
            )
            return text, None, None

        # openai o compatibles
        response_data = self._post_request(
            f"{self._base_url}/chat/completions",
            {"Authorization": f"Bearer {self._api_key}"},
            {
                "model": self.model,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_instruction},
                    {"role": "user", "content": user_prompt},
                ],
            },
            deadline,
        )
        return response_data["choices"][0]["message"]["content"] or "", None, None

    def _post_request(
        self, endpoint_url: str, headers: dict[str, str], payload: dict[str, Any], deadline: float | None = None
    ) -> dict[str, Any]:
        """Envía la petición HTTP post con manejo de excepciones y errores de tasa límite. Sin `deadline`, el límite
        empieza ahora (QA-06)."""
        if deadline is None:
            deadline = time.monotonic() + self.call_deadline_seconds
        try:
            response = post_with_deadline(
                self._client, endpoint_url, deadline, {"Content-Type": "application/json", **headers}, payload
            )
        except CallDeadlineExceeded as exc:
            provider_name = PROVIDER_DISPLAY_NAMES[self.provider]
            reason = f"{provider_name} no respondió en {seconds_label(self.call_deadline_seconds)} s"
            raise AIProviderError(f"{reason} (tiempo límite por llamada).", public_reason=reason) from exc
        except httpx.HTTPError as exc:
            provider_name = PROVIDER_DISPLAY_NAMES[self.provider]
            message = f"sin conexión con {provider_name}: {exc.__class__.__name__}"
            raise AIProviderError(message, public_reason=message) from exc

        if response.status_code >= 400:
            provider_name = PROVIDER_DISPLAY_NAMES[self.provider]
            try:
                error_detail = response.json().get("error", {})
                detail_msg = (
                    error_detail.get("message", "")
                    if isinstance(error_detail, dict)
                    else str(error_detail)
                )
            except ValueError:
                detail_msg = response.text[:200]

            if response.status_code == 429:
                message = f"límite de uso de {provider_name} alcanzado (429). Espera un minuto."
                raise AIProviderError(message, 429, public_reason=message)
            # El texto del proveedor va solo al registro: puede traer la clave o datos del proyecto.
            raise AIProviderError(
                f"{provider_name} respondió {response.status_code}: {detail_msg[:200]}",
                response.status_code,
                public_reason=f"{provider_name} respondió {response.status_code}",
            )

        return response.json()