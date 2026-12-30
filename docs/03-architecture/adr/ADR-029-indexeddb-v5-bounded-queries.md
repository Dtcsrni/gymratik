# ADR-029 — Consultas acotadas en IndexedDB v5

**Estado:** Accepted
**Fecha:** 2026-12-30
**Requisitos:** FUN-PRO-002, FUN-PRO-003, FUN-PRO-025, NFR-PRF-002, NFR-COM-001, NFR-REL-001
**Pruebas:** TST-PRO-002, TST-PRO-003, TST-PRO-025, TST-PERF-002, TST-PWA-028, TST-PWA-029

## Contexto

En IndexedDB v4, `getHistory(limit)` llamaba `readDatabase()`: materializaba perfil operativo, todas las sesiones, actividad y snapshots archivados, después ordenaba las sesiones y recortaba el resultado a 50. `getRoutineState(routineId)` también leía las cuatro colecciones para recuperar un único registro de progreso. El costo crecía con todo el historial local, aunque ambas consultas necesitaban una parte pequeña.

Medición sintética pareada en Microsoft Edge sobre este host, con seis pares alternados, calentamiento, 10 000 sesiones, 10 000 filas de actividad y 1 000 snapshots archivados: `getHistory(50)` registró mediana 449.4 ms en la base y 3.3 ms con IndexedDB v5 (−99.27 %). Es una medición de navegador de escritorio con fixtures, no de batería ni de Realme GT 6.

## Decisión

1. IndexedDB pasa a versión 5 y añade el índice no único `sessions.historySortAt` con clave numérica. Su valor canónico es el negativo de `Number(updatedAt) || Number(endedAt) || Number(startedAt) || 0`; un cursor ascendente entrega fechas descendentes y conserva clave primaria ascendente en empates, como el orden anterior de `getAll()` seguido de sort estable.
2. La actualización recorre `sessions` una sola vez dentro de la transacción de versión para crear el índice, completar `profileId` si faltaba y escribir la clave numérica. Conserva registros y object stores desconocidos. Una fila sin fechas recibe clave `0` y sigue incluida en el índice.
3. `getHistory(limit)` usa un cursor ascendente en la clave invertida `historySortAt`, respeta el límite vigente de 1 a 50 y deja de avanzar al alcanzar el límite. No materializa las colecciones de sesión completas, actividad o archivo.
4. `getRoutineState(routineId)` consulta `routineProgress` por su clave primaria. La expiración diaria mantiene su lectura pequeña de progreso antes de restaurar.
5. `historySortAt` es interno de IndexedDB. El API de lectura y el respaldo JSON v4 no lo exponen. El esquema de respaldo y el perfil conservan sus versiones 4 y 3, respectivamente; la versión de IndexedDB no se confunde con la del archivo.

## Consecuencias

- Las lecturas de historial y restauración dejan de crecer proporcionalmente con colecciones que no necesitan.
- Actualizar desde v4 cuesta una pasada lineal sobre las sesiones almacenadas y escribe solo filas cuyo perfil o clave de índice requiera completar.
- La actualización no borra sesiones, actividad, archivo ni stores desconocidos; los fallos de IndexedDB abortan la actualización como una migración atómica.
- El historial conserva el orden anterior incluso cuando varias sesiones comparten la misma fecha: el cursor recorre la clave primaria ascendente para esos empates.
- La reducción de lecturas puede reducir trabajo de CPU y memoria, pero no se afirma ahorro físico de batería sin medición en dispositivo.

## Alternativas consideradas

- **Seguir leyendo todas las colecciones:** descartada; el benchmark mostró una espera que no depende del límite de 50.
- **Crear un almacén agregado o una caché de historial:** descartada; duplicaría datos confirmados y exigiría coordinar su consistencia en cada captura, importación, expiración y borrado.
- **Cambiar el esquema del respaldo a v5:** descartada; la clave es un detalle de consulta interno, no un cambio al contrato de intercambio.

## Criterios de aceptación

- La actualización IndexedDB v4→v5 conserva progreso, sesiones, actividad, perfil y stores desconocidos; crea el índice y completa marcas ausentes usando la regla documentada.
- Una base v1/v2/v3 también llega a v5 sin borrar datos existentes, y los datos importados desde respaldos v3/v4 reciben clave de orden interna.
- `getHistory(3)` devuelve las tres sesiones más recientes, incluyendo el fallback `endedAt`/`startedAt`, sin devolver `historySortAt`; los límites continúan en 1–50.
- `getHistory` no llama `getAll()` para `sessions`, `activity` o `routineArchive`. `getRoutineState` devuelve el snapshot correcto mediante lookup por clave sin leer esas colecciones.
- La exportación/importación v4 mantiene round-trip y omite la clave interna.
- La prueba de rendimiento registra el tiempo por ejecución en el escenario de 10 000 sesiones/10 000 actividades/1 000 archivos; no convierte una prueba sintética en evidencia física.

## Evidencia y pendientes

- La línea base y la medición posterior se guardan en `docs/05-quality/evidence/history-query-benchmark-2026-12-30.md`.
- El E2E de navegador actualiza esquemas IndexedDB v1, v2 y v4 sembrados en Microsoft Edge a v5; verifica índice y backfill, preservación de datos/actividad, migración legacy y restauración tras recarga.
- Siguen pendientes las mismas actualizaciones dentro de una PWA instalada y la validación física en Realme GT 6. La actualización v3 en runtime y los fallos transaccionales siguen cubiertos por pruebas de host.
