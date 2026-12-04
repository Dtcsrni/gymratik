# Evidencia SDD — frases de culturistas

**Fecha:** 2026-12-02
**Requisito:** FUN-PRO-007 · TST-PRO-007
**Alcance:** catálogo y tarjeta de frases de las cuatro rutinas canónicas.

## Cambio verificado

- Catálogo compacto de 31 entradas: 24 frases originales de Gymratik y 7 citas breves de 7 culturistas, cada una con original inglés, traducción española y fuente HTTPS.
- La categoría destacada selecciona únicamente entradas `bodybuilder` con enlace de fuente y alterna con las originales de Gymratik.
- La tarjeta distingue ambos tipos, enlaza la fuente, conserva el retrato acreditado de Arnold y muestra iniciales para autores sin retrato propio. Si el retrato de Arnold falla, permanece el fallback local de Gymratik.
- Las atribuciones, el texto fuente y las traducciones están documentados en [Atribuciones de frases y retrato](../../08-operations/third-party-notices-fitness-quotes.md).

## Validación ejecutada

| Comando | Resultado |
|---|---|
| `python scripts/build_fitness_quotes_js.py` | PASS — 31 frases, 7 culturistas, 8 autores contando Gymratik. |
| `python scripts/e2e_routine_activity_check.py --quote-only` | PASS — 320, 360, 412 y 530 px; categoría, enlace, traducción, retrato/crédito, fallback e iniciales. |
| `python scripts/e2e_routine_activity_check.py --functional-only --day 1` hasta `--day 4` | PASS — cuatro ejecuciones `E2E_ROUTINES_OK`; 7 ejercicios por día, controles de series/carga/unidades, descanso tras ejercicio, omisión/deshacer, persistencia y cierre. |
| `python -m unittest tests.routines.test_canonical_routines` | PASS — 83 pruebas. |
| `python -m unittest discover -s tests -p "test_*.py"` | PASS — 270 pruebas. |
| `python scripts/build_pwa_service_worker.py` | PASS — precache de 177 recursos. |
| `python scripts/validate_repository.py` | PASS — `VALIDATION_OK markdown=95`. |
| `python scripts/validate_canonical_routines.py` | PASS — 4 rutinas. |
| `python scripts/validate_routine_media.py` | PASS — 4 rutinas. |
| `python scripts/validate_contracts.py` | PASS — 2 esquemas y 2 ejemplos. |
| `node --check sw.js`; `git diff --check` | PASS. |
| `python -m py_compile scripts/build_fitness_quotes_js.py scripts/standardize_muscle_visuals.py scripts/e2e_routine_activity_check.py tests/routines/test_canonical_routines.py` | PASS. |

## Límites

La prueba de la tarjeta se ejecutó en Edge de escritorio con tamaños móviles sintéticos. No valida un dispositivo físico ni un despliegue público. FUN-PRO-007 sigue **Parcial** hasta completar la validación específica de la frase contextual de portada según historial.
