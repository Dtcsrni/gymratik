# Evidencia: catálogo de culturistas 0.33.0

- **Candidato:** Gymratik PWA 0.33.0, SHA `e19c383fc3c568cfc64ed863830f7ed0475ac9c1`.
- **Contenido:** 120 extractos únicos de diez culturistas, todos con traducción, enlace a la publicación y retrato local acreditado. Se retiraron del runtime las frases originales de Gymratik.
- **Tamaño runtime:** `fitness_quotes.js` — 63 720 bytes (límite de prueba: 65 536 bytes).
- **Build y contratos:** `python scripts/build_fitness_quotes_js.py` — `QUOTES_JS_OK quotes=120 bodybuilders=10 authors=10 bytes=63720`; `python -m unittest tests.routines.test_canonical_routines tests.test_service_worker -q` — 119/119; `python -m unittest tests.test_ux_ui_release_suite -q` — 8/8.
- **UI de citas:** `python scripts/e2e_routine_activity_check.py --quote-only` — `E2E_QUOTE_OK`, 120 citas, diez autores y 480 presentaciones verificadas con texto, retrato, crédito y fuente en viewports de 320, 360, 412 y 530 px.
- **Precarga offline:** `python scripts/build_pwa_service_worker.py` — `PWA_SERVICE_WORKER_OK resources=248`; las diez imágenes de autor permanecen incluidas en el precache.
- **Suite obligatoria UX/UI:** `python scripts/ux_ui_release_suite.py --output-dir E:\Mantenimiento-Tezkatli\scratch\Gymratik\ux-ui-release-0.33.0-e19c38 --budget-seconds 1800` — `UX_UI_RELEASE_SUITE_OK`, 13/13 módulos, 1 272.18 s. Chromium 149.0.7827.55 y Playwright 1.61.0 fijado. Reporte completo: `E:\Mantenimiento-Tezkatli\scratch\Gymratik\ux-ui-release-0.33.0-e19c38\report.json`.
- **Corrección del QA:** las capturas de prueba de GIF congelan animaciones CSS durante la comparación para que Playwright pueda medir estabilidad; los fotogramas del GIF siguen avanzando. `--resources-only` pasó en las cuatro rutinas.
- **Políticas:** `python scripts/validate_semver_policy.py --base-ref origin/main` — `SEMVER_POLICY_OK version=0.33.0`; `python scripts/validate_repository.py` — `VALIDATION_OK markdown=157` antes de añadir este informe.
- **Pendiente:** no se probó la PWA instalada ni se midió consumo físico en un Realme GT 6.

Fuentes y licencias de los textos y retratos: [Atribuciones de frases y retratos](../../08-operations/third-party-notices-fitness-quotes.md).
