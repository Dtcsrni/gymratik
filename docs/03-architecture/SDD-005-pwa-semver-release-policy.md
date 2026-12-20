# SDD-005 — Política SemVer de versiones y lanzamientos PWA

**Estado:** `Active`
**Versión:** `1.0`
**Fecha:** `2026-12-19`
**Requisitos:** `NFR-REL-003 · P0`
**Pruebas:** [TST-PWA-037](../05-quality/TDD-005-pwa-perfil-e2e.md)
**Diseño relacionado:** [SDD-004](SDD-004-generacion-validacion-publicacion-pwa.md), [ADR-019](adr/ADR-019-actualizacion-incremental-pwa.md)

## 1. Alcance

Esta política rige los lanzamientos publicados de Gymratik PWA. La versión
canónica está en `app-version.json`; `release-manifest.json`, `sw.js` y la
versión visible de portada se generan desde esa fuente. La numeración sigue
[Semantic Versioning 2.0.0](https://semver.org/).

Para Gymratik, el contrato público cubre los flujos visibles de entrenamiento,
las preferencias, el historial y la compatibilidad de progreso/respaldo local.
Los artefactos de la PWA se publican como una unidad.

## 2. Requisitos

### NFR-REL-003 · P0 — Versión y registro sincronizados

Toda versión estable usa `MAJOR.MINOR.PATCH`, sin prefijo ni sufijo. Cualquier
cambio en un recurso listado por `release-manifest.json` o en `sw.js` aumenta la
versión frente a la base de integración; cambios solo de pruebas/documentación
no la aumentan. Mientras `MAJOR` sea `0`, las versiones con funcionalidad
aumentan `MINOR` y reinician `PATCH`; las versiones solo correctivas aumentan
`PATCH`. La versión `1.0.0` declara estable el contrato público y usa
`### Stable` en el changelog. Desde `1.0.0`, se usa `PATCH` para correcciones
compatibles, `MINOR` para funciones compatibles y `MAJOR` para cambios
incompatibles (`### Breaking`). Cada aumento se documenta con fecha en
`CHANGELOG.md`; los cambios sin publicar permanecen en `Unreleased`.

**Criterios:** el generador sincroniza portada, `sw.js` y manifiesto; el
validador rechaza versiones inválidas o regresivas, cambios runtime sin
incremento, reinicios omitidos y changelog sin la sección/categoría adecuada.

## 3. Flujo

1. Clasificar el cambio por su efecto en el contrato público y elegir el
   incremento SemVer correspondiente.
2. Actualizar `app-version.json` y documentar el lanzamiento en
   `CHANGELOG.md`.
3. Regenerar artefactos con `python scripts/build_pwa_service_worker.py`; no
   editar manualmente `release-manifest.json`, `sw.js` ni la versión de portada.
4. Ejecutar `python scripts/validate_semver_policy.py --base-ref <ref>`, las
   pruebas de release y los validadores de repositorio/rutinas.
5. En CI, repetir la política contra la base del PR o el commit previo del push.
   El verificador de publicación comprueba después que GitHub Pages sirve ese
   mismo `version` y `buildId`.

El generador establece la identidad y consistencia de los artefactos; el
validador compara el lanzamiento contra su base y exige el registro SemVer.
La persona que prepara el release clasifica el cambio y selecciona el segmento;
la herramienta valida la categoría documentada, pero no puede deducir por sí
sola si un cambio visible es funcional, correctivo o incompatible.
