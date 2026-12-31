# Evidencia del gate UX/UI 0.30.22

- **Candidato exacto:** `569afdb9e7c447d05b2ec0823ad3556a7375d74f`
- **Suite:** `python scripts/ux_ui_release_suite.py --budget-seconds 1800`
- **Resultado:** `UX_UI_RELEASE_SUITE_OK`, 13/13 módulos obligatorios, 1 314.25 s / 1 800 s.
- **Navegador:** Chromium 149.0.7827.55; Playwright 1.61.0, coincide con la versión fijada.
- **Integridad del candidato:** árbol rastreado limpio; entradas de la suite y recursos del manifiesto bajo Git; versión PWA 0.30.22.

## Módulos

| Módulo | Resultado | Duración (s) |
|---|---:|---:|
| contracts-home-history-contrast-zoom-lock | passed | 2.76 |
| six-view-design-system | passed | 14.13 |
| history-states-actions-keyboard-touch | passed | 2.44 |
| service-worker-update-progress | passed | 2.34 |
| first-run-profile-dialogs | passed | 4.86 |
| profile-settings-persistence | passed | 5.01 |
| mobile-navigation-landscape | passed | 3.37 |
| routine-responsive-layout | passed | 95.74 |
| keyboard-focus-touch-motion | passed | 8.66 |
| lite-media-resources | passed | 84.14 |
| routine-functional-all-days | passed | 1 066.23 |
| indexeddb-upgrades-import-rollback | passed | 3.97 |
| offline-package-and-deep-routes | passed | 19.96 |

## Señales relevantes

- El flujo de historial importó sesiones activas, completas, parciales, abandonadas, editadas y expiradas; el navegador mostró cada estado con el rótulo esperado.
- El módulo de seis vistas confirmó el control positivo de pellizco y la escala bloqueada en portada, historial y las cuatro rutinas.
- Las cuatro rutinas completaron el recorrido funcional; upgrade/rollback IndexedDB, dos pestañas y rutas offline también pasaron.
- Es evidencia de Chromium sintético; no valida la PWA instalada, consumo físico, Realme GT 6 ni otros dispositivos.
