# ADR-028 — Persistencia de rutina y continuidad diaria en IndexedDB v4

**Estado:** Aceptada para implementación
**Fecha:** 2026-12-30
**Requisitos:** FUN-PRO-002, FUN-PRO-004, FUN-PRO-012, FUN-PRO-016, FUN-PRO-017, FUN-PRO-025, FUN-TRN-013, NFR-REL-001, NFR-REC-001, NFR-COM-001
**Pruebas:** TST-PRO-002, TST-PRO-004, TST-PRO-012, TST-PRO-016, TST-PRO-017, TST-PRO-025, TST-PWA-012, TST-PWA-015, TST-PWA-028, TST-PWA-029

## Contexto

El progreso de rutina debe sobrevivir recargas, cierres ordinarios y actualizaciones de la PWA en el mismo origen. Mantener snapshots operativos en IndexedDB y `localStorage` crea dos fuentes que pueden divergir, restaurar un estado viejo o competir durante el inicio. `Cache API` se reserva para recursos de la aplicación y no es una base de datos de entrenamiento.

Una sesión activa también tiene un límite temporal claro: puede continuar durante la misma fecha local en que inició. Después del cambio de fecha debe conservarse para consulta y respaldo, pero no presentarse como sesión reanudable.

La versión anterior utiliza IndexedDB v3, fallback heredado en `localStorage` y respaldos JSON esquema 3. La migración debe conservar datos legibles y cualquier contenido que no se pueda interpretar, sin borrar el origen antes de confirmar la escritura de destino.

## Decisión

1. IndexedDB `entrenamiento-progress` v4 es la fuente operativa única para progreso de rutina, sesiones, actividad, perfil y snapshots archivados. `Cache API` almacena exclusivamente recursos de la aplicación. Las nuevas capturas no usan `localStorage` como respaldo operativo.
2. Al abrir v4 se conservan los object stores existentes y se crea `routineArchive`. La migración lee claves legacy conocidas de `localStorage`, valida y normaliza registros y snapshots, y escribe el resultado dentro de una transacción IndexedDB. Solo después de completar esa transacción se retiran las claves heredadas que aún coinciden con los valores leídos. Si falla la transacción, las claves de origen permanecen disponibles para reintentar.
3. Datos legacy válidos que no sean reanudables se conservan como snapshots archivados. Valores no interpretables se guardan como contenido bruto para evitar una limpieza silenciosa. La migración es idempotente y una repetición no duplica sesiones o archivos.
4. Una rutina activa se restaura únicamente cuando `sessionStartedAt` pertenece al mismo día calendario local. Al abrir en otra fecha, se marca expirada; el snapshot completo queda conservado en IndexedDB y en el respaldo, la sesión queda consultable como expirada y la portada deja de ofrecer «Continuar».
5. La exportación usa `gymratik-backup` esquema 4. La importación sigue aceptando esquema 3 con validación y normalización; el esquema del perfil permanece en versión 3. La importación valida todas las colecciones antes de reemplazar datos y realiza el reemplazo dentro de una transacción.

## Consecuencias

- Hay una sola fuente de verdad para el estado operativo; los borradores de preferencia visual continúan separados de progreso e historial.
- La primera apertura posterior a actualizar puede realizar migración local y eliminar claves legacy solo tras confirmación transaccional.
- Si IndexedDB está bloqueada o no admite la transacción, la operación debe fallar de forma visible y las claves legacy deben permanecer intactas; no se promete persistencia en `localStorage` como fallback.
- El límite diario sigue el reloj y zona horaria local del dispositivo. No equivale a un cálculo UTC ni intenta reabrir sesiones de una fecha anterior.
- Una copia de respaldo esquema 3 se puede importar, pero sus campos ausentes se normalizan según los valores predeterminados v4; la compatibilidad debe probarse con fixtures.

## Alternativas consideradas

- **Escritura doble en IndexedDB y `localStorage`:** descartada porque conserva dos fuentes mutables y permite que un snapshot atrasado reaparezca tras recarga.
- **Mantener fallback de `localStorage` para capturas nuevas:** descartada para cumplir la fuente de datos durable solicitada y eliminar divergencia entre rutinas y portada. Las claves existentes solo son entrada de migración.
- **Caducar por semana en vez de por día:** descartada para la reanudación; mezcla la rotación semanal con la continuidad de una sesión. El historial semanal permanece independiente.

## Criterios de aceptación

- Recargar o reabrir una rutina durante la misma fecha restaura series, temporizadores, calentamiento, omisiones y rendimiento desde IndexedDB.
- Cambiar el reloj de prueba al día local siguiente hace que la sesión aparezca expirada y no reanudable; el snapshot sigue disponible en historial/archivo y en el respaldo exportado.
- Un fallo inyectado de la transacción de migración deja las claves heredadas intactas. Tras una migración correcta, las claves se eliminan y repetir la apertura no duplica sesiones ni snapshots.
- La actualización conserva registros IndexedDB v1/v2/v3 y stores desconocidos. La exportación v4 tiene round-trip; un respaldo v3 válido se importa; entradas inválidas no cambian el estado.

## Evidencia y pendientes

- **Verificado en host:** `python -m unittest -q tests.test_progress_store_runtime tests.test_progress_store tests.routines.test_canonical_routines` comprueba fixtures v1/v2, datos v3 sintéticos, fallos de escritura/migración y reintentos.
- **Verificado en navegador real:** `python scripts/e2e_progress_store_browser.py` sembró en Microsoft Edge los esquemas históricos IndexedDB v1 y v2 y los actualizó a v5; también actualizó v4→v6. Conservó progreso, sesiones, actividad, stores desconocidos y snapshots, completó el backfill, retiró claves legacy solo tras commit y restauró el estado tras recarga.
- **Verificado en flujo funcional:** `python scripts/e2e_routine_activity_check.py --functional-only` pasó los cuatro días con persistencia/recarga y caducidad de sesión.
- **Pendiente:** actualizar una PWA instalada desde IndexedDB v1/v2 y validar restauración tras proceso terminado en dispositivo físico, incluido Realme GT 6. La emulación de Edge no demuestra comportamiento instalado ni consumo energético del teléfono.
