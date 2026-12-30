# Benchmark de lectura del historial — 2026-12-30

## Método

- **Navegador:** Microsoft Edge, lanzado por Playwright para Python en el host Windows.
- **Origen:** servidor local aislado; Service Worker bloqueado; una base IndexedDB limpia por runtime.
- **Carga:** 10 000 sesiones, 10 000 filas de actividad y 1 000 snapshots archivados; se solicitó `getHistory(50)`.
- **Comparación:** `progress-store.js` del commit `edf15566c5c2015b15a7f0c6566fe8b24631cd23` frente al runtime actual con IndexedDB v5.
- **Repeticiones:** seis pares por escenario. Ambos runtimes se calientan con una lectura no medida; dentro de cada par se alterna cuál se mide primero. Se informa la mediana; no se estima P95 con esta muestra.
- **Reproducción:** `python scripts/benchmark_history_queries.py --base-ref edf15566c5c2015b15a7f0c6566fe8b24631cd23 --sessions 10000 --activity 10000 --archives 1000 --iterations 6`.

## Resultados

| Runtime | Medidas (ms) | Mediana | Filas devueltas |
|---|---:|---:|---:|
| Base, lectura completa de colecciones | 448.3, 470.5, 443.4, 450.5, 446.9, 453.4 | 449.40 ms | 50 |
| IndexedDB v5, cursor de clave invertida con límite | 3.2, 3.7, 4.4, 3.1, 3.4, 3.2 | 3.30 ms | 50 |

Reducción observada de mediana: **99.27 %**. El benchmark evalúa una consulta de historial y su materialización en este host; no es una medida directa de CPU, memoria máxima ni consumo físico de batería.

## Validación de integridad asociada

- `python -m unittest -q tests.test_progress_store_runtime tests.test_progress_store`: 38 pruebas aprobadas.
- `python scripts/e2e_progress_store_browser.py`: `E2E_IDB_UPGRADE_OK`; upgrade real v4→v5, índice y backfill, preservación de datos/store desconocido, migración legacy y restauración tras recarga.
- No se usaron datos personales ni fixtures persistentes de usuario.

## Lectura del dashboard sin snapshots archivados

- **Comparación:** commit `6cb9e94b814b76f1c51f7271279f04598e468106` frente al
  cambio de lectura acotada de `getDashboard()`.
- **Carga:** 10 000 sesiones, 10 000 filas de actividad y 1 000 snapshots
  archivados con payload sintético de 8192 bytes por snapshot. Seis pares
  por runtime en Microsoft Edge de escritorio, con
  calentamiento y orden alternado para reducir sesgo por orden de ejecución.
- **Reproducción:**
  `python scripts/benchmark_history_queries.py --base-ref 6cb9e94b814b76f1c51f7271279f04598e468106 --sessions 10000 --activity 10000 --archives 1000 --archive-payload-bytes 8192 --iterations 6`.

| Runtime | Medidas `getDashboard()` (ms) | Mediana | Resumen estable |
|---|---:|---:|---|
| Base, lee también `routineArchive` | 508.1, 491.1, 488.4, 492.4, 549.1, 536.2 | 500.25 ms | 10 000 sesiones completadas, 100 000 series, 1 día con actividad |
| Dashboard excluye snapshots archivados | 446.2, 440.4, 440.1, 435.2, 561.6, 438.9 | 440.25 ms | 10 000 sesiones completadas, 100 000 series, 1 día con actividad |

Reducción observada de mediana: **11.99 %**. El resultado refleja el payload
sintético añadido a los archivos; no afirma que el historial real tenga ese
tamaño. El benchmark no mide memoria máxima ni consumo físico de batería.

## Límites

Los datos son sintéticos y el navegador corre en escritorio. El costo inicial de upgrade v4→v5 crece linealmente con el número de sesiones mientras se rellena el índice. Falta medir el tiempo de actualización en una PWA instalada y el comportamiento físico en Realme GT 6; no se infiere ahorro de batería de esta prueba.

Como control del método, al comparar el mismo SHA en ambos lados con 1 000
sesiones y 1 000 actividades el dashboard varió −2.86 % entre medianas. Por
eso, cambios menores que ese orden de magnitud no se consideran evidencia de
mejora con esta carga y este host.
