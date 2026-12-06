# QA-11 · Verificación frase por frase de guiones de audio

Evidencia de ejecución de QA-11 ([escenario](../../../../specs/005-atributos-calidad/spec.md#qa-11-opcional--adecuación-funcional--verificación-frase-por-frase-de-guiones-de-audio), [plan](../../../../specs/005-atributos-calidad/plan.md#qa-11-opcional--verificación-frase-por-frase-de-guiones-de-audio)). Responsable: Juan. Integrado con el PR #55 del backend.

## Qué mide

Atributo ISO/IEC 25010: adecuación funcional. Esta verificación se aplica a los recursos de audio (`audio_detonante` y `podcast_resumen`):

- Cada frase sustantiva del guion (`script`) tiene que estar respaldada por los fragmentos citados en el recurso, con el mismo criterio que los demás textos.
- Si una frase no tiene respaldo, el recurso queda `insufficient` y el motivo nombra esa frase.
- Una frase respaldada solo por un fragmento que el recurso no cita no cuenta como respaldada.
- Los saludos y transiciones cortas («¡Hola!», «¡Atención!») no hacen fallar la verificación, pero un guion que solo tiene ese tipo de frases sí falla.
- Desde este cambio, la regla de verificación está en la versión 2. Los audios aprobados con la regla anterior se reverifican al leerlos: si una frase no tiene respaldo, la aprobación se retira y el recurso vuelve a «pendiente».

## Código medido

- `backend/src/platform5e/domain/review/resource_verification.py`: `_check_audio_script`.
- `backend/src/platform5e/application/services/review/legacy_verification.py`: `upgrade_resource_verification`.
- `backend/src/platform5e/domain/generation/grounding.py`: `VERIFICATION_RULE_VERSION = 2`.

## Entorno

Ver [`entorno.txt`](entorno.txt):

- Fecha: 2026-12-05 17:00:53 (hora de Lima).
- Commit: `0623a28` (`main`).
- PC local con Windows 10 Pro y Python 3.12.16 (`backend/.venv`).
- `LLM_PROVIDER=rules`, sin llamadas a Gemini. Son pruebas unitarias: no usan base de datos ni red.

## Comando

Desde `backend/`, en PowerShell:

```powershell
$env:LLM_PROVIDER = "rules"
$env:PYTHONUTF8 = "1"
.\.venv\Scripts\python.exe -m pytest -v tests/unit/test_audio_sentence_verification.py
```

## Resultados: 12 de 12 pasan

Salida completa: [`pytest-qa11.txt`](pytest-qa11.txt). Resultado: `12 passed in 0.83s`.

| Criterio | Pruebas (todas `PASSED`) |
| :--- | :--- |
| Guion con todas las frases respaldadas → vigente | `test_audio_script_with_all_sentences_supported_is_current` (`audio_detonante` y `podcast_resumen`) |
| Frase sin respaldo → `insufficient`, con el motivo que nombra la frase y el conteo de frases revisadas y respaldadas | `test_audio_script_with_unsupported_sentence_is_insufficient_with_reason` (`audio_detonante` y `podcast_resumen`) |
| Audio sin guion → `insufficient` | `test_audio_without_script_is_insufficient` |
| Saludos y transiciones cortas no hacen fallar | `test_short_intro_or_transition_sentences_do_not_cause_failure` |
| Guion solo con frases vacías o triviales → `insufficient` | `test_audio_with_only_empty_or_trivial_sentences_is_insufficient` |
| Respaldo solo en un fragmento no citado → `insufficient` | `test_audio_sentence_supported_only_by_uncited_fragment_is_insufficient` |
| Audio aprobado con la regla v1 y una frase sin respaldo → vuelve a «pendiente», con motivo «La regla de verificación cambió (v1 → v2).» | `test_reading_approved_audio_with_older_rule_version_and_unsupported_sentence_drops_to_pending` |
| Audio aprobado con la regla v1 y todo respaldado → sigue aprobado | `test_reading_approved_audio_with_older_rule_version_and_supported_sentences_stays_approved` |
| Un audio ya actualizado no se vuelve a guardar | `test_reading_already_upgraded_audio_does_not_save_again` |
| Un recurso que no es audio conserva su resultado | `test_reading_non_audio_resource_with_older_rule_version_retains_its_result` |

## Conclusión

**Cumple.** Las 12 pruebas confirman la verificación frase por frase en los dos tipos de audio, el motivo con la frase sin respaldo, la exclusión de fragmentos no citados y la reverificación de audios aprobados con la regla anterior.

**Lo que esta evidencia no cubre:** no se generó ni se revisó un audio real en producción, porque eso requiere Gemini. La comprobación se hace con guiones y fragmentos de prueba.
