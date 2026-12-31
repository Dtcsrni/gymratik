# ADR-033: Índice por inicio para la ventana de recomendaciones

- **Estado:** Aceptado
- **Fecha:** 2026-12-31
- **Contexto:** Gymratik PWA, datos locales y recomendaciones de rutina

## Contexto

La portada filtra recomendaciones por `session.startedAt`, pero el corte del cursor de IndexedDB se basaba en `historySortAt`, derivado de `updatedAt`/`endedAt`/`startedAt`. Un guardado tardío podía excluir una sesión que comenzó dentro de las ocho semanas, y una edición reciente podía hacer que una sesión antigua entrara al conjunto analizado. Aunque el runtime normaliza muchos tiempos, los respaldos importados, migraciones e historiales editados no justifican asumir que esas marcas siempre son equivalentes.

## Decisión

1. IndexedDB pasa a v7 y agrega el índice no único `sessions.startedSortAt`, con `-(Number(startedAt) || 0)` como clave.
2. La actualización crea el índice y recorre las sesiones existentes dentro de la transacción de upgrade para rellenar la clave sin borrar ni reemplazar registros. `historySortAt` conserva su contrato independiente para el orden de historial visible.
3. `getHomeSnapshot(historySince)` recorre `startedSortAt` para la recomendación. `getHistoryWindow(startedAt, recentLimit)` devuelve en una sola transacción readonly las sesiones recientes por `historySortAt` (máximo 50) y toda la ventana analítica por `startedSortAt`. El historial general conserva su límite y orden; los filtros de 7/30 días y gráficas de seis meses reciben todas sus sesiones sin truncamiento silencioso.
4. Las dos claves son internas. Se eliminan de respuestas públicas y del respaldo JSON esquema 4; no se cambia el formato de respaldo ni la versión del perfil.
5. El dashboard y su historial reciente continúan compartiendo una transacción readonly. La vista de registros también comparte una transacción readonly entre su lista reciente y la ventana analítica; no repite migración ni expiración para hacer ambas lecturas.

## Alternativas

- **Seguir filtrando por `historySortAt`:** no garantiza que el conjunto coincida con la regla del algoritmo cuando `startedAt` y `updatedAt` difieren.
- **Leer todas las sesiones y filtrar `startedAt` en memoria:** sería correcto, pero deshace el límite por índice y aumenta trabajo/memoria con historiales largos.
- **Cambiar `historySortAt` para que use `startedAt`:** altera el orden que espera el historial y mezcla dos necesidades distintas en una clave.

Se elige un segundo índice para conservar las dos semánticas y hacer que el motor de IndexedDB corte el recorrido antes de materializar sesiones fuera de la ventana.

## Validación requerida

- Migrar datos sintéticos desde IndexedDB v4, v5 y v6 a v7; conservar stores/registros, backfillear ambos índices y resúmenes, restaurar tras recarga y preservar rollback/importación.
- Probar dos límites: inicio reciente con actualización antigua debe incluirse; inicio antiguo con actualización reciente debe excluirse.
- Verificar que `getHistory`, `getHistoryWindow`, `getHomeSnapshot`, exportación e importación no filtran claves internas; probar más de 50 sesiones en la ventana y conservar exactamente 50 en el listado general.
- Ejecutar `python -m unittest -q tests.test_progress_store tests.test_progress_store_runtime tests.test_homepage` y `python scripts/e2e_progress_store_browser.py`.

La migración se verifica en Edge de escritorio sintético; la actualización de una PWA instalada y el comportamiento en Realme GT 6 quedan pendientes de prueba física.
