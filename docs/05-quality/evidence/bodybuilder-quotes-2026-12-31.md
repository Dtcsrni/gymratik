# Evidencia: citas de culturistas

- **Versión:** Gymratik PWA 0.30.26.
- **Resultado:** 25 citas atribuidas a ocho culturistas; se retiraron del catálogo y respaldo offline las frases originales de Gymratik.
- **Fotos:** ocho retratos locales con crédito y enlace de licencia; los ocho retratos y el catálogo JS están incluidos en el precache offline.
- **Interfaz:** la fuente, el contexto, el crédito fotográfico y la imagen cambian juntos; la rotación evita repetir la misma cita en dos selecciones consecutivas.
- **Fuentes:** las entradas conservan URL HTTPS hacia publicaciones de Arnold Schwarzenegger, Los Angeles Times, Muscle & Fitness y Fitness.ee. Las citas en inglés se mantienen como extractos breves, con traducción al español.
- **Validación ejecutada:** `python -m unittest tests.routines.test_canonical_routines -q` — 92/92; `python scripts/e2e_routine_activity_check.py --quote-only` — OK, 25 citas, ocho autores y 100 visualizaciones de retratos verificadas en los tamaños probados; `python scripts/build_pwa_service_worker.py` — 224 recursos; `python scripts/validate_semver_policy.py` — OK.
- **Validación pendiente:** `python scripts/validate_repository.py` queda pendiente hasta actualizar el baseline PWA para 0.30.26 y sus nuevas huellas. La suite UX/UI de release se debe ejecutar de nuevo sobre el commit exacto de esta versión.

La prueba de navegador cubre la rotación, la ausencia de repetición inmediata,
la coincidencia entre texto, autor y foto, el enlace de crédito, el respaldo
cuando falla la foto y el ajuste de la tarjeta en móvil. La validación no
representa una prueba física en Realme GT 6.
