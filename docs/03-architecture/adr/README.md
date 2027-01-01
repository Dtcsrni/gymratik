# Architecture Decision Records

Estados documentales: `Proposed`, `Accepted`, `Superseded`, `Rejected`.
Los ADR 002 y 003 definen la base aprobada del cliente Android, cuyo alcance funcional
se limita al port PWA del SRS y la matriz de migración. Servidor, nutrición, IA
e integraciones quedan diferidos.

| ADR | Decisión | Estado |
|---|---|---|
| [ADR-001](ADR-001-monorepo.md) | Monorepo | Accepted |
| [ADR-002](ADR-002-native-android.md) | Android nativo y stack estable | Accepted |
| [ADR-003](ADR-003-local-first.md) | Persistencia local, importación y respaldo cifrado Android | Accepted |
| [ADR-004](ADR-004-transactional-outbox.md) | Outbox transaccional | Diferido |
| [ADR-005](ADR-005-tezkatli-modular-monolith.md) | Monolito modular Tezkatli | Diferido |
| [ADR-006](ADR-006-ai-drafts.md) | IA produce borradores | Diferido |
| [ADR-007](ADR-007-food-provenance.md) | Procedencia nutricional | Diferido |
| [ADR-008](ADR-008-private-network.md) | Red privada | Diferido |
| [ADR-009](ADR-009-model-governance.md) | Gobierno de modelos | Diferido |
| [ADR-010](ADR-010-health-connect.md) | Health Connect como adaptador | Diferido |
| [ADR-011](ADR-011-backup.md) | Respaldo de servicios | Diferido |
| [ADR-012](ADR-012-zepp-poc.md) | Zepp condicionado por PoC | Diferido |
| [ADR-013](ADR-013-perfil-local-y-respaldo-pwa.md) | Perfil local, historial y respaldo de la PWA | Superseded |
| [ADR-014](ADR-014-progresion-e-horarios-locales-pwa.md) | Progresión, días habituales y avisos locales de la PWA | Superseded |
| [ADR-015](ADR-015-base-local-v3-exclusiva.md) | Uso exclusivo de la base local y respaldos v3 | Accepted |
| [ADR-016](ADR-016-actualizacion-segura-pwa.md) | Inicio y actualización segura de la PWA | Superseded |
| [ADR-017](ADR-017-politica-de-actualizacion-y-cache-pwa.md) | Política de actualización, red y caché acotada de la PWA | Superseded |
| [ADR-018](ADR-018-retencion-manual-de-datos-pwa.md) | Retención manual de datos y archivo semanal | Accepted |
| [ADR-019](ADR-019-actualizacion-incremental-pwa.md) | Versionado explícito y actualización incremental verificable de la PWA | Superseded |
| [ADR-020](ADR-020-rollback-de-actualizacion-pwa.md) | Estabilización y rollback seguro de actualizaciones PWA | Accepted |
| [ADR-026](ADR-026-verificacion-de-publicacion-pwa.md) | Verificación automática del lanzamiento servido por GitHub Pages | Accepted |
| [ADR-027](ADR-027-modo-pantalla-oled-y-lite-pwa.md) | Preferencia de pantalla OLED y modo Lite de la PWA | Accepted |
| [ADR-028](ADR-028-indexeddb-v4-session-persistence.md) | Persistencia de sesión diaria y migración transaccional local | Accepted |
| [ADR-029](ADR-029-indexeddb-v5-bounded-queries.md) | Consultas acotadas e índice de historial en IndexedDB v5 | Accepted |
| [ADR-030](ADR-030-tokens-visuales-compartidos-pwa.md) | Tokens visuales compartidos para superficies, estados y foco PWA | Accepted |
| [ADR-031](ADR-031-lectura-acotada-del-dashboard.md) | Lectura acotada del dashboard local | Superseded |
| [ADR-032](ADR-032-resumen-transaccional-de-sesiones-del-dashboard.md) | Resumen transaccional de sesiones del dashboard | Accepted |
| [ADR-033](ADR-033-indexeddb-startedat-recommendation-window.md) | Índice por inicio para la ventana de recomendaciones | Accepted |
| [ADR-034](ADR-034-indexeddb-versionchange-across-tabs.md) | Recuperación accesible al cambiar IndexedDB entre pestañas | Accepted |
| [ADR-035](ADR-035-indexeddb-v8-compact-recommendation-summary.md) | Proyección compacta de sesiones para recomendaciones de portada | Accepted |
| [ADR-036](ADR-036-evaluacion-react-bits.md) | Evaluación de React Bits para la PWA | Accepted |

## Plantilla

```text
# ADR-NNN — Título
Estado, fecha, contexto, decisión, consecuencias, alternativas, evidencia.
```
