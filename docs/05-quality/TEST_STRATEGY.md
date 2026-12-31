# Estrategia de pruebas de Gymratik PWA

La política obligatoria de especificación, trazabilidad y cierre es
[SDD_POLICY.md](SDD_POLICY.md).

## Objetivo

Demostrar los comportamientos del [SRS activo](../01-requirements/SRS.md), vinculando cada conclusión con una prueba y su nivel de evidencia. La estructura documental está en [TDD_SDD_SERIES.md](../00-governance/TDD_SDD_SERIES.md).

## Capas

| Capa | Ejemplos | Uso |
|---|---|---|
| Validadores | Markdown, enlaces, requisitos, rutinas, medios, contratos | Cada cambio pertinente |
| Unitarias | persistencia, esquema, estados, Service Worker | Cada cambio pertinente |
| Integración local | IndexedDB, migración y respaldo con fixtures | Cambios de datos |
| Navegador | flujo de inicio, sesión, instalación y offline | Cambios de interfaz/PWA |
| Dispositivo | PWA instalada, modo avión, permisos reales | Solo para confirmar comportamiento físico |

## Casos críticos

- **TST-TRN-028:** en cada rutina, comparar el denominador de progreso gamificado antes y después de inicializar con las series efectivas canónicas (23, 23, 22 y 22); el calentamiento se muestra como hito aparte y no altera ese total.

- **TST-CAN-008:** comprobar en las cuatro rutinas el contrato de foco, bloqueo por máquina ocupada, zoom móvil desactivado, rótulos visuales por sección y almacenamiento/visualización independiente de carga de aproximación y última carga normal registrada; la última aproximación histórica por ejercicio se restaura con su unidad sin sustituir un borrador actual.
- **TST-CAN-009:** comprobar en las cuatro rutinas el resumen de cierre completo/parcial, series y repeticiones confirmadas, ejercicios omitidos, duración, exclusión del calentamiento y reintento de guardado sin éxito prematuro.
- **TST-CAN-010:** comprobar en las cuatro rutinas que cada serie se persiste automáticamente, la última serie cierra el día sin botón, omitir el último ejercicio cierra una sesión parcial y el control de cierre anticipado se identifica como opcional.
- **TST-CAN-011:** revisar cada tarjeta de los cuatro días en 320–430 px; misma secuencia encabezado → referencia visual → prescripción/control/técnica, títulos presentes, sin huecos vacíos amplios, barra fija sin recorte y mascota animada de 74–86 px según ancho. La comprobación de las 16 s reanudables de aproximación/series queda en **TST-TRN-010** de TDD-005.
- **TST-UX-001:** `scripts/e2e_routine_activity_check.py --interaction-feedback-only` verifica en las cuatro rutinas que el foco por teclado muestra ejercicio y barra con el resumen plegado; al marcar máquina ocupada todos los controles del ejercicio quedan inertes, el estado de técnica no se abre y al liberarla se restauran los atributos y el recorrido de Tab. Chromium móvil sintético aprobado; GT 6 físico pendiente.
- **TST-UX-002:** antes de integrar/publicar una candidata estable, `python scripts/ux_ui_release_suite.py --budget-seconds 1800` exige SHA confirmado, árbol rastreado limpio y recursos de `release-manifest.json` bajo Git; luego ejecuta 13 módulos obligatorios: contratos de portada/historial/contraste/política de zoom bloqueado, seis vistas, E2E de historial, progreso accesible de actualización del Service Worker, primera visita/perfil/diálogos, configuración, navegación móvil/orientación, responsive de rutinas, teclado/foco/tacto/movimiento, recursos Lite, flujo funcional de cuatro días, upgrade/rollback IndexedDB y offline. Usa Playwright `1.61.0` con Chromium asociado en local/CI; el reporte incluye SHA, versión PWA y navegador. Cualquier módulo que falle, agote el presupuesto o no muestre su marcador deja el gate en rojo; se adjuntan capturas diagnósticas y logs. La prueba sintética no sustituye la validación separada en Realme GT 6.
- **TST-PRO-006:** perfil vacío presenta el formulario inicial; guardar conserva navegación y progreso; perfil ya definido no se redirige.
- Para TST-PRO-004: el bloque de respaldo muestra en primer nivel que la copia es manual y no se sincroniza, y deja el detalle de almacenamiento/formato en un disclosure accesible.
- Para TST-PRO-001: guardar el perfil actualiza el resumen y muestra confirmación accesible en la misma página; el editor se cierra sin recarga y los campos se leen de vuelta desde IndexedDB. La fecha de nacimiento acepta solo días existentes y no futuros; un rechazo conserva el último perfil válido. Ante error, conserva el formulario y anuncia el fallo.
- Para TST-PRO-002: además de migración y rollback, dos pestañas Edge comprueban el `versionchange` real, el aviso de recarga, el error comprensible de un cliente obsoleto, la conservación al recargar y el bloqueo/reintento de upgrade al liberar la pestaña.
- **TST-PRO-007:** mensajes de actividad se derivan de datos locales disponibles sin inventar resultados ni modificar registros.
- **TST-PRO-016:** mover un reloj de prueba al inicio de una semana local nueva; el avance anterior deja de contar, pero cada snapshot completo queda archivado; repetir apertura de portada y comprobar archivo idempotente. Una sesión fechada iniciada hoy persiste incluso con cero series; al cambiar el día local se expira y conserva su snapshot sin ofrecer reanudación.
- **TST-PRO-017:** la interfaz identifica IndexedDB v8 como almacenamiento operativo y el respaldo `gymratik-backup` esquema 4 con importación compatible v3; snapshots y claves fallback de `localStorage` se documentan como fuentes legacy solo de migración. Exportar/importar conserva cargas de aproximación históricas; un respaldo v3 sin ese campo se importa con historial de aproximación vacío.
- **Respaldo local:** con el editor de perfil cerrado, comprobar que exportación e importación están disponibles en «Datos locales y respaldo» como botones; verificar el diálogo accesible de reemplazo, ciclo de Tab/Shift+Tab, foco inicial/restaurado y cancelación por botón/Escape, más los anuncios de preparado, progreso, éxito, error y requisito de instalación. El contrato de base y respaldo continúa cubierto por las pruebas de round-trip v4/v3 y rechazo sin mutación, incluidas claves primarias repetidas en progreso, sesiones, actividad y archivos semanales.
- **TST-PRO-018:** revisar cada llamada de borrado y probar que solo se alcanza mediante reinicio confirmado o importación de reemplazo confirmada; esas acciones incluyen snapshots archivados. Actualizar/reabrir/migrar/rotar conserva snapshots e historial. La migración retira claves legacy solo después de commit IndexedDB. Documentar que la limpieza del navegador/sistema operativo está fuera del control de la PWA.
- **TST-PRO-020:** fijar un reloj local y sesiones de cuatro días con estados completos, parciales, activos, duplicados, sin series, fuera de semana y datos heredados de snapshots; comprobar conteo, orden, grupos y recomendación entre los cuatro candidatos, incluido el Día 4 como parte de la rotación cuando cubra mejor los déficits, ciclo cubierto y continuación de sesión activa; comprobar que el disclosure explica el conteo fraccional y limita la cautela de 48 h. En Playwright móvil, verificar pills, texto legible y ausencia de overflow a 320×568 y 390×844; `prefers-reduced-motion` elimina su animación de entrada.
- **TST-PRO-021:** comprobar que la portada presenta junto al CTA el motivo concreto de la rutina recomendada, también ante falta de datos de volumen; verificar transiciones breves en portada, perfil y registros, que la pestaña oculta pausa animaciones decorativas y que `prefers-reduced-motion` las elimina.
- **TST-PRO-022:** en las cuatro rutinas, agregar varias piezas lb/kg, verificar la conversión mixta, quitar piezas, limpiar, aplicar y reabrir/cerrar el panel; comprobar límites y que la carga confirmada se guarda mediante el borrador existente sin añadir peso de barra/máquina.
- **TST-PRO-023:** desde una instalación nueva, abrir Perfil y verificar que los ajustes de pantalla y red quedan visibles sobre la navegación fija a 390×844 con el editor personal cerrado; probar que full es el valor por defecto y conserva paleta OLED oscura; alternar Lite en portada, rutina e historial, recargar y abrir otra pestaña; verificar sincronización de control, póster local inicial sin solicitud animada en Lite, pausa/restauración al alternar y medios animados al entrar en viewport en Full; comprobar ausencia de animación/sombra/desenfoque decorativo y persistencia intacta de temporizadores, captura de series y datos de perfil/backup. `scripts/e2e_routine_activity_check.py --resources-only` debe recorrer 28 tarjetas, comprobar activación y restauración de medios, y registrar cero solicitudes de GIF/SVG de rutina durante la carga inicial Lite.
- **TST-PRO-024:** en portada e historial, revisar la navegación móvil a 320, 360, 390 y 560 px; comprobar rutas locales, destino actual anunciado, objetivos táctiles de 48 px, área segura, contenido final sin solapamiento y ausencia de barra en escritorio y vista baja horizontal.
- **TST-PRO-025:** con reloj local controlado, verificar persistencia y restauración del snapshot completo desde IndexedDB v8 tras recarga; expirar al cambiar el día y conservar el snapshot consultable/no reanudable; con fallo inyectado, migración legacy no borra `localStorage`; con éxito, borra las claves ya migradas y no duplica datos al repetir. Ejecutar `scripts/e2e_progress_store_browser.py` para upgrades v1/v2/v4/v5/v6/v7→v8 en Microsoft Edge, backfill de índices y resúmenes compactos, store desconocido, migración legacy y restauración tras recarga. En navegador nativo, forzar el aborto de una transacción de importación después de encolar borrado/escrituras y comprobar que perfil, progreso, sesión, actividad y resúmenes anteriores sobreviven, sin guardar la sesión importada. Cubrir respaldo v4 y entrada compatible v3; PWA instalada y GT 6 físico pendientes.
- **TST-TRN-023:** recorrer los temporizadores de calentamiento, preparación y descanso en las cuatro rutinas; verificar una única señal en los últimos tres segundos cuando la página está visible y el sonido está habilitado, sin señal al cargar/reanudar automáticamente, y con movimiento reducido.
- **TST-TRN-024:** en las cuatro rutinas, comprobar que la pastilla de descanso cuenta el tiempo transcurrido y que el contador y la acción siguen mostrando el restante; al completar el ejercicio desaparece el contador activo.
- **TST-TRN-025:** en las cuatro rutinas, completar la última serie de un ejercicio y verificar que su tarjeta no conserva pills activas; el estado global mide tiempo transcurrido y restante según el mínimo de ese ejercicio, bloquea el siguiente inicio hasta el umbral y permite omitir solo con gesto de 5 s; comprobar persistencia tras recarga y que la última serie de la rutina completa cierra la sesión sin descanso final.

Los casos específicos de actualización, privacidad, rutinas y medios están en [TDD-005](TDD-005-pwa-perfil-e2e.md), [TDD-002](TDD-002-integridad-rutinas-canonicas.md) y [TDD-004](TDD-004-medios-formato-y-correspondencia.md).

## Casos frontera

- Cambio de fecha local al cruzar lunes, zona horaria o horario de verano.
- Cierre/recarga durante calentamiento, descanso o sesión sin series completadas.
- Snapshot sin fecha semanal confiable.
- Migración interrumpida, store desconocido o transacción fallida.
- Archivo v3 corrupto, sobredimensionado, mal tipado o de versión incompatible.
- Cuota insuficiente o red interrumpida durante actualización de recursos.
- Movimiento reducido, almacenamiento privado o IndexedDB no disponible.

## Evidencia de entrega

- El recorrido E2E SDD del 2026-12-01 está en [evidencia de E2E](evidence/sdd-e2e-2026-12-01.md); declara ejecuciones, correcciones, fallos iniciales y límites del entorno.
- Registrar comando, salida, fecha, plataforma y limitaciones.
- Diferenciar prueba automatizada, navegador emulado, navegador publicado y dispositivo físico.
- No presentar una prueba sintética como publicación o compatibilidad física.
- Usar fixtures sintéticos; no copiar datos personales reales al repositorio.
- Ejecutar `python scripts/validate_repository.py` antes de integrar cambios.

El gate estático de rendimiento se especifica como **TST-PERF-001** en [TDD-005](TDD-005-pwa-perfil-e2e.md) y se registra en la [auditoría de batería y optimización visual](ENERGY_OPTIMIZATION_AUDIT.md); la [auditoría del 2026-12-04](evidence/performance-audit-2026-12-04.md) conserva su resultado histórico. Las mediciones de FPS, CPU, carga y batería requieren navegador y dispositivo reales; siguen pendientes y no se infieren del tamaño de los recursos.

**TST-PERF-003** comprueba en los cuatro HTML canónicos y Chromium que los pulsos estáticos del HUD, foco, descanso, progreso y máquina ocupada usan una iteración de hasta 650 ms; los nueve estados del HUD conservan etiqueta/color y movimiento reducido/Lite los apaga. `scripts/e2e_ui_design_system.py` verifica en seis vistas que el movimiento decorativo de Full termina en dos iteraciones, mientras la cuenta regresiva final y el gesto sostenido conservan feedback hasta terminar su interacción. Esto verifica el contrato CSS, no consumo físico.

El contrato nuevo del recomendador se prueba con fixtures sintéticos: calcula sus ventanas de volumen de 7 días y 48 horas con una única ordenación y recorrido, preservando límites, deduplicación, futuro y confiabilidad por ventana. `node docs/05-quality/evidence/benchmark_recommendation_volume.js <baseline-ref>` registra medianas y exige equivalencia de salidas; la ejecución Node en host no equivale a un benchmark físico de CPU o batería.

La consistencia visual de seis vistas se verifica con `python -m unittest tests.test_ui_design_system -v` y `python scripts/e2e_ui_design_system.py`; el E2E requiere Playwright y Chromium. Estas pruebas comprueban tokens y superficies, no contraste percibido ni consumo físico en OLED.
