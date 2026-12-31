# Evidencia del gate UX/UI 0.30.23

- **Candidato exacto:** `da3158dcbb77bd800e8e19fce12f23b6bc724e9b`
- **Suite:** `python scripts/ux_ui_release_suite.py --budget-seconds 1800`
- **Resultado:** `UX_UI_RELEASE_SUITE_OK`, 13/13 módulos obligatorios, 1 321.63 s / 1 800 s.
- **Navegador:** Chromium 149.0.7827.55; Playwright 1.61.0, coincide con la versión fijada.
- **Integridad del candidato:** árbol rastreado limpio; entradas de la suite y recursos del manifiesto bajo Git; versión PWA 0.30.23.

## Módulos

| Módulo | Resultado | Duración (s) |
|---|---:|---:|
| contracts-home-history-contrast-zoom-lock | passed | 2.71 |
| six-view-design-system | passed | 14.25 |
| history-states-actions-keyboard-touch | passed | 2.71 |
| service-worker-update-progress | passed | 2.56 |
| first-run-profile-dialogs | passed | 4.95 |
| profile-settings-persistence | passed | 4.64 |
| mobile-navigation-landscape | passed | 3.17 |
| routine-responsive-layout | passed | 98.18 |
| keyboard-focus-touch-motion | passed | 8.87 |
| lite-media-resources | passed | 83.96 |
| routine-functional-all-days | passed | 1 056.43 |
| indexeddb-upgrades-import-rollback | passed | 19.16 |
| offline-package-and-deep-routes | passed | 19.38 |

## Señales relevantes

- El fixture local contiene 65 sesiones dentro de la ventana analítica: el podio anuncia 65 analizadas y el listado general muestra 50; los estados de sesión permanecen diferenciados.
- El módulo de seis vistas confirma el control positivo de pellizco y la escala bloqueada en portada, historial y las cuatro rutinas.
- El recorrido funcional de cuatro rutinas, upgrade/rollback IndexedDB y paquete offline pasaron.
- Es evidencia de Chromium sintético; no valida la PWA instalada, consumo físico, Realme GT 6 ni otros dispositivos.
