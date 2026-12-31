# Datos locales de la PWA

## Alcance

Este modelo describe los datos que la PWA mantiene en el origen del navegador. No define entidades para nutrición, suplementos, reloj, backend o sincronización multi-dispositivo; esos dominios están diferidos.

## Registros principales

- **Perfil local:** preferencias mínimas para personalizar la interfaz. No es una cuenta ni identidad autenticada.
- **Sesión:** fecha local/instante, día de rutina y estado (`active`, `completed`, `abandoned`, `edited` o `expired`) según el esquema vigente. Las sesiones cerradas guardan `completionKind` (`complete`, `partial` o `expired`) para distinguir terminar toda la rutina, cerrar voluntariamente con avance parcial o expirar por fecha; el campo es opcional compatible con respaldos previos.
- **Serie:** ejercicio, repeticiones, carga opcional y unidad; solo una serie confirmada cuenta como completada.
- **Snapshot operativo:** progreso temporal de una rutina para continuar la sesión y reflejar la semana local.
- **Metadata:** versión de esquema y datos auxiliares necesarios para migrar o restaurar.
- **Preferencia de pantalla:** valor técnico de presentación (`full` o `lite`) almacenado en `localStorage` bajo `gymratik-display-mode-v1`; no es dato del perfil ni de entrenamiento.

Los nombres y la forma exacta de stores/índices se verifican en `progress-store.js`; este documento no reemplaza el contrato ejecutable.

## Persistencia y respaldo

- IndexedDB v8 es el almacén operativo para perfil, avance, sesiones, actividad y archivo. `sessions.startedSortAt` usa el negativo de `startedAt` para acotar por fecha de inicio la ventana analítica; `sessions.historySortAt` mantiene el orden visible por última actualización. Ambos índices son internos y se reconstruyen durante la migración. `sessionDashboardSummary` agrega `historySortAt` y metadatos compactos para que la portada lea 100 filas recientes y adjunte el detalle completo solo a las ocho tarjetas visibles. `sessionAnalysisSummary` contiene metadatos y IDs de ejercicio por serie válida, con índice propio `startedSortAt`; ambas proyecciones se actualizan en la misma transacción y se reconstruyen desde `sessions` durante v7→v8. `sessions` es la fuente de verdad; las proyecciones no se exportan y se pueden regenerar. `getHistoryWindow` mantiene la consulta completa que necesita historial y archivo.
- `sessions.historySortAt` es una clave numérica interna con el negativo de la fecha efectiva (`updatedAt`, luego `endedAt`, luego `startedAt`). El dashboard usa `sessionDashboardSummary`, actualizado en la misma transacción que `sessions`. El cursor ascendente devuelve fechas descendentes y mantiene clave primaria ascendente para empates; se detiene al alcanzar el límite solicitado. Ninguno de los dos índices forma parte del respaldo JSON v4 ni del resultado público del historial.
- `localStorage` no es un fallback operativo: aporta datos legacy solo durante una migración transaccional y conserva cada clave hasta confirmar el commit de IndexedDB.
- `gymratik-display-mode-v1` es una preferencia de presentación separada: no se exporta/importa con `gymratik-backup` y no modifica IndexedDB, snapshots ni progreso.
- Ubicación exacta: origen y perfil del navegador; base IndexedDB `entrenamiento-progress`, versión 8, stores `profiles`, `routineProgress`, `sessions`, `sessionDashboardSummary`, `sessionAnalysisSummary`, `activity`, `routineArchive` y `meta`. La migración reconoce fallback `entrenamiento-progress-fallback-v3`, snapshots `fitlovers-dayN-series-v1` y archivo histórico `gymratik-legacy-progress-archive-v1`; no son almacenes activos y cada clave legible solo se retira tras confirmar la transacción que guarda sus datos en IndexedDB.
- Cache API guarda recursos estáticos; no contiene el historial como respaldo.
- Exportar produce un JSON `gymratik-backup` esquema 4.
- Importar valida esquema 4 o esquema 3 compatible y contenido, y pide confirmación antes de reemplazar registros.
- La PWA no pierde datos al instalar, actualizar, migrar o rotar la semana; la migración retira claves legacy después del commit de destino. Reinicio e importación de reemplazo son acciones manuales confirmadas.
- El navegador/sistema operativo administra el almacenamiento del origen; la PWA no puede impedir su eliminación por limpieza del usuario/sistema, cambio de perfil/origen ni todas las rutas de desinstalación.

## Reglas de integridad

- Una migración añade lo requerido sin borrar stores/registros preexistentes; versiones futuras deben conservar también datos que no interpreten.
- Una sesión fechada iniciada hoy sobrevive a navegación, recarga y actualización.
- El avance semanal se calcula en fecha local; snapshots antiguos o sin fecha confiable no se adoptan como actuales y se archivan íntegramente antes de renovar el estado operativo.
- Una restauración inválida se detiene antes de mutar el estado.
- Un dato ausente no se convierte en cero ni se inventa durante una proyección.
