# ADR-031 — Lectura acotada del dashboard local

**Estado:** Superseded by ADR-032
**Fecha:** 2026-12-30
**Requisitos:** FUN-PRO-002, FUN-PRO-003, NFR-PRF-002
**Pruebas:** `tests.test_progress_store_runtime`; `scripts/benchmark_history_queries.py`

## Contexto

`getDashboard()` usaba la lectura completa de `readDatabase()`. Esta consulta
materializaba progreso, sesiones, actividad y todos los snapshots archivados,
aunque `dashboardFrom()` y `backfillActivity()` no consultan `archives`. La
portada ejecuta esta lectura al iniciar y al actualizar el avance.

## Decisión

1. `readDatabase()` acepta `includeArchives`, con `true` como comportamiento
   predeterminado para conservar la exportación completa.
2. `getDashboard()` solicita `includeArchives: false`; conserva las lecturas de
   progreso, sesiones y actividad que usan sus agregados y el backfill.
3. Se excluye el archivo semanal de la consulta del dashboard. La decisión de
   no mantener un resumen de sesiones queda reemplazada por ADR-032.

## Consecuencias

- Abrir el dashboard evita leer y deserializar snapshots que no presenta.
- La lectura de sesiones y actividad del dashboard sigue siendo lineal respecto
  de esas colecciones; esta decisión solo elimina el archivo de la consulta.
- No se cambia el esquema IndexedDB ni el formato de respaldo.
- El benchmark sintético no mide memoria máxima ni consumo físico de batería.

## Alternativas consideradas

- **Mantener `getAll()` de todos los stores:** descartada porque el dashboard no
  usa el archivo.
- **Agregar agregados persistidos:** descartada; no se justifica introducir una
  segunda representación que deba coordinarse con capturas, importaciones,
  expiración y borrado.

## Criterios de aceptación

- `getDashboard()` no invoca `getAll()` en `routineArchive`.
- `exportData()` sí incluye registros archivados.
- Los agregados del dashboard conservan sus valores con la colección de archivo
  presente.
- El benchmark compara el mismo conjunto de sesiones, actividad y snapshots
  antes y después y verifica que los agregados coincidan.

## Evidencia y límites

- En Microsoft Edge de escritorio, con 10 000 sesiones, 10 000 filas de
  actividad y 1 000 snapshots sintéticos de 8 KiB cada uno, seis pares con
  calentamiento y orden alternado observaron mediana `getDashboard()` de
  500.25 ms antes y 440.25 ms después (−11.99 %). La evidencia está en
  `docs/05-quality/evidence/history-query-benchmark-2026-12-30.md`.
- El resultado depende del host y del tamaño sintético. No representa una
  mejora garantizada en datos reales ni prueba ahorro de batería.
