# Benchmark de lectura del historial — 2026-12-30

## Método

- **Navegador:** Microsoft Edge, lanzado por Playwright para Python en el host Windows.
- **Origen:** servidor local aislado; Service Worker bloqueado; una base IndexedDB limpia por runtime.
- **Carga:** 10 000 sesiones, 10 000 filas de actividad y 1 000 snapshots archivados; se solicitó `getHistory(50)`.
- **Comparación:** `progress-store.js` del commit `edf15566c5c2015b15a7f0c6566fe8b24631cd23` frente al runtime actual con IndexedDB v5.
- **Repeticiones:** cuatro mediciones consecutivas por runtime. Se informa la mediana; no se estima P95 con esta muestra.
- **Reproducción:** `python scripts/benchmark_history_queries.py --base-ref edf15566c5c2015b15a7f0c6566fe8b24631cd23 --sessions 10000 --activity 10000 --archives 1000 --iterations 4`.

## Resultados

| Runtime | Medidas (ms) | Mediana | Filas devueltas |
|---|---:|---:|---:|
| Base, lectura completa de colecciones | 652.5, 491.2, 455.1, 456.8 | 474.0 ms | 50 |
| IndexedDB v5, cursor de clave invertida con límite | 3.5, 3.3, 3.0, 2.9 | 3.15 ms | 50 |

Reducción observada de mediana: **99.34 %**. El benchmark evalúa una consulta de historial y su materialización en este host; no es una medida directa de CPU, memoria máxima ni consumo físico de batería.

## Validación de integridad asociada

- `python -m unittest -q tests.test_progress_store_runtime tests.test_progress_store`: 38 pruebas aprobadas.
- `python scripts/e2e_progress_store_browser.py`: `E2E_IDB_UPGRADE_OK`; upgrade real v4→v5, índice y backfill, preservación de datos/store desconocido, migración legacy y restauración tras recarga.
- No se usaron datos personales ni fixtures persistentes de usuario.

## Límites

Los datos son sintéticos y el navegador corre en escritorio. El costo inicial de upgrade v4→v5 crece linealmente con el número de sesiones mientras se rellena el índice. Falta medir el tiempo de actualización en una PWA instalada y el comportamiento físico en Realme GT 6; no se infiere ahorro de batería de esta prueba.
