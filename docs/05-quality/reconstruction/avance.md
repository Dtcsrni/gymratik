# Checkpoint de reconstrucción

Rama `codex/gymratik-reconstruccion`, worktree `C:/Users/evega/Documents/ChatGPT/Gymratik-Reconstruccion`, base `f2d8a4f`. Cambios aislados, sin commit ni push. No modificar checkout `main`.

## Incrementos implementados

- Portada `instalar.html`; rutas de app redirigen a instalación si no se confirma app instalada. La app instalada conserva origen, rutas canónicas y base IndexedDB v8.
- Navegación inferior Hoy, Plan, Entrenar, Progreso y Perfil; Entrenar reutiliza el CTA y recomendación de hoy. Cambia la vista sin cambiar la rutina activa.
- Guía de sesión con lista, ejercicio/serie actual, progreso de series total, estado de máquina ocupada y salto al ejercicio activo.
- Progreso combina colección y sesiones con gráfica SVG accesible de 7/30 días y filtros completas/parciales/en curso. La gráfica resume 30 días en diez bloques de tres días.
- Colección inicial de 400 registros generada desde el catálogo. XP, niveles, prestigio, misiones e insignias se proyectan desde historial deduplicado. Equipar accesorio, mascota o tema se guarda en IndexedDB mediante `TrainingProgressStore`.
- Perfil esquema 4, respaldo esquema 5. Importación sigue aceptando respaldos v3/v4 y perfiles v3/v4. `cosmeticLoadout` valida T001–T020, A001–A060 y E001–E020. Sin cambio a IndexedDB v8.
- Vistas llaman a la capa de aplicación; esta usa un adaptador pequeño para el contrato de almacenamiento. Sin dependencia de producción adicional.

## Evidencia actual

- Playwright Chromium 149.0.7827.55, contexto sintético: `reconstruction/tests/smoke.py` pasó con instalación pública, cinco pestañas, navegación, recomendación de Día 1, lista de ejercicios, guía de sesión y viewports 320×740 y 740×320. Meta viewport declara `user-scalable=no`. Sin `pageerror`.
- `reconstruction/tests/integrated.py` pasó: importa respaldo sintético compatible v4, comprueba dos sesiones e historial, gráfica a 320 px, filtro de completas, equipa Visera y verifica persistencia después de recargar.
- `node --test reconstruction/tests/progress.test.mjs`: 5/5; catálogo, umbrales, prestigio, deduplicación, corrección y periodos locales.
- `node --check` de fachada y módulos de UI/aplicación pasaron en la última corrida.
- Pendiente el resultado de `python -m unittest -q tests.test_progress_store_runtime tests.test_progress_store` (sesión 88044 al checkpoint).
- Build previo a las últimas capas: `PWA_SERVICE_WORKER_OK resources=256`; manifiesto anterior a los nuevos módulos IndexedDB/application reportó 49,146,315 bytes en recursos. Es una cifra vieja: hay que regenerar y recalcular el candidato actual.

## Bloqueos y trabajo necesario antes de declarar completo

- Falta correr y resolver la suite bloqueante exacta `python scripts/ux_ui_release_suite.py` en una candidata versionada, incluida la atomicidad de proyección y E2E de upgrade/import/rollback. El runner exige candidato comprometido y todos sus inputs versionados; este worktree sigue sucio. No afirmar gate verde.
- Falta validar todas las superficies, estados de error/offline, zoom bloqueado y orientación mediante los 14 módulos. Los dos scripts nuevos son smoke focalizado, no sustituyen esa suite.
- Falta probar compatibilidad cosmética al volver a un cliente antiguo; no se afirma. No cambiar IndexedDB a esquema inferior ni aceptar downgrade.
- Falta comparar equivalencia completa de datos de las cuatro rutinas, balance de XP y semántica de las 100 misiones; detectar y corregir incoherencias antes de cerrar catálogo.
- Falta generar el build final, comprobar 50 000 000 bytes y regenerar/verificar el baseline PWA. `validate_repository.py` no se ha vuelto a ejecutar tras estos cambios.
- Evidencia física en Realme GT 6 queda separada y pendiente; Chromium emulado no acredita batería, AMOLED, táctil ni instalación física.
