# ADR-032 — Resumen transaccional de sesiones para el dashboard

**Estado:** Accepted
**Fecha:** 2026-12-30
**Requisitos:** FUN-PRO-002, FUN-PRO-003, NFR-PRF-002
**Pruebas:** `tests.test_progress_store_runtime`; `scripts/e2e_progress_store_browser.py`; `scripts/benchmark_history_queries.py`

## Contexto

La portada necesita fechas, estado y series completadas de cada sesión, pero no
el detalle de rendimiento por ejercicio. Leer el store `sessions` completo
materializa también los arrays `performance` y `warmupPerformance`. El resumen
de sesiones debe mantenerse consistente con la sesión canónica y admitir
actualizaciones, migraciones, importaciones, expiración y borrado.

## Decisión

1. IndexedDB v6 agrega `sessionDashboardSummary`, con clave primaria
   `sessionId`, índice `routineId` y solo los campos requeridos por los
   agregados de portada.
2. La actualización de esquema recorre `sessions` una vez y llena el store en
   la misma transacción de upgrade, preservando los stores desconocidos.
3. Cada escritura de sesión actualiza el registro canónico y su resumen en la
   misma transacción. Importación reemplaza ambos stores atómicamente; los
   borrados y la expiración mantienen la misma política de sincronización.
4. `getDashboard()` lee el resumen compacto junto a progreso y actividad. El
   historial, la exportación y la restauración siguen usando sesiones
   canónicas; el formato de respaldo continúa en esquema 4 compatible con v3.
5. La expiración de sesiones anteriores a la fecha local primero lee progreso
   en modo `readonly`. Si encuentra candidatas, vuelve a leer cada registro
   dentro de una transacción `readwrite`, revalida su fecha/estado y actualiza
   sesión canónica y resumen en la misma transacción. Una visita normal no abre
   escritura si no hay sesiones vencidas.

## Consecuencias

- La lectura del dashboard evita cargar el detalle de rendimiento por sesión.
- El almacenamiento local crece por una fila pequeña por sesión.
- Hay una representación derivada adicional. La atomicidad de cada transacción
  y pruebas de actualización, escritura, importación y borrado protegen su
  consistencia.
- La consulta normal para comprobar expiración no solicita modo de escritura;
  la transición a `expired` conserva validación de carrera y atomicidad del par
  sesión/resumen.
- El costo del backfill se paga una vez durante la actualización de esquema;
  debe medirse con historiales grandes en dispositivos reales antes de atribuir
  impacto de batería o latencia al usuario.

## Alternativas consideradas

- **Proyección con cursor en cada lectura:** descartada porque en la medición
  previa el dashboard fue 15.5–18 % más lento.
- **Mantener lecturas de sesiones completas:** simple, pero materializa arrays
  de rendimiento que la portada no presenta.
- **Duplicar resúmenes sin transacción compartida:** descartada por riesgo de
  divergencia tras cierres, importaciones o eliminaciones.

## Criterios de aceptación

- Upgrade desde v1, v2, v4 y v5 conserva datos previos y llena el resumen.
- Una captura escribe sesión y resumen en la misma transacción.
- Importar, expirar o borrar una rutina no deja resúmenes huérfanos ni ausentes.
- Si no hay sesiones activas de otra fecha, `getDashboard()` no abre una
  transacción `readwrite`; si hay candidata, la marca `expired` y sincroniza el
  resumen sin sobrescribir una sesión que haya cambiado concurrentemente.
- Los agregados de portada coinciden con el cálculo sobre sesiones canónicas.
- El respaldo mantiene el esquema 4 y no expone campos internos del resumen.

## Límites

Las pruebas sintéticas y de navegador no miden energía física del Realme GT 6.
El backfill de historiales extensos requiere evaluación de duración y bloqueo
en un dispositivo de referencia.

## Evidencia disponible

Un benchmark pareado pequeño en Edge midió 1 000 sesiones con 8 KiB sintéticos
de detalle, 1 000 actividades y 100 archivos: la mediana de dashboard fue
81.3 ms antes y 47.95 ms con v6, con agregados idénticos. `getHistory(50)` fue
4.6 ms y 4.9 ms respectivamente. El tamaño de fixture y las limitaciones están
registrados en `docs/05-quality/evidence/dashboard-summary-benchmark-2026-12-30.md`.

La ejecución actual de `scripts/e2e_progress_store_browser.py` pasó los upgrades
v1/v2/v4/v5→v6 y recarga. También abortó una importación reemplazante después de
encolar operaciones de escritura en IndexedDB nativa; perfil, progreso, sesión,
actividad y agregado previos permanecieron intactos, y la sesión nueva no quedó
persistida. Esta prueba valida rollback de importación en Edge de escritorio;
no sustituye restauración en PWA instalada ni prueba física.
