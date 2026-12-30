# Estrategia de pruebas Android

La suite sigue la [matriz PWA → Android](ANDROID_MIGRATION_MATRIX.md). Los
estados válidos son `passed`, `failed`, `skipped` y `not-run`; solo `passed`
cuenta como evidencia aprobatoria. Cada resultado adjunta commit, versión,
API, dispositivo/emulador, configuración, capturas/logs y el siguiente paso.
Evidencia sintética, emulada y del Realme GT 6 se informa por separado.

## Pruebas por ruta

1. **Contrato/dominio:** duración, transiciones, deduplicación, cierre parcial,
   límites de gestos y migraciones con reloj/controladores deterministas.
2. **UI/E2E Compose:** cuatro rutinas y un recorrido punta a punta: selección,
   inicio, calentamiento, registro, descanso, omisión, cierre e historial. Los
   errores y permisos denegados se recorren mediante escenarios explícitos.
3. **Offline/recovery:** modo avión, segundo plano, recreación/muerte de proceso,
   arranque con descanso activo, reboot y notificaciones cuando el emulador lo
   permita.
4. **Restauración:** backup PWA v3 sintético, conflictos, datos inválidos,
   upgrade de esquema Room y round-trip de exportación cifrada. No se usan
   respaldos reales.
5. **Visual:** la E2E captura estados en emulador por API/configuración. Delta
   inexplicado falla; modificar referencia requiere revisión y anotación. Una
   captura del emulador no demuestra render del GT 6.
6. **Rendimiento/batería:** arranque y frames repetibles en emulador; consumo
   físico solo en GT 6, con versión, duración, brillo, frecuencia, estado de
   batería y escenario consignados. Se aplaza el umbral de escritura Room y
   batería hasta tener baseline medido.

## Catálogo de pruebas

Todos estos casos están `not-run` hasta existir implementación Android y
toolchain/emulador disponible. La lista es un contrato, no evidencia de éxito.

- **TST-AND-001:** comparar orden/contenido de cuatro rutinas congeladas y recorrerlas en UI.
- **TST-AND-002:** abrir sesión desde selección con red desconectada.
- **TST-AND-003:** calentamiento/cardio/movilidad normal, omisiones y límites.
- **TST-AND-004:** temporizador restaura deadline y tiempo restante tras proceso/clock change.
- **TST-AND-005:** confirmación de serie durable, reintento idempotente y error de escritura visible.
- **TST-AND-006:** mantener 5/10 s, soltar antes y accesibilidad del gesto.
- **TST-AND-007:** cierres completo/parcial, resumen fiel e historial sin duplicados.
- **TST-AND-008:** perfil, rotación semanal, sesión activa e historial persistentes.
- **TST-AND-009:** sesión completa offline y recovery tras background/proceso recreado.
- **TST-AND-010:** importación PWA v3, deduplicación, conflictos y archivo inválido sin mutación.
- **TST-AND-011:** exportación cifrada y restore, frase incorrecta, truncado y migración.
- **TST-AND-012:** permisos de notificación/alarma, reboot y aviso vencido.
- **TST-AND-013:** splash offline y medición cold/warm start.
- **TST-AND-014:** inspección/build de Compose y separación de capas, sin WebView primario.
- **TST-AND-015:** inspección de Room/DataStore y operación sin cuenta/servidor.
- **TST-AND-016:** exclusión de backup automático, actualización y restauración de datos.
- **TST-AND-017:** build/E2E en API 34 y última estable, más validación física GT 6.
- **TST-AND-018:** cobertura de estados UI/E2E, capturas visuales y delta revisado.
- **TST-AND-019:** rendimiento, bloqueo UI y mediciones de batería con contexto reportado.
- **TST-AND-020:** validación de entradas, no exposición de datos y conservación ante fallo.

Los casos visuales, el modo avión, la restauración y las métricas se ejecutan
solo cuando sus rutas de producto estén implementadas. No se aprueba una prueba
flaky por un retry automático; el retry se usa para diagnosticar y cualquier
cuarentena queda documentada con responsable, causa y fecha de expiración.
