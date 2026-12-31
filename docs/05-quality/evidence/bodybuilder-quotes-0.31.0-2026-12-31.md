# Evidencia: catálogo ampliado de citas de culturistas

- **Versión candidata:** Gymratik PWA 0.31.0.
- **Base:** `d679648d1d3bed9e3ec26fc6aea2fc21326cfbba`; el contenido de PWA quedó en `ff40efc4e20624d9bc9e0fd3893324b950badfa4` (medición posterior del candidato limpio `a4bccf524d5080fde491a8ff8be5157aa5b2da4c`).
- **Contenido generado:** 65 citas en español e inglés de ocho culturistas; todas llevan fuente HTTPS, contexto, retrato local, crédito/licencia y enlace de procedencia.
- **Cambio:** la selección amplía el catálogo de 25 a 65 entradas, elimina frases originales de Gymratik y conserva la rotación sin repetir inmediatamente.
- **Control de atribución:** se descartaron entradas de una página alojada bajo Arnold Schwarzenegger pero acreditada a Martin Rooney; su autoría no era inequívoca. El fallback offline usa una cita publicada con atribución directa a Schwarzenegger.
- **Fotos:** permanecen los ocho retratos locales; el E2E comprobó que imagen, autor, fuente y crédito cambian juntos, además del fallback cuando una imagen falla.

## Validación ejecutada

| Comando | Resultado |
|---|---|
| `python scripts/build_fitness_quotes_js.py` | `QUOTES_JS_OK quotes=65 bodybuilders=8 authors=8 bytes=35112`. |
| `python -m unittest tests.routines.test_canonical_routines.CanonicalRoutineValidationTests.test_motivation_fallback_remains_sourced_and_uses_local_portrait tests.routines.test_canonical_routines.CanonicalRoutineValidationTests.test_motivation_catalog_contains_only_sourced_bodybuilders_and_local_portraits -q` | 2 pruebas, OK. |
| `python scripts/e2e_routine_activity_check.py --quote-only` | `E2E_QUOTE_OK`; 65 citas, ocho autores, 260 verificaciones de retrato en 320, 360, 412 y 530 px. |
| `python scripts/build_pwa_service_worker.py` | `PWA_SERVICE_WORKER_OK resources=246 cache=./`. |
| `python -m py_compile scripts/build_fitness_quotes_js.py scripts/standardize_muscle_visuals.py tests/routines/test_canonical_routines.py` | OK. |
| `git diff --check` en los archivos cambiados del catálogo | OK; Git advierte normalización de CRLF a LF en `scripts/standardize_muscle_visuals.py`. |

La suite integral UX/UI, la validación de repositorio sobre el baseline final, CI y la instalación en un Realme GT 6 siguen pendientes. Esta evidencia no afirma prueba física ni publicación.
