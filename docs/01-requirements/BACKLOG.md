# Backlog activo de Gymratik PWA

Solo las tareas de esta lista pertenecen al backlog activo. Un estado pendiente significa que requiere evidencia, no que ya esté implementado.

## P0 — Continuidad y datos locales

- [x] Cerrar pruebas sintéticas de progreso semanal: cambio a lunes en `America/Mexico_City`, snapshot sin fecha archivado y sesión local de hoy restaurada con cero series; la validación en PWA instalada continúa pendiente.
- [x] Verificar en Microsoft Edge la actualización de esquemas IndexedDB v1, v2 y v4 reales a v5, con preservación de datos, backfill, migración legacy y restauración tras recarga (`scripts/e2e_progress_store_browser.py`).
- [ ] Verificar la actualización desde IndexedDB v1/v2 en una PWA instalada y confirmar restauración/proceso terminado en dispositivo físico, incluido Realme GT 6.
- [x] Probar exportación JSON esquema 4, importación compatible con esquema 3 y rechazo de respaldo inválido sin mutar IndexedDB (`test_backup_import_round_trip_preserves_profile_and_session_summary`, `test_invalid_backup_does_not_mutate_existing_indexeddb_state`).
- [x] Verificar que interfaz y mensajes expliquen que el respaldo es manual y local (`test_homepage_discloses_local_data_location_and_formats`; `scripts/e2e_routine_activity_check.py --first-run-only` comprueba el mensaje visible y el despliegue opcional de detalles técnicos).

## P1 — Instalación y offline

- [ ] Verificar primera instalación, actualización pendiente y recuperación de cuota en navegador móvil.
- [ ] Comprobar visualmente portada, cuatro rutinas, iconos y medios declarados esenciales offline.
- [ ] Medir transferencia real desde el host publicado; el tamaño del inventario local es solo una estimación.
- [ ] Revisar accesibilidad, movimiento reducido y flujo móvil en un navegador objetivo.

## Diferido

Nutrición, suplementos, gimnasio/equipo, IA, Android nativo, Amazfit/Zepp, Health Connect, backend y sincronización entre dispositivos. El registro de identificadores heredados está en [DEFERRED_SCOPE.md](DEFERRED_SCOPE.md); no implica autorización o prioridad futura.
