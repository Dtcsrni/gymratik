# Evidencia: catálogo de culturistas 0.32.0

- **Versión candidata:** Gymratik PWA 0.32.0.
- **Contenido:** 76 citas breves de diez culturistas. Se añadieron 11 citas verificadas de Mike Mentzer y Reg Park; el runtime no incluye frases originales de Gymratik.
- **Retratos añadidos:** Mike Mentzer, Qalamarchuk · CC0 1.0; Reg Park, Crazybrain89 · CC BY-SA 4.0. Ambos archivos locales figuran en el aviso de atribución y el precache PWA.
- **Fuentes de las nuevas citas:** [Mike Mentzer, A Day with Mike Mentzer](https://mikementzer.org/a-day-with-mike-mentzer/), [Mike Mentzer, As the Body Changes](https://mikementzer.org/as-the-body-changes-training-requirements-change-sticking-points-are-not-inevitable/), [Reg Park, A Hercules for Our Time](https://www.regpark.net/reg-park-a-hercules-for-our-time/) y [The Reg Park Way to Serious Size and Strength](https://archive.t-nation.com/training/the-reg-park-way-to-serious-size-and-strength/).
- **Validación ejecutada:** `python scripts/build_fitness_quotes_js.py` — `QUOTES_JS_OK quotes=76 bodybuilders=10 authors=10 bytes=40462`; `python -m unittest tests.routines.test_canonical_routines tests.test_service_worker -q` — 119/119; `python -m unittest tests.test_ux_ui_release_suite -q` — 8/8; `python scripts/e2e_routine_activity_check.py --quote-only` — `E2E_QUOTE_OK`, 76 citas, 10 autores y 304 verificaciones de retrato en 320, 360, 412 y 530 px.
- **Precarga:** `python scripts/build_pwa_service_worker.py` — `PWA_SERVICE_WORKER_OK resources=248`; comprobación unitaria confirma que las diez fotos del catálogo están en caché offline.
- **SemVer:** `python scripts/validate_semver_policy.py --base-ref origin/main` — `SEMVER_POLICY_OK version=0.32.0`.
- **Suite integral UX/UI:** `python scripts/ux_ui_release_suite.py --output-dir E:\Mantenimiento-Tezkatli\scratch\Gymratik\ux-ui-release-0.32.0-final-a31fce --budget-seconds 1800` — `UX_UI_RELEASE_SUITE_OK`, 13/13 módulos, 1 259.40 s, Chromium 149.0.7827.55 y Playwright 1.61.0. Candidato exacto: SHA `d4232a6bf754cd1922f5a2ed6ba413f5ca10c92b`.
- **Repositorio y política de versión:** `python scripts/validate_repository.py` — `VALIDATION_OK markdown=156`; `python scripts/validate_semver_policy.py --base-ref origin/main` — `SEMVER_POLICY_OK version=0.32.0`.
- **Pendiente:** la prueba física y consumo de batería en Realme GT 6 no se han validado.

Las fotos de Commons se descargaron desde sus páginas de archivo y se conservaron sin editar. Sus licencias y créditos están en [Atribuciones de frases y retratos](../../08-operations/third-party-notices-fitness-quotes.md).
