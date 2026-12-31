# Evidencia del gate UX/UI 0.30.21

- **Candidato exacto:** `92991abfb19c0b228334627b4f62bd448c8549b4`
- **Suite:** `python scripts/ux_ui_release_suite.py --budget-seconds 1800`
- **Resultado:** `UX_UI_RELEASE_SUITE_OK`, 13/13 módulos obligatorios, 1 306.95 s / 1 800 s.
- **Navegador:** Chromium 149.0.7827.55; Playwright 1.61.0, coincide con la versión fijada.
- **Integridad del candidato:** árbol rastreado limpio; entradas de la suite y 223 recursos del manifiesto bajo Git; versión PWA 0.30.21.

## Módulos

| Módulo | Resultado | Duración (s) |
|---|---:|---:|
| contracts-home-history-contrast-zoom-lock | passed | 2.69 |
| six-view-design-system | passed | 15.35 |
| history-states-actions-keyboard-touch | passed | 2.50 |
| service-worker-update-progress | passed | 2.37 |
| first-run-profile-dialogs | passed | 4.95 |
| profile-settings-persistence | passed | 4.64 |
| mobile-navigation-landscape | passed | 2.87 |
| routine-responsive-layout | passed | 96.21 |
| keyboard-focus-touch-motion | passed | 7.62 |
| lite-media-resources | passed | 79.24 |
| routine-functional-all-days | passed | 1 061.86 |
| indexeddb-upgrades-import-rollback | passed | 5.79 |
| offline-package-and-deep-routes | passed | 20.23 |

## Señales relevantes

- El módulo de seis vistas confirmó que el control positivo de pellizco aumenta la escala y que portada, historial y las cuatro rutinas permanecen en escala 1.
- El flujo funcional recorrió las cuatro rutinas; el módulo de persistencia pasó upgrades v1/v2/v4/v5/v6→v7, rollback atómico de importación, cliente obsoleto y bloqueo/reintento entre pestañas.
- El paquete offline verificó los recursos y rutas profundas requeridos. El manifiesto declara 223 recursos y 49 331 714 bytes.
- Este resultado es de Chromium sintético. No valida actualización de PWA instalada, consumo físico, Realme GT 6 ni comportamiento en otro dispositivo.
