# SDD-004 — Generación, ejecución y publicación de la PWA

**Estado:** `In progress`
**Versión:** `0.5`
**Fecha:** `2026-12-30`
**TDD asociado:** [TDD-005](../05-quality/TDD-005-pwa-perfil-e2e.md)
**Decisiones:** [ADR-013](adr/ADR-013-perfil-local-y-respaldo-pwa.md), [ADR-014](adr/ADR-014-progresion-e-horarios-locales-pwa.md), [ADR-015](adr/ADR-015-base-local-v3-exclusiva.md), [ADR-016](adr/ADR-016-actualizacion-segura-pwa.md), [ADR-017](adr/ADR-017-politica-de-actualizacion-y-cache-pwa.md), [ADR-028](adr/ADR-028-indexeddb-v4-session-persistence.md), [ADR-030](adr/ADR-030-tokens-visuales-compartidos-pwa.md)

## 1. Propósito y alcance

Describe la PWA estática: portada, cuatro rutinas canónicas, progreso/perfil
local, instalación/actualización y recursos offline. No define servicios ni
integraciones externas.

El alcance verificable es `FUN-PWA-001..015`, `FUN-PRO-001..025` y
`FUN-TRN-010..027`. Los datos se guardan localmente y el único traslado manual
de datos personales es el respaldo JSON v4 confirmado por el usuario; se acepta
la importación compatible de respaldos v3.

## 2. Componentes y responsabilidades

| Componente | Responsabilidad | Datos persistentes |
|---|---|---|
| `index.html` | Shell, splash, preferencias de red, perfil/estadísticas, navegación y avisos | No escribe directamente series |
| HTML canónicos (Días 1–4) | Prescripción, calentamiento, temporización, una acción de serie y captura de rendimiento | Publica y restaura estado por `progress-store.js`; no persiste snapshots operativos en `localStorage` |
| `progress-store.js` | API local, esquema IndexedDB v8, perfil, sesiones, resúmenes compactos de dashboard/análisis, actividad, archivo, migración legacy y respaldo | IndexedDB; sesiones fuente y proyección analítica compacta transaccional; índices por fecha para historial y análisis; restauración por clave; lee `localStorage` solo durante migración heredada |
| `install-gate.js` | Identificar modo instalado; restringir lectura/escritura de perfil y progreso | Preferencia local de cierre de invitación |
| `sw.js` | Instalar inventario, cache-first, progreso, versión completa, actualización diferida y limpieza acotada | Cachés `entrenamiento-pwa-*`, separadas del historial |
| `scripts/build_pwa_service_worker.py` | Generar el inventario esencial reproducible | Reescribe únicamente el artefacto generado `sw.js` |
| `scripts/build_optimized_media.py` | Crear derivados WebP con verificación de fidelidad y temporalidad | Solo añade sidecars aprobados; nunca modifica fuentes |
| `ui-system.css` | Tokens visuales y aliases compartidos para lienzo, superficies, estados, foco y movimiento | Ninguno; preferencias Lite se resuelven por variables de `display-mode.css` |

## 3. Flujos y estados

### 3.1 Inicio y red

```text
Abrir shell ─┬─ migrar legacy si existe; inicializar IndexedDB v8 y renderizar estado local
             └─ consultar SW/versión ─ permiso de red ─ precache opcional
```

La lectura local no depende de la red. El splash separa ese estado del estado
de descarga, anuncia solo conteos medibles y no publica bytes de transferencia
estimados como si fueran medidos. La autorización `ask` es temporal a la
apertura; `always` y `wifi` son preferencias locales. La detección Wi‑Fi es
best-effort: si el navegador no expone el tipo, se difiere la descarga.

### 3.2 Actualización offline

```text
versión activa completa (A)
        │ instalar nueva (B) en caché aislada
        ├─ fallo/cuota/interrupción → eliminar B parcial; conservar A y datos
        └─ inventario completo → marcar B completa; esperar apertura segura
                                 → activar B y limpiar cachés Gymratik antiguas
```

Solo el worker declara completa una caché después de guardar el inventario
generado. Una instalación incompleta no sustituye la versión completa previa.
La limpieza se limita a cachés de Gymratik; las reglas de inclusión de medios
dependen del inventario actual.

### 3.2.1 Derivados de medios

`scripts/build_optimized_media.py` examina solo medios raster publicados en el
`release-manifest.json`. Los PNG pueden convertirse a WebP lossless si las
dimensiones, píxeles y canal alfa son idénticos; los GIF animados se recodifican
a WebP con calidad 98 y método 3, y solo se aceptan cuando todos los fotogramas
superan PSNR 42 dB, conservan dimensiones, orden, duración, bucle y canal alfa,
y el resultado es menor. Los WebP estáticos se ensayan a calidad 100 y método
3 bajo el mismo umbral; los WebP animados y formatos no cubiertos se preservan.

El modo de prueba no escribe archivos. `--apply` crea un sidecar
`<fuente>.<ext>.optimized.webp` después de validar el candidato, conserva la
fuente y genera `media-optimization-manifest.json` con hashes, tamaños y
metadatos comprobados. Un nombre que ya termina en `.optimized.webp` no se
recodifica para evitar encadenar pérdidas respecto de un derivado; al regenerar
el manifiesto, el generador valida y conserva las aprobaciones previas y añade
las nuevas. `scripts/apply_optimized_media_references.py` valida los hashes y
cambia únicamente referencias respaldadas por ese manifiesto; la operación es
idempotente. Los iconos de instalación quedan en PNG. El generador del Service
Worker deriva el precache desde las referencias activas y valida que cada
archivo exista; medios y fallback requeridos siguen offline. La suma de `size`
del manifiesto se comprueba contra 50 000 000 bytes.

### 3.3 Entrenamiento y perfil

Las cuatro fichas mantienen claves de series separadas por día. La acción única
de cada ejercicio cambia según el estado: iniciar, completar, descanso mínimo,
descanso en curso y siguiente serie. Mantener 5 s durante descanso lo omite; no
hay segundo botón de salto. El slider de repeticiones se deriva del rango
prescrito `rMin..rMax+4`; solo una serie completada puede generar registro de
rendimiento.

`progress-store.js` es la única frontera para perfil/historial/respaldos y
snapshots de rutina. IndexedDB `entrenamiento-progress` v7 es el almacén
operativo; los recursos del Service Worker nunca actúan como copia de historial.
`localStorage` solo aporta claves legacy a la migración y estas se eliminan
después del commit en IndexedDB. Se exporta respaldo esquema 4 y se importa
esquema 3 compatible; el esquema del perfil sigue en v3. La pestaña no instalada
puede consultar rutinas, pero no leer ni escribir perfil o progreso.

### 3.4 Renovación semanal y continuidad de sesión

La semana operativa empieza el lunes según la fecha y zona horaria local del
dispositivo. `progress-store.js` deriva la semana de la fecha original de inicio
de sesión (no de una lectura o recaptura posterior). Todo snapshot con progreso
que salga de la semana actual, incluidos los que carecen de fecha, se agrega a
`gymratik-legacy-progress-archive-v1` antes de renovar la vista operativa. Cada
captura se conserva; repetir la lectura no duplica la misma captura. El archivo
no se confunde con el historial de sesiones completadas.

La portada ejecuta la renovación antes de construir sus tarjetas y cada HTML
canónico restaura el estado mediante `progress-store.js`. La operación es
idempotente. Si una sesión comenzó en la fecha local actual, su snapshot
prevalece sobre una semana ausente y no se limpia al volver a portada, actualizar
o reabrir. El CTA detecta `sessionStartedAt` de hoy aun cuando `doneSeries=0`,
enlaza a esa rutina y usa la acción «Continuar». Al abrir en una fecha local
posterior, la sesión se marca expirada, deja de ser reanudable y su snapshot
permanece disponible en IndexedDB e incluido en el respaldo. Los registros
terminados o expirados de semanas anteriores quedan consultables en
historial/estadísticas; no incrementan el progreso operativo semanal.

Instalar y actualizar no llaman a las rutas manuales de borrado. La migración
legacy retira cada clave de `localStorage` solo después de completar la
transacción IndexedDB; si la escritura falla, la clave de origen permanece. La
base reside bajo el origen y perfil del navegador. La PWA no controla la
limpieza manual del sitio, el cambio de origen/perfil ni todas las políticas de
desinstalación del navegador o sistema operativo. `navigator.storage.persist()`
es una solicitud al navegador, no una garantía de retención. El archivo
transferible es JSON `gymratik-backup`, esquema 4; se admite importar esquema 3.

## 4. Invariantes y límites

1. Las cuatro rutinas, la portada y todos los recursos estáticos esenciales
   aparecen en el inventario generado; la falta de un recurso impide marcar la
   versión como completa.
2. `completedSeries` no aumenta por ajustar el slider, abrir una ficha o
   iniciar calentamiento; solo una transición válida de serie confirmada lo
   cambia.
3. Repeticiones aceptadas por ejercicio pertenecen al intervalo inclusivo
   `[mínimo prescrito, máximo prescrito + 4]`; carga puede omitirse y conserva
   unidad declarada cuando existe.
4. La clave de progreso/identificador de rutina distingue Días 1–4; el retry de
   lectura o persistencia no duplica registros.
5. Importación de respaldo valida formato y esquema 4 o 3 compatible antes de
   reemplazar datos. Esquemas JSON inválidos no mutan el estado. La actualización
   de IndexedDB conserva stores/registros existentes; las claves legacy se
   borran solo después del commit de la migración.
6. Los avisos de entrenamiento son de primer plano; no se promete entrega con
   la PWA cerrada.
7. No se persisten fotografías de usuario en esta PWA ni se sincroniza perfil,
   historial o series entre dispositivos.
8. Una sesión se reanuda únicamente dentro de su fecha local de inicio. Al
   cambiar el día queda expirada, conservada para consulta/respaldo y fuera del
   CTA «Continuar».

## 5. Seguridad y evidencia

La PWA no tiene autenticación ni transmite datos de usuario a servicios remotos.
La validación estática y automatizada cubre contratos, inventario, importación,
persistencia y comportamiento del worker dentro de sus fixtures. Instalación,
offline, cuota, accesibilidad visual y actualización en dispositivo requieren
evidencia de navegador/dispositivo; no se infieren de pruebas sintéticas.

## 6. Criterios de cierre

El diseño solo se cierra cuando TDD-005 trace los requisitos incluidos, las
pruebas automatizadas aplicables pasen y la matriz reporte por separado la
evidencia de navegador y dispositivo. El estado `Verified` se asigna solo al
alcance y tipo de evidencia que efectivamente se ejecutó.
