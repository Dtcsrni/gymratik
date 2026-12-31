# Evidencia del gate UX/UI 0.30.24

- **Candidato exacto:** `98a5161be96908ed6af9cef4485716a0e74bd2c9`
- **Suite:** `python scripts/ux_ui_release_suite.py --budget-seconds 1800`
- **Resultado:** `UX_UI_RELEASE_SUITE_OK`, 13/13 módulos obligatorios, 1 296.59 s / 1 800 s.
- **Navegador:** Chromium 149.0.7827.55; Playwright 1.61.0, coincide con la versión fijada.
- **Integridad del candidato:** árbol rastreado limpio; entradas de suite y recursos del manifiesto bajo Git; versión PWA 0.30.24.
- **Paquete offline:** 223 recursos, 49 333 675 bytes según `release-manifest.json`; el módulo offline y rutas profundas pasó.

## Módulos

| Módulo | Resultado | Duración (s) |
|---|---:|---:|
| contracts-home-history-contrast-zoom-lock | passed | 3.01 |
| six-view-design-system | passed | 13.63 |
| history-states-actions-keyboard-touch | passed | 2.66 |
| service-worker-update-progress | passed | 2.32 |
| first-run-profile-dialogs | passed | 4.96 |
| profile-settings-persistence | passed | 7.63 |
| mobile-navigation-landscape | passed | 2.83 |
| routine-responsive-layout | passed | 95.32 |
| keyboard-focus-touch-motion | passed | 8.14 |
| lite-media-resources | passed | 81.00 |
| routine-functional-all-days | passed | 1 052.61 |
| indexeddb-upgrades-import-rollback | passed | 3.19 |
| offline-package-and-deep-routes | passed | 18.72 |

## Señales y límites

- El módulo UX de seis vistas confirmó el control positivo de pellizco y escala bloqueada en portada, historial y las cuatro rutinas.
- El cálculo compartido de las ventanas del recomendador conserva resultados y límites en las pruebas de portada; los casos cubren duplicados, sesiones futuras y datos musculares directos e indirectos.
- Los cuatro días, Lite/medios, IndexedDB/importación/rollback y el paquete offline pasaron en Chromium automatizado.
- Esto no valida una PWA instalada ni mide CPU, cuadros o consumo eléctrico en Realme GT 6. La comprobación física sigue pendiente.
