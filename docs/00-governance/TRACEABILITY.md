# Trazabilidad del alcance activo PWA

Cada requisito funcional/no funcional del SRS aparece una sola vez. `Partial` indica que hay implementación o pruebas incompletas; no demuestra conformidad total. `Planned` indica que falta evidencia ejecutada.

| Requisito | Riesgo | Diseño/ADR | Prueba o evidencia | Estado |
|---|---|---|---|---|
| FUN-PWA-001 | RISK-011 | ADR-019 | TST-PWA-001 | Partial |
| FUN-PWA-002 | RISK-011 | ADR-019 | TST-PWA-002 | Partial |
| FUN-PWA-003 | RISK-011 | ADR-017 | TST-PWA-003 | Partial |
| FUN-PWA-004 | RISK-011 | ADR-019 | TST-PWA-004 | Partial |
| FUN-PWA-005 | RISK-011 | ADR-019 | TST-PWA-005 | Partial |
| FUN-PWA-006 | RISK-011 | ADR-016 | TST-PWA-006 | Partial |
| FUN-PWA-007 | RISK-004, RISK-014 | ADR-015, ADR-028 | TST-PWA-029 | Partial |
| FUN-PWA-008 | RISK-011 | SDD-004 | TST-PWA-030 | Partial |
| FUN-PWA-009 | RISK-011 | ADR-019 | TST-PWA-031 | Partial |
| FUN-PWA-010 | RISK-011 | ADR-017 | TST-PWA-032 | Partial |
| FUN-PWA-011 | RISK-011 | ADR-019 | TST-PWA-033 | Partial |
| FUN-PWA-012 | RISK-011 | ADR-019 | TST-PWA-034 | Partial |
| FUN-PWA-013 | RISK-004, RISK-011 | ADR-020 | TST-PWA-035 | Partial |
| FUN-PWA-014 | RISK-011 | ADR-026 | TST-PWA-036 | PWA 0.30.29 publicada y verificada en run #121; manifiesto y 223 rutas precargadas respondieron HTTP 200 |
| FUN-PWA-015 | RISK-011 | SDD-004 | TST-PWA-039 | Implemented; CI validation pending |
| FUN-PRO-001 | RISK-004 | ADR-013 | TST-PRO-001 | Verificado: IndexedDB conserva campos; Chromium local confirma guardado accesible in situ; store runtime rechaza fechas imposibles/futuras, acepta año bisiesto y conserva el perfil válido |
| FUN-PRO-002 | RISK-004, RISK-014 | ADR-015, ADR-028, ADR-029, ADR-034 | TST-PRO-002, TST-PRO-025 | Upgrade, rollback y E2E local de dos pestañas verificados; actualización PWA instalada pendiente |
| FUN-PRO-003 | RISK-004 | ADR-013, ADR-029 | TST-PRO-003 | Etiquetas de activa, completa, parcial, abandonada, editada y expirada cubiertas por E2E local; publicación física pendiente |
| FUN-PRO-004 | RISK-014 | ADR-015, ADR-028 | TST-PRO-004, TST-PWA-015 | Parcial; preview validado antes de confirmar, conteos y errores accesibles verificados en Chromium local; restauración de release pendiente |
| FUN-PRO-005 | RISK-011 | ADR-013 | TST-PRO-005 | Partial |
| FUN-PRO-006 | RISK-004 | ADR-013 | TST-PRO-006 | Partial |
| FUN-PRO-007 | RISK-004 | ADR-013 | TST-PRO-007 | Partial |
| FUN-PRO-008 | RISK-004 | ADR-014 | TST-PRO-008 | Partial |
| FUN-PRO-009 | RISK-004 | ADR-014 | TST-PRO-009 | Partial |
| FUN-PRO-010 | RISK-004 | ADR-014 | TST-PRO-010 | Partial |
| FUN-PRO-011 | RISK-003 | ADR-015 | TST-PRO-011 | Partial |
| FUN-PRO-012 | RISK-004, RISK-014 | ADR-014, ADR-028 | TST-PRO-012, TST-PRO-025 | Partial |
| FUN-PRO-013 | RISK-004 | ADR-014 | TST-PRO-013 | Partial |
| FUN-PRO-014 | RISK-004 | ADR-013 | TST-PRO-014 | Partial |
| FUN-PRO-015 | RISK-004 | SDD-004 | TST-PRO-015 | Ventana analítica de 65 frente a lista de 50 y rótulo dinámico verificados por E2E local; publicación física pendiente |
| FUN-PRO-016 | RISK-004, RISK-014 | SDD-004, ADR-015, ADR-028 | TST-PRO-016, TST-PRO-025 | Partial |
| FUN-PRO-017 | RISK-014 | SDD-004, ADR-013, ADR-028 | TST-PRO-017 | Partial |
| FUN-PRO-018 | RISK-014 | ADR-018, ADR-028 | TST-PRO-018, TST-PRO-025 | Partial |
| FUN-PRO-019 | RISK-014 | ADR-018 | TST-PRO-019 | Partial |
| FUN-PRO-020 | RISK-004 | SDD-004 | TST-PRO-020 | Verified (synthetic mobile; physical/public pending) |
| FUN-PRO-021 | RISK-004 | SDD-004 | TST-PRO-021 | Implemented (static contract; visual mobile pending) |
| FUN-PRO-022 | RISK-004 | SDD-001 | TST-PRO-022 | Partial |
| FUN-PRO-023 | RISK-004, RISK-011 | ADR-027 | TST-PRO-023, TST-PERF-001 | Partial; medición física pendiente |
| FUN-PRO-024 | RISK-004 | SDD-004 | TST-PRO-024 | Implemented; navegador móvil pendiente |
| FUN-PRO-025 | RISK-004, RISK-014 | ADR-028, ADR-029, ADR-032, ADR-033, ADR-035 | TST-PRO-025 | Upgrade v7→v8, proyección compacta, rollback/importación y reintento entre pestañas verificados en E2E local; PWA instalada y GT 6 pendientes |
| FUN-TRN-010 | RISK-004 | SDD-001 | TST-TRN-010 | Partial |
| FUN-TRN-011 | RISK-004 | SDD-001 | TST-TRN-011 | Partial |
| FUN-TRN-012 | RISK-004 | SDD-001 | TST-TRN-012 | Partial |
| FUN-TRN-013 | RISK-004, RISK-014 | SDD-001, ADR-028 | TST-TRN-013, TST-PRO-025 | Partial |
| FUN-TRN-014 | RISK-004 | SDD-001 | TST-TRN-014 | Partial |
| FUN-TRN-015 | RISK-004 | SDD-001 | TST-CAN-005 | Partial |
| FUN-TRN-016 | RISK-004, RISK-014 | SDD-001 | TST-CAN-006 | Partial (cardio timing unit verified; browser E2E pending) |
| FUN-TRN-017 | RISK-004, RISK-014 | SDD-003 | TST-MED-007, E2E de rutinas | Verified (local synthetic; physical/public pending) |
| FUN-TRN-018 | RISK-004 | SDD-001 | TST-CAN-008, TST-PRO-017, TST-UX-001 | Verified in Chromium mobile keyboard E2E (4 days); physical device pending |
| FUN-TRN-019 | RISK-004 | SDD-001 | TST-CAN-009, TST-UX-001 | Implemented (local static; browser interaction pending) |
| FUN-TRN-020 | RISK-004 | SDD-001, ADR-015 | TST-CAN-010, TST-PWA-013 | Implemented (local static; browser interaction pending) |
| FUN-TRN-021 | RISK-004 | SDD-001 | TST-TRN-021 | Implemented (synthetic browser validation pending) |
| FUN-TRN-022 | RISK-004 | SDD-001 | TST-TRN-022 | Implemented (static contract; mobile interaction pending) |
| FUN-TRN-023 | RISK-004 | SDD-001 | TST-TRN-023 | Implemented (static contract; mobile timer interaction pending) |
| FUN-TRN-024 | RISK-004 | SDD-001 | TST-TRN-024 | Verified (4-day synthetic E2E; physical device pending) |
| FUN-TRN-025 | RISK-004 | SDD-001 | TST-TRN-025 | Verified (4-day synthetic E2E; physical device pending) |
| FUN-TRN-026 | RISK-004 | SDD-001 | TST-TRN-026 | Implemented; 4-day synthetic browser E2E passed; physical device check pending |
| FUN-TRN-027 | RISK-004 | SDD-001 | TST-TRN-027 | Implemented; 28 exercise labels verified in 4-day synthetic E2E; physical device check pending |
| NFR-PRF-001 | RISK-004, RISK-011 | SDD-004 | TST-PERF-001, TST-PERF-007, [auditoría de batería y energía](../05-quality/ENERGY_OPTIMIZATION_AUDIT.md) | 0.31.1 externaliza 24 imágenes embebidas de Día 1–2 y reduce 19.20 % la mediana del recomendador en 10,000 filas sintéticas con salidas idénticas; ver [medios](../05-quality/evidence/inline-routine-images-0.31.0-2026-12-31.md) y [algoritmo](../05-quality/evidence/recommendation-profile-cache-0.31.1-2026-12-31.md); batería física pendiente |
| NFR-PRF-002 | RISK-004, RISK-011 | SDD-004, ADR-029, ADR-032 | TST-PERF-002, TST-PERF-004, TST-PERF-005, TST-PERF-006 | Snapshot de portada en una transacción y respuesta fuera de orden cubiertos por pruebas runtime; expiración atómica, consultas acotadas, reutilización del análisis del historial y ventanas del recomendador en una pasada verificadas; GT 6 físico pendiente |
| NFR-PRF-003 | RISK-011 | ADR-027 | TST-PERF-003 indicadores finitos y ciclos decorativos acotados | Verificado en Chromium local: cuatro rutinas y seis vistas; feedback de cuenta regresiva/gesto preservado; consumo físico pendiente |
| NFR-REL-001 | RISK-004, RISK-014 | ADR-013, ADR-015, ADR-028 | TST-PWA-012, TST-PRO-025 | Partial |
| NFR-REL-002 | RISK-004 | ADR-015 | TST-PWA-013 | Partial |
| NFR-REL-003 | RISK-011 | SDD-005 | TST-PWA-037, TST-PWA-038 | 0.30.29 SemVer validado localmente; publicación verificada en run #121; gate UX/UI 13/13 pasó en CI run #24 con progreso accesible de actualización; GT 6 físico pendiente |
| NFR-AVA-001 | RISK-011 | ADR-017 | TST-PWA-014 | E2E offline de 0.30.29 pasó para paquete y rutas profundas; verificación en navegador instalado pendiente |
| NFR-REC-001 | RISK-014 | ADR-015, ADR-028 | TST-PWA-015 | Partial |
| NFR-SEC-002 | RISK-003 | SDD-004 | TST-PWA-020 | Partial |
| NFR-SEC-003 | RISK-003 | ADR-015 | TST-PWA-021 | Partial |
| NFR-PRI-001 | RISK-010 | SDD-004 | TST-PWA-022 | Partial |
| NFR-PRI-002 | RISK-010 | SDD-004 | TST-PWA-023 | Partial |
| NFR-PRI-003 | RISK-010 | ADR-015 | TST-PWA-024 | Partial |
| NFR-USA-001 | RISK-004 | ADR-014 | TST-PWA-025 | Partial |
| NFR-USA-002 | RISK-004 | SDD-004 | TST-PWA-026 | Partial |
| NFR-USA-003 | RISK-004, RISK-011 | ADR-030, SDD-004 | TST-PWA-040 | Verificado con contraste automatizado y Chromium local; OLED físico pendiente |
| NFR-USA-004 | RISK-004 | SDD-001 | TST-TRN-028 | Verificado: fallback y contador dinámico coinciden en cuatro días; 90 pruebas canónicas y Chromium local aprobados |
| NFR-USA-005 | RISK-004 | ADR-030 | TST-PWA-041 | Verificado en cuatro rutinas a 390×844; destino de calentamiento y movimiento reducido comprobados |
| NFR-USA-006 | RISK-004 | SDD-004 | TST-PWA-042, TST-UX-002 | Zoom bloqueado en contrato estático y en E2E de seis vistas; el control positivo de pellizco funciona; validación física pendiente |
| NFR-USA-007 | RISK-004, RISK-011 | SDD-004 | TST-PWA-043 | Disclosure accesible describe criterios, fallback y límites del algoritmo de cargas; E2E Chromium aprobado; evaluación con usuario pendiente |
| NFR-USA-008 | RISK-004, RISK-011 | SDD-004 | TST-UX-002 | 0.31.1 pasó 13/13 localmente en 1 276.57 s; cubre seis vistas, zoom, responsividad, cuatro rutinas, IndexedDB, Lite y offline. 0.32.0 amplía catálogo a 76 citas y 10 autores; E2E de frases verificado, gate integral nuevo pendiente. GT 6 físico pendiente. Ver [evidencia de citas](../05-quality/evidence/bodybuilder-quotes-0.32.0-2026-12-31.md) y [gate anterior](../05-quality/evidence/ux-ui-release-0.31.1-2026-12-31.md) |
| NFR-MAI-002 | RISK-011 | SDD-004 | TST-PWA-027 | Partial |
| NFR-COM-001 | RISK-004, RISK-014 | ADR-015, ADR-028 | TST-PWA-028, TST-PWA-029 | Partial |
| FUN-AND-001 | RISK-004 | ADR-002 | TST-AND-001 | not-run |
| FUN-AND-002 | RISK-004 | ADR-002 | TST-AND-002 | not-run |
| FUN-AND-003 | RISK-004 | ADR-002 | TST-AND-003 | not-run |
| FUN-AND-004 | RISK-004, RISK-014 | ADR-003 | TST-AND-004 | not-run |
| FUN-AND-005 | RISK-004, RISK-014 | ADR-003 | TST-AND-005 | not-run |
| FUN-AND-006 | RISK-004 | ADR-002 | TST-AND-006 | not-run |
| FUN-AND-007 | RISK-004, RISK-014 | ADR-003 | TST-AND-007 | not-run |
| FUN-AND-008 | RISK-004, RISK-014 | ADR-003 | TST-AND-008 | not-run |
| FUN-AND-009 | RISK-004, RISK-014 | ADR-003 | TST-AND-009 | not-run |
| FUN-AND-010 | RISK-014 | ADR-003 | TST-AND-010 | not-run |
| FUN-AND-011 | RISK-014 | ADR-003 | TST-AND-011 | not-run |
| FUN-AND-012 | RISK-004 | ADR-002 | TST-AND-012 | not-run |
| FUN-AND-013 | RISK-011 | ADR-002 | TST-AND-013 | not-run |
| NFR-AND-001 | RISK-011 | ADR-002 | TST-AND-014 | not-run |
| NFR-AND-002 | RISK-014 | ADR-003 | TST-AND-015 | not-run |
| NFR-AND-003 | RISK-014 | ADR-003 | TST-AND-016 | not-run |
| NFR-AND-004 | RISK-011 | ADR-002 | TST-AND-017 | not-run |
| NFR-AND-005 | RISK-004, RISK-011 | ADR-002 | TST-AND-018 | not-run |
| NFR-AND-006 | RISK-004 | ADR-002 | TST-AND-019 | not-run |
| NFR-AND-007 | RISK-003, RISK-014 | ADR-003 | TST-AND-020 | not-run |

## Diseños y pruebas activos

| Diseño | Alcance | Prueba/evidencia | Estado |
|---|---|---|---|
| SDD-001 · Rutinas canónicas | Cuatro rutinas y contratos compartidos | [TDD-002](../05-quality/TDD-002-integridad-rutinas-canonicas.md), [E2E v2 por día](../05-quality/evidence/routine-v2-e2e-2026-10-27.json), [evidencia histórica por ejercicio/serie](../05-quality/evidence/pwa-exercise-verification-2026-10-09.md) | Verified (v2 functional local synthetic; responsive/offline/physical/public pending) |
| SDD-003 · Medios y procedencia | Recursos visuales locales de rutinas | [TDD-004](../05-quality/TDD-004-medios-formato-y-correspondencia.md), [evidencia visual](../05-quality/evidence/pwa-exercise-verification-2026-10-09.md) | PWA runtime verified; provenance pending |
| [SDD-004](../03-architecture/SDD-004-generacion-validacion-publicacion-pwa.md) · PWA local/offline | FUN-PWA-*, FUN-PRO-*, FUN-TRN-010..014 y NFR activos | [TDD-005](../05-quality/TDD-005-pwa-perfil-e2e.md) | In progress |
| [SDD-005](../03-architecture/SDD-005-pwa-semver-release-policy.md) · versión y changelog SemVer | NFR-REL-003 | [TDD-005](../05-quality/TDD-005-pwa-perfil-e2e.md), `scripts/validate_semver_policy.py` | Implemented; CI validation pending |
| [ADR-002](../03-architecture/adr/ADR-002-native-android.md) · cliente Android nativo | FUN-AND-001..013, NFR-AND-001, NFR-AND-004..006 | [ANDROID_MIGRATION_MATRIX.md](../05-quality/ANDROID_MIGRATION_MATRIX.md) | Architecture accepted; implementation not-run |
| [ADR-003](../03-architecture/adr/ADR-003-local-first.md) · datos Android locales | FUN-AND-004..011, NFR-AND-002..003, NFR-AND-007 | [ANDROID_MIGRATION_MATRIX.md](../05-quality/ANDROID_MIGRATION_MATRIX.md) | Architecture accepted; implementation not-run |

El port de funciones PWA a Android ya está activo según `FUN-AND-*` y `NFR-AND-*`; el backend remoto, nutrición/IA e integraciones permanecen diferidos. Los ADR históricos conservan decisiones anteriores y no amplían por sí solos el alcance.
