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
| FUN-PWA-007 | RISK-004 | ADR-015 | TST-PWA-029 | Partial |
| FUN-PWA-008 | RISK-011 | SDD-004 | TST-PWA-030 | Partial |
| FUN-PWA-009 | RISK-011 | ADR-019 | TST-PWA-031 | Partial |
| FUN-PWA-010 | RISK-011 | ADR-017 | TST-PWA-032 | Partial |
| FUN-PWA-011 | RISK-011 | ADR-019 | TST-PWA-033 | Partial |
| FUN-PWA-012 | RISK-011 | ADR-019 | TST-PWA-034 | Partial |
| FUN-PWA-013 | RISK-004, RISK-011 | ADR-020 | TST-PWA-035 | Partial |
| FUN-PWA-014 | RISK-011 | ADR-026 | TST-PWA-036 | Partial |
| FUN-PWA-015 | RISK-011 | SDD-004 | TST-PWA-039 | Implemented; CI validation pending |
| FUN-PRO-001 | RISK-004 | ADR-013 | TST-PRO-001 | Partial |
| FUN-PRO-002 | RISK-004, RISK-014 | ADR-015 | TST-PRO-002 | Partial |
| FUN-PRO-003 | RISK-004 | ADR-013 | TST-PRO-003 | Partial |
| FUN-PRO-004 | RISK-014 | ADR-015 | TST-PRO-004 | Partial |
| FUN-PRO-005 | RISK-011 | ADR-013 | TST-PRO-005 | Partial |
| FUN-PRO-006 | RISK-004 | ADR-013 | TST-PRO-006 | Partial |
| FUN-PRO-007 | RISK-004 | ADR-013 | TST-PRO-007 | Partial |
| FUN-PRO-008 | RISK-004 | ADR-014 | TST-PRO-008 | Partial |
| FUN-PRO-009 | RISK-004 | ADR-014 | TST-PRO-009 | Partial |
| FUN-PRO-010 | RISK-004 | ADR-014 | TST-PRO-010 | Partial |
| FUN-PRO-011 | RISK-003 | ADR-015 | TST-PRO-011 | Partial |
| FUN-PRO-012 | RISK-004 | ADR-014 | TST-PRO-012 | Partial |
| FUN-PRO-013 | RISK-004 | ADR-014 | TST-PRO-013 | Partial |
| FUN-PRO-014 | RISK-004 | ADR-013 | TST-PRO-014 | Partial |
| FUN-PRO-015 | RISK-004 | SDD-004 | TST-PRO-015 | Partial |
| FUN-PRO-016 | RISK-004, RISK-014 | SDD-004, ADR-015 | TST-PRO-016 | Partial |
| FUN-PRO-017 | RISK-014 | SDD-004, ADR-013 | TST-PRO-017 | Partial |
| FUN-PRO-018 | RISK-014 | ADR-018 | TST-PRO-018 | Partial |
| FUN-PRO-019 | RISK-014 | ADR-018 | TST-PRO-019 | Partial |
| FUN-PRO-020 | RISK-004 | SDD-004 | TST-PRO-020 | Verified (synthetic mobile; physical/public pending) |
| FUN-PRO-021 | RISK-004 | SDD-004 | TST-PRO-021 | Implemented (static contract; visual mobile pending) |
| FUN-PRO-022 | RISK-004 | SDD-001 | TST-PRO-022 | Partial |
| FUN-TRN-010 | RISK-004 | SDD-001 | TST-TRN-010 | Partial |
| FUN-TRN-011 | RISK-004 | SDD-001 | TST-TRN-011 | Partial |
| FUN-TRN-012 | RISK-004 | SDD-001 | TST-TRN-012 | Partial |
| FUN-TRN-013 | RISK-004 | SDD-001 | TST-TRN-013 | Partial |
| FUN-TRN-014 | RISK-004 | SDD-001 | TST-TRN-014 | Partial |
| FUN-TRN-015 | RISK-004 | SDD-001 | TST-CAN-005 | Partial |
| FUN-TRN-016 | RISK-004, RISK-014 | SDD-001 | TST-CAN-006 | Partial (cardio timing unit verified; browser E2E pending) |
| FUN-TRN-017 | RISK-004, RISK-014 | SDD-003 | TST-MED-007, E2E de rutinas | Verified (local synthetic; physical/public pending) |
| FUN-TRN-018 | RISK-004 | SDD-001 | TST-CAN-008, TST-PRO-017, TST-UX-001 | Verified (4-day synthetic E2E; physical device pending) |
| FUN-TRN-019 | RISK-004 | SDD-001 | TST-CAN-009, TST-UX-001 | Implemented (local static; browser interaction pending) |
| FUN-TRN-020 | RISK-004 | SDD-001, ADR-015 | TST-CAN-010, TST-PWA-013 | Implemented (local static; browser interaction pending) |
| FUN-TRN-021 | RISK-004 | SDD-001 | TST-TRN-021 | Implemented (synthetic browser validation pending) |
| FUN-TRN-022 | RISK-004 | SDD-001 | TST-TRN-022 | Implemented (static contract; mobile interaction pending) |
| FUN-TRN-023 | RISK-004 | SDD-001 | TST-TRN-023 | Implemented (static contract; mobile timer interaction pending) |
| FUN-TRN-024 | RISK-004 | SDD-001 | TST-TRN-024 | Verified (4-day synthetic E2E; physical device pending) |
| FUN-TRN-025 | RISK-004 | SDD-001 | TST-TRN-025 | Verified (4-day synthetic E2E; physical device pending) |
| FUN-TRN-026 | RISK-004 | SDD-001 | TST-TRN-026 | Implemented; 4-day synthetic browser E2E passed; physical device check pending |
| FUN-TRN-027 | RISK-004 | SDD-001 | TST-TRN-027 | Implemented; 28 exercise labels verified in 4-day synthetic E2E; physical device check pending |
| NFR-PRF-001 | RISK-004, RISK-011 | SDD-004 | TST-PERF-001, [auditoría 2026-12-04](../05-quality/evidence/performance-audit-2026-12-04.md) | Parcial; estático aprobado, navegador/dispositivo pendiente |
| NFR-REL-001 | RISK-004 | ADR-013, ADR-015 | TST-PWA-012 | Partial |
| NFR-REL-002 | RISK-004 | ADR-015 | TST-PWA-013 | Partial |
| NFR-REL-003 | RISK-011 | SDD-005 | TST-PWA-037, TST-PWA-038 | Implemented; CI validation pending |
| NFR-AVA-001 | RISK-011 | ADR-017 | TST-PWA-014 | Partial; navegador físico pendiente |
| NFR-REC-001 | RISK-014 | ADR-015 | TST-PWA-015 | Partial |
| NFR-SEC-002 | RISK-003 | SDD-004 | TST-PWA-020 | Partial |
| NFR-SEC-003 | RISK-003 | ADR-015 | TST-PWA-021 | Partial |
| NFR-PRI-001 | RISK-010 | SDD-004 | TST-PWA-022 | Partial |
| NFR-PRI-002 | RISK-010 | SDD-004 | TST-PWA-023 | Partial |
| NFR-PRI-003 | RISK-010 | ADR-015 | TST-PWA-024 | Partial |
| NFR-USA-001 | RISK-004 | ADR-014 | TST-PWA-025 | Partial |
| NFR-USA-002 | RISK-004 | SDD-004 | TST-PWA-026 | Partial |
| NFR-MAI-002 | RISK-011 | SDD-004 | TST-PWA-027 | Partial |
| NFR-COM-001 | RISK-004 | ADR-015 | TST-PWA-028 | Partial |

## Diseños y pruebas activos

| Diseño | Alcance | Prueba/evidencia | Estado |
|---|---|---|---|
| SDD-001 · Rutinas canónicas | Cuatro rutinas y contratos compartidos | [TDD-002](../05-quality/TDD-002-integridad-rutinas-canonicas.md), [E2E v2 por día](../05-quality/evidence/routine-v2-e2e-2026-10-27.json), [evidencia histórica por ejercicio/serie](../05-quality/evidence/pwa-exercise-verification-2026-10-09.md) | Verified (v2 functional local synthetic; responsive/offline/physical/public pending) |
| SDD-003 · Medios y procedencia | Recursos visuales locales de rutinas | [TDD-004](../05-quality/TDD-004-medios-formato-y-correspondencia.md), [evidencia visual](../05-quality/evidence/pwa-exercise-verification-2026-10-09.md) | PWA runtime verified; provenance pending |
| [SDD-004](../03-architecture/SDD-004-generacion-validacion-publicacion-pwa.md) · PWA local/offline | FUN-PWA-*, FUN-PRO-*, FUN-TRN-010..014 y NFR activos | [TDD-005](../05-quality/TDD-005-pwa-perfil-e2e.md) | In progress |
| [SDD-005](../03-architecture/SDD-005-pwa-semver-release-policy.md) · versión y changelog SemVer | NFR-REL-003 | [TDD-005](../05-quality/TDD-005-pwa-perfil-e2e.md), `scripts/validate_semver_policy.py` | Implemented; CI validation pending |

Los diseños Android, sincronización de backend, nutrición/IA e integraciones permanecen diferidos; consulta [DEFERRED_SCOPE.md](../01-requirements/DEFERRED_SCOPE.md). Los ADR históricos se conservan como decisiones previas, no amplían el alcance activo.
