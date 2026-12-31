# Evidencia: citas de culturistas

- **Versión:** Gymratik PWA 0.30.26.
- **Resultado:** 25 citas atribuidas a ocho culturistas; se retiraron del catálogo y respaldo offline las frases originales de Gymratik.
- **Fotos:** ocho retratos locales con crédito y enlace de licencia; los ocho retratos y el catálogo JS están incluidos en el precache offline.
- **Interfaz:** la fuente, el contexto, el crédito fotográfico y la imagen cambian juntos; la rotación evita repetir la misma cita en dos selecciones consecutivas.
- **Fuentes:** las entradas conservan URL HTTPS hacia publicaciones de Arnold Schwarzenegger, Los Angeles Times, Muscle & Fitness y Fitness.ee. Las citas en inglés se mantienen como extractos breves, con traducción al español.
- **Validación ejecutada:** `python -m unittest tests.routines.test_canonical_routines -q` — 92/92; `python scripts/e2e_routine_activity_check.py --quote-only` — OK, 25 citas, ocho autores y 100 visualizaciones de retratos verificadas en los tamaños probados; `python scripts/build_pwa_service_worker.py` — 224 recursos; `python scripts/validate_semver_policy.py` — OK.
- **Gate de release:** `python scripts/ux_ui_release_suite.py --output-dir tmp/ux-ui-release-suite-0.30.26-final --budget-seconds 1800` — `UX_UI_RELEASE_SUITE_OK`, 13/13 módulos, 1,270.14 s, versión 0.30.26, SHA `f8342edcd8f19ecac7061a3b71d014f9b1a68fd3`, Chromium 149.0.7827.55 y Playwright 1.61.0 fijado. Incluye bloqueo de zoom en seis vistas, navegación, estados y acciones, responsividad, Lite, las cuatro rutinas funcionales, upgrade/import/rollback de IndexedDB y precache offline.
- La primera corrida del gate detectó que la expectativa E2E del acordeón de respaldo aún buscaba IndexedDB v7 aunque la app ya declaraba v8. Se actualizó la expectativa, la prueba dirigida de primera visita pasó y la suite completa final quedó verde.
- **Repositorio:** `python scripts/validate_repository.py` — `VALIDATION_OK markdown=144`; baseline actualizado a 0.30.26 y huellas regeneradas.

La prueba de navegador cubre la rotación, la ausencia de repetición inmediata,
la coincidencia entre texto, autor y foto, el enlace de crédito, el respaldo
cuando falla la foto y el ajuste de la tarjeta en móvil. La validación no
representa una prueba física en Realme GT 6.
