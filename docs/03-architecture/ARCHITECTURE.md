# Arquitectura activa de Gymratik PWA

## Estilo y límites

PWA estática con persistencia local. No hay API de usuario, cuenta, backend de IA, outbox ni réplica entre dispositivos. El Service Worker administra recursos de la aplicación; no transporta ni respalda el historial.

```mermaid
flowchart LR
    U[Usuario] --> UI[Portada y rutinas PWA]
    UI --> PS[progress-store.js]
    PS --> IDB[IndexedDB v8]
    PS --> LS[localStorage legacy solo durante migración]
    SW[Service Worker] --> CACHE[Cache API: recursos estáticos]
    UI --> SW
    UI --> DP[display-preferences.js]
    DP --> LS
    FILE[Archivo JSON v4 compatible con v3] <--> UI
```

## Responsabilidades

- **Interfaz PWA:** portada, instalación, perfil, sesiones, historial y acceso a las rutinas.
- **display-preferences.js:** única puerta para leer/escribir el modo visual del dispositivo; publica cambios para que cada vista sincronice su presentación y el control local de medios.
- **display-mode.css:** tokens y superficies OLED compartidos; consume `data-power-mode` sin participar en el modelo de progreso.
- **Rutinas canónicas:** HTML autónomo, contratos de progreso y medios locales.
- **progress-store.js:** validación y persistencia del perfil, sesiones y snapshots locales; migraciones no destructivas. El dashboard lee solo stores que usa; la exportación conserva el archivo completo.
- **Service Worker:** preparar inventario estático, servirlo offline y activar versiones según ADR-017.
- **Archivo JSON v4:** exportación/importación manual con entrada compatible v3, validada antes de reemplazar datos.

## Límites de almacenamiento

| Dato | Ubicación | Ciclo de vida |
|---|---|---|
| Portada, rutinas, iconos y medios offline | Cache API | Gestionado por la versión de la PWA |
| Perfil, progreso, sesiones, actividad y archivo | IndexedDB `entrenamiento-progress` v8 (`profiles`, `routineProgress`, `sessions`, `sessionDashboardSummary`, `sessionAnalysisSummary`, `activity`, `routineArchive`, `meta`) | Fuente operativa local al origen y perfil del navegador; `sessions` conserva el detalle fuente; los índices de fecha acotan historial y análisis, y la portada lee proyecciones compactas transaccionales |
| Datos legacy | claves antiguas en `localStorage` | Solo se leen durante migración; cada clave se retira después del commit en IndexedDB |
| Preferencia de pantalla | `gymratik-display-mode-v1` en localStorage | Local al origen/navegador; fuera del perfil y respaldo de entrenamiento |
| Exportación manual | Archivo JSON `gymratik-backup`, esquema 4 (importa v3 compatible) | Lo elige y guarda el usuario |

## Actualización y recuperación

1. El worker prepara la nueva versión sin sustituir la versión completa activa.
2. Cuando procede, la nueva versión toma control según la política de red.
3. El código de instalación, actualización y migración conserva el almacén local disponible en el mismo origen.
4. El almacenamiento del origen lo administra el navegador/sistema operativo; la PWA no puede controlar limpiezas externas o todos los flujos de desinstalación.

No existe sincronización automática. El archivo exportado es una representación JSON versionada para traslado o lectura; una importación de reemplazo requiere acción y confirmación manual.

## Decisiones

- [ADR-015](adr/ADR-015-base-local-v3-exclusiva.md): almacén IndexedDB y respaldo local.
- [ADR-017](adr/ADR-017-politica-de-actualizacion-y-cache-pwa.md): actualización de recursos y caché acotada.
- [ADR-018](adr/ADR-018-retencion-manual-de-datos-pwa.md): retención manual y archivo de avances semanales.
- [ADR-028](adr/ADR-028-indexeddb-v4-session-persistence.md): persistencia de sesión diaria y migración a IndexedDB v4.
- [ADR-029](adr/ADR-029-indexeddb-v5-bounded-queries.md): índice de historial y consultas acotadas.

- [ADR-032](adr/ADR-032-resumen-transaccional-de-sesiones-del-dashboard.md): resumen transaccional de sesiones en IndexedDB v6.
- [ADR-033](adr/ADR-033-indexeddb-startedat-recommendation-window.md): índice por inicio para la ventana de recomendaciones en IndexedDB v7.
- [ADR-035](adr/ADR-035-indexeddb-v8-compact-recommendation-summary.md): proyección compacta transaccional para las recomendaciones de portada.

Las arquitecturas Android, IA, nube e integraciones descritas en documentos antiguos están diferidas; no aplican a esta vista activa.
