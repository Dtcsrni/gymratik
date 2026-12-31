# Evidencia: citas de culturistas

- **Versión:** Gymratik PWA 0.30.26.
- **Resultado:** 25 citas atribuidas a ocho culturistas; se retiraron del catálogo y respaldo offline las frases originales de Gymratik.
- **Fotos:** ocho retratos locales con crédito y enlace de licencia; los ocho retratos y el catálogo JS están incluidos en el precache offline.
- **Interfaz:** la fuente, el contexto, el crédito fotográfico y la imagen cambian juntos; la rotación evita repetir la misma cita en dos selecciones consecutivas.
- **Fuentes:** las entradas conservan URL HTTPS hacia publicaciones de Arnold Schwarzenegger, Los Angeles Times, Muscle & Fitness y Fitness.ee. Las citas en inglés se mantienen como extractos breves, con traducción al español.
- **Validación ejecutada:** `python -m unittest tests.routines.test_canonical_routines -q` — 92/92; `python scripts/e2e_routine_activity_check.py --quote-only` — OK, 25 citas, ocho autores y 100 visualizaciones de retratos verificadas en los tamaños probados; `python scripts/build_pwa_service_worker.py` — 224 recursos; `python scripts/validate_semver_policy.py` — OK.
- **Gate de release:** la primera corrida del SHA `3f8d4134c5703b86a1a7983a2dfe27c273a909df` pasó 12/13 módulos. El único fallo fue una expectativa E2E obsoleta que buscaba IndexedDB v7 en el acordeón de respaldo; la aplicación ya declaraba v8. Se corrigió la expectativa. La suite completa debe repetirse sobre el nuevo SHA antes de declarar el gate verde.
- **Repositorio:** `python scripts/validate_repository.py` — `VALIDATION_OK markdown=144`; baseline actualizado a 0.30.26 y huellas regeneradas.

La prueba de navegador cubre la rotación, la ausencia de repetición inmediata,
la coincidencia entre texto, autor y foto, el enlace de crédito, el respaldo
cuando falla la foto y el ajuste de la tarjeta en móvil. La validación no
representa una prueba física en Realme GT 6.
