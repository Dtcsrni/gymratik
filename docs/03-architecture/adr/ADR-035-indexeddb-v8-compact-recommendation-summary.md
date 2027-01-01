# ADR-035 — Proyección compacta para recomendaciones de portada

- **Estado:** Accepted
- **Fecha:** 2026-12-31
- **Prioridad:** P1, rendimiento y consumo local
- **Requisitos:** FUN-PRO-002, FUN-PRO-025, NFR-PRF-002

## Contexto

La portada calcula recomendaciones con sesiones de una ventana temporal acotada. Leer `sessions` para ese cálculo también materializa los arreglos de rendimiento por serie, aunque la recomendación solo requiere fecha, rutina, fiabilidad del registro y ejercicio de cada serie. La tabla `sessions` contiene los datos detallados que necesitan historial, exportación y restauración, por lo que reducirla rompería contratos existentes.

## Decisión

IndexedDB v8 agrega `sessionAnalysisSummary`, con clave primaria `sessionId` e índices `routineId` y `startedSortAt`. Cada fila contiene los metadatos temporales y de estado requeridos, IDs de ejercicio únicos por registro válido, cantidad de series y bandera de fiabilidad. El store es derivado: se reconstruye desde `sessions` en el upgrade v7→v8, se actualiza en la misma transacción en cada captura/edición/cierre, se vacía al importar o limpiar y se excluye del formato de respaldo.

El store `sessionDashboardSummary` añade el índice `historySortAt` y los campos compactos de estado que usa la portada. La portada consulta sus 100 filas recientes por índice, pero solo lee el detalle completo de las ocho sesiones que presenta en tarjetas. El historial de registros sigue usando `sessions` con su propio contrato.

`sessions` permanece como fuente de verdad. La portada consulta la proyección por su índice y solo la API interna de historial obtiene el detalle completo. Si una fila derivada no es fiable, la recomendación conserva el comportamiento conservador existente y no presenta como completo el análisis de volumen.

## Alternativas consideradas

1. **Seguir leyendo sesiones completas:** menor complejidad de esquema, pero materializa detalles que no necesita la portada.
2. **Agregar el resumen analítico a `sessionDashboardSummary`:** evita otro store, pero acopla dos consultas con requisitos y ciclos de cambio distintos.
3. **Guardar un resumen semanal ya agregado:** aún menos datos leídos, pero requiere invalidación y reconstrucción temporal más complejas al editar o importar sesiones.

Se elige una proyección compacta separada. Mantiene la semántica actual de deduplicación por sesión y el cálculo por periodo, con un incremento de almacenamiento derivado y costo de migración de una lectura/escritura por sesión existente.

## Consecuencias y validación

- Toda ruta que escriba, elimine o importe una sesión debe mantener ambas proyecciones en la misma transacción.
- La migración no cambia el esquema de respaldo 4 ni elimina stores existentes.
- Las pruebas deben cubrir backfill de índices y stores v7→v8, casos de series válidas/duplicadas/malformadas, límite de 8 detalles/100 filas compactas y coherencia tras captura, importación, limpieza y restauración.
- **Implementación verificada:** `progress-store.js` usa `DB_VERSION = 8`; `tests.test_progress_store_runtime` verifica lectura conjunta de resúmenes y detalle, ventana por `startedSortAt`, importación/restauración y upgrades desde esquemas anteriores. `test_session_projections_stay_in_sync_across_capture_edit_import_and_clear` compara explícitamente las tres tablas tras cada mutación; `test_failed_write_transaction_is_retryable_without_unhandled_rejection` verifica rollback conjunto y recuperación al reintentar. La suite UX/UI estable integra el módulo `indexeddb-upgrades-import-rollback`.
- **Medición disponible:** el benchmark sintético v7→v8 de portada reporta una reducción de 95,97 % del payload combinado y 17,94 % en mediana de `getHomeSnapshot()`; esos resultados son del host y no miden heap ni batería. El detalle está en `docs/05-quality/evidence/dashboard-summary-benchmark-2026-12-30.md`.
- Cualquier mejora de tiempo o energía se debe medir; esta decisión por sí sola no demuestra ahorro de batería ni compatibilidad física con Realme GT 6.
- Validación de actualización en PWA instalada y teléfono físico sigue pendiente.
