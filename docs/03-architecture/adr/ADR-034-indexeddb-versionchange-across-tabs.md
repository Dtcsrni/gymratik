# ADR-034 — Recuperación accesible al cambiar IndexedDB entre pestañas

- **Estado:** Aceptado
- **Fecha:** 2026-12-31
- **Contexto:** Gymratik PWA, actualización del esquema local y pestañas concurrentes
- **Requisitos:** FUN-PRO-002 · P0
- **Pruebas:** TST-PRO-002

## Contexto

IndexedDB notifica `versionchange` a conexiones abiertas para que el cliente
anterior libere el bloqueo y otra pestaña pueda completar la actualización. Si
el cliente conserva el objeto de conexión anterior en una promesa global, las
operaciones siguientes pueden fallar con `InvalidStateError`. Una pestaña que
retiene la base también puede bloquear el upgrade hasta cerrar o liberar su
conexión.

## Decisión

1. Al recibir `versionchange`, el cliente cierra la conexión y descarta tanto
   el handle como la promesa de apertura en caché.
2. El upgrade se completa en la pestaña que ejecuta la versión nueva; la
   pestaña antigua no intenta abrir ni escribir sobre un esquema superior.
   `VersionError` e `InvalidStateError` se convierten en un error accionable que
   pide recargar y confirma que los datos ya guardados permanecen intactos.
3. La interfaz muestra el aviso en portada, registros y rutinas con estado
   anunciado, foco visible y acción de recarga accesible también a 320 px.
4. Si el upgrade queda bloqueado, la apertura informa que otra pestaña conserva
   la conexión. Tras liberar ese handle, la vista puede reintentar la apertura;
   no se limpia, revierte ni sustituye el contenido anterior por ese motivo.

## Consecuencias

- La pestaña antigua deja de presentar errores internos de IndexedDB sin
  contexto y guía al usuario a una versión compatible.
- Cerrar la conexión anterior habilita el upgrade y mantiene a IndexedDB como
  fuente única de datos.
- Los errores de bloqueo siguen siendo visibles y recuperables; cerrar la
  pestaña que bloquea puede requerir una acción del usuario.
- El E2E de dos pestañas usa perfiles sintéticos en Edge y no demuestra la
  actualización de una PWA instalada en un teléfono.

## Evidencia

- `python scripts/e2e_progress_store_browser.py` valida v6→v7 con dos pestañas,
  aviso y error accionable del cliente anterior, recarga con perfil conservado,
  disposición móvil del aviso y bloqueo/reintento tras liberar la conexión.
