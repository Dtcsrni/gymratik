# Checkpoint de reconstrucción

Rama `codex/gymratik-reconstruccion`, worktree `C:/Users/evega/Documents/ChatGPT/Gymratik-Reconstruccion`. El HEAD versionado anterior a este incremento es `d9bab2607914d4cf3c6e8f5024df6f66b412a413`; este checkout es paralelo y no modifica el checkout principal.

## Alcance implementado

- Portada pública e instalación separadas del registro privado. La PWA instalada conserva el origen y el almacenamiento IndexedDB v8.
- Cinco destinos Hoy, Plan, Entrenar, Progreso y Perfil; Entrenar abre o continúa el flujo recomendado. La guía comparte estado de sesión, serie actual, progreso, máquina ocupada y navegación a pendientes.
- Progreso con historial, filtros, gráfica SVG accesible, colección y navegación móvil.
- Proyección retroactiva desde sesiones deduplicadas, con reglas de XP, 100 niveles y prestigio, insignias, misiones y recompensas directas. Las misiones temporales informan el periodo actual, mejor evidencia y renovación. Ajustes cosméticos se guardan en IndexedDB.
- Compilador de catálogo validado para 400 IDs, categorías, metas, premios únicos, nueve misiones temporales, colores y 20 metadatos de evolución. CI de documentación también ejecuta las pruebas Python del generador y la proyección Node con Node `24.18.0`.
- Generador PWA trata `.mjs` y su propio `.py` como texto canónico para que tamaños y huellas coincidan con finales LF en Windows y Linux.

## Evidencia ejecutada en este checkout

- `python -m unittest -q tests.test_reconstruction_catalog tests.test_service_worker tests.test_homepage`: 103 pruebas, OK.
- `node --test reconstruction/tests/progress.test.mjs`: 6/6, OK. Incluye deduplicación, restauración, corrección retroactiva, periodos locales, prestigio, metas y vista de historial superior a 50 sesiones.
- `node --check reconstruction/src/ui/rewards.mjs`, `node --check reconstruction/src/domain/progress.mjs` y `python -m py_compile reconstruction/tools/catalog.py scripts/build_pwa_service_worker.py`: OK.
- Dos ejecuciones consecutivas de `python scripts/build_pwa_service_worker.py`: `PWA_SERVICE_WORKER_OK resources=258`; segunda ejecución no produjo diferencias adicionales en los artefactos generados.
- `python scripts/validate_repository.py`: `PREFLIGHT_OK`, baseline actualizado con huellas canónicas LF.
- `python scripts/validate_semver_policy.py --base-ref main`: `SEMVER_POLICY_OK`, versión 0.34.0.
- Paquete declarado: 257 recursos, 49,153,314 bytes, bajo el máximo de 50,000,000 bytes. Contrasta el manifiesto; no mide transferencia comprimida.
- Contraste WCAG calculado para los 20 colores de tema contra texto `#041813`: mínimo 7.78:1; todos superan 4.5:1. Texto blanco falla sobre los colores brillantes, por lo que se conserva tinta oscura.
- Evidencia previa del SHA `69088af` (no sustituye la candidata exacta): gate UX/UI 14/14 con Chromium 149.0.7827.55 y Playwright 1.61.0; E2E de rutinas 4/4 días, 28 ejercicios, 90 series; actualización/importación/rollback y persistencia. Estos resultados son históricos y no validan los cambios actuales.

## Pendientes bloqueantes

- Ejecutar `python scripts/ux_ui_release_suite.py` en un SHA versionado limpio que contenga todo este incremento. Debe incluir los 14 módulos obligatorios, atomicidad de proyección IndexedDB y E2E de actualización/importación/rollback; cualquier omisión, timeout o fallo mantiene el gate rojo. Corregir regresiones y repetir sobre el nuevo SHA.
- Ejecutar el E2E funcional de rutinas y los recorridos primera apertura, navegación, colección e historial en el candidato final. Los resultados anteriores son de una base anterior.
- El catálogo E001–E020 contiene metadatos de nivel y pose; aún no implementa las 20 apariencias físicas por mascota, 40 combinaciones visuales, equipo anclado al cuerpo, personalidad ni variante exclusiva de prestigio. La selección actual guarda un ID, no renderiza ese sistema. T08.4 sigue pendiente y no debe presentarse como completado.
- Las recompensas se recalculan desde historial, pero la edición interactiva/corrección de una sesión histórica y la compatibilidad cosmética al abrir con un cliente antiguo requieren validación explícita. No degradar IndexedDB ni escribir sobre esquema más nuevo.
- Esperar resultados de Actions en PR #5 para la punta actualizada. El fallo `docs-validation` anterior se rastreó a la canonicalización `.mjs`; los checks del SHA viejo no cubren el fix.
- Validación física en Realme GT 6 separada y pendiente. Chromium no acredita consumo de batería, AMOLED, instalación, gestos ni fluidez física. ADB no estuvo disponible en este entorno.

No declarar la reconstrucción completa o estable hasta resolver los bloqueos de implementación y obtener los gates aplicables en el SHA candidato exacto. La evidencia física permanece identificada como posterior a publicación según QA-02.
