# Auditoría transversal de UX/UI y energía

## Alcance

Se revisaron portada, acceso a plan/perfil/avance, historial, las cuatro
rutinas, preferencias visuales, arranque de la PWA, precarga offline,
animaciones en segundo plano, pruebas y trazabilidad. La revisión usa el
checkout de `main`; una captura de navegador no sustituye a pruebas del código
actual.

## Hallazgos y cambios

| ID | Evidencia del problema | Cambio aplicado |
|---|---|---|
| UX-001 | En `index.html`, `.topbar-meta` se oculta hasta 560 px; desaparecía también el único enlace visible al historial y las rutas principales quedaban dispersas en el documento largo. | Barra inferior OLED persistente en portada e historial, con cinco destinos, `aria-current`, foco visible, áreas seguras y margen de scroll; se oculta en orientación baja. |
| UX-002 | El texto HTML inicial de la próxima rutina mostraba 6 ejercicios y 20 series; el catálogo y la rutina canónica del Día 1 tienen 7 ejercicios y 23 series. | El fallback ahora coincide con los datos canónicos y una prueba compara catálogo, tarjeta, perfil y páginas de rutina. |
| PERF-001 | El historial registraba `data-page-hidden`, pero `display-mode.css` no pausaba todas las animaciones CSS; algunas decorativas podían continuar fuera de primer plano. | Regla compartida pausa las animaciones cuando `data-page-hidden="true"`; el modo Lite sigue eliminándolas. |
| PERF-002 | El arranque incompleto tenía `setInterval(..., 30000)`, incluso sin una tarea útil si la red no estaba disponible o la pestaña quedaba atrás. | Controlador aislado con reintento al volver a primer plano o recuperar conexión, espera exponencial acotada a cinco minutos y cancelación al ocultar la página. |
| PERF-003 | El selector de discos aplicaba desenfoque de fondo durante un diálogo de interacción. | Se conserva un velo oscuro estático y se retira el desenfoque; una prueba de contrato verifica ambos. |
| PERF-004 | Los pulsos de HUD, foco, descanso, progreso y máquina ocupada repetían animaciones CSS sin fin aunque el estado ya estaba expresado por texto y color. | Cada transición conserva una señal de una pasada, de hasta 650 ms; al terminar, etiqueta, color y estado quedan estables. Se conserva feedback repetido solo durante la cuenta regresiva final y gestos sostenidos. `--interaction-feedback-only` verifica nueve estados, Full, Lite y movimiento reducido en las cuatro rutinas. No se atribuye un porcentaje de ahorro sin medición física. |
| PERF-005 | El E2E de seis vistas observó ciclos CSS decorativos indefinidos en las portadas: 3 en la portada principal, 9 en el hero de historial y 2 en la rutina visible, además de animaciones funcionales de carga/temporizador. | `display-mode.css` limita la decoración ambiental y las poses CSS de estado a dos ciclos en Full. `scripts/e2e_ui_design_system.py` recorre seis vistas y comprueba que temporizador final y gesto sostenido conservan su feedback. No estima ahorro eléctrico ni limita los GIF de demostración. |
| UX-019 | El bloqueo por máquina ocupada y el foco de ejercicio tenían contratos estáticos, pero faltaba una prueba de teclado en pantalla móvil con el resumen plegado. | `scripts/e2e_routine_activity_check.py --interaction-feedback-only` recorre Tab/Shift+Tab, confirma el badge y foco, impide abrir Técnica durante el bloqueo, verifica que controles bloqueados no activen acciones y que los atributos/tabulación se restauren al liberar. Chromium móvil sintético: 4/4; prueba física pendiente. |
| UX-020 | Guardar el perfil recargaba toda la portada y volvía a mostrar su splash de inicio, interrumpiendo la posición y ocultando la confirmación junto al formulario. | El perfil se refleja en pantalla en la misma página, el formulario se cierra y la vista vuelve al estado de confirmación accesible; se validan campos de IndexedDB, guardado offline, ausencia de recarga y error visible. `scripts/e2e_routine_activity_check.py --configuration-only` y `test_profile_save_confirms_in_place_without_reloading_the_page`. |
| UX-021 | La explicación del respaldo era un párrafo largo y no decía de forma explícita que las copias no se generan ni se sincronizan automáticamente. | La interfaz muestra primero una indicación breve y destacada de respaldo manual; el formato, almacenamiento local, reemplazo y regla de continuidad quedan en detalles plegables. El E2E móvil de primera visita comprueba el mensaje, el disclosure y el acceso a las acciones sin abrir el perfil. |
| UX-022 | «Proteger avance» no mostraba si el navegador ya concedió persistencia y en una pestaña no instalada la acción no explicaba por qué no funcionaría; además, su resultado se escribía en el resumen de actividad, que el refresco posterior podía reemplazar. | El panel de avance consulta el estado de `navigator.storage`, presenta la protección actual y la capacidad del navegador en un estado accesible, explica el requisito de instalación y mantiene el resultado separado del resumen. `tests.test_progress_store_runtime` cubre capacidades/estado; `--first-run-only` valida el mensaje, rol y estado de botón en Chromium móvil sintético. |
| UX-023 | La portada leía dashboard e historial por separado; cambios concurrentes podían mostrar una mezcla temporal y una respuesta anterior podía sobrescribir el refresco más nuevo. | `getHomeSnapshot(historySince)` devuelve dashboard e historial desde una transacción IndexedDB común; `refreshProgress` descarta resultados obsoletos y entrega a recomendación la ventana completa de ocho semanas, aunque supere las 100 filas visibles. Pruebas runtime comprueban el corte indexado, transacción compartida y orden de respuesta. |
| UX-024 | El refresco de perfil volvía a leer 100 sesiones e intercalaba su resultado con el refresco del dashboard, aunque solo necesitaba la información del perfil para renderizar sus propios controles. | El perfil consulta únicamente su registro; el refresco de progreso aplica la lista reciente a portada, historial y recordatorio desde el mismo snapshot. Se cubre el contrato en `tests.test_homepage`; reduce una lectura del historial en cada arranque/refresco. |
| UX-003 | En una pestaña no instalada o cuando falla la lectura de IndexedDB, el indicador principal del historial seguía anunciando «Preparando tus hitos…» aunque la vista ya había entrado en un estado de error. | El estado de hitos ahora comunica el requisito de instalación o el fallo de lectura, y confirma que los datos locales permanecen sin cambios; `tests.test_records` cubre ambas rutas. |
| UX-004 | Las señales `training-progress-updated` y `training-profile-updated` solo alcanzaban la pestaña que guardó el cambio; otra portada o historial visible podía mostrar datos locales antiguos hasta recuperar el primer plano. | `progress-store.js` difunde invalidaciones pequeñas con `BroadcastChannel`; las pestañas visibles vuelven a leer IndexedDB, las ocultas esperan a `visibilitychange` y ningún dato del perfil/entrenamiento se envía por el canal. `test_indexeddb_updates_notify_visible_tabs_without_broadcasting_personal_data` cubre el contrato. |
| UX-005 | En escritorio, la portada medía cerca de 827 px de alto y la tarjeta de próxima sesión cerca de 653 px; la imagen lateral crecía con el texto y retrasaba la lectura del CTA. En avance por rutina y en historial faltaban señales visuales explícitas para distinguir progreso activo, completado, datos vacíos y avisos. | `ui-system.css` limita y adapta la tarjeta por ancho; la portada agrega porcentaje, series y estado textual por rutina, con acentos por grupo muscular, y marca el perfil como opcional o guardado. El historial comunica carga, disponible, vacío, aviso y error con etiquetas existentes y marcadores visuales. Las animaciones de llegada son breves, no se repiten y se desactivan con `prefers-reduced-motion`. |
| UX-006 | El E2E en 320×568 encontró que el botón «Portada» de la rutina quedaba a 5 px de la etiqueta de la cabecera y se solapaba con ella. | El contrato de estilos compartido reserva 72 px sobre el contenido de cabecera en anchos de hasta 640 px; el E2E responsivo vuelve a comprobar la separación en los cuatro días. |
| UX-007 | En 640×360, el resumen flotante mostraba solo dos filas enteras porque su límite de alto era menor que tres filas de ejercicios. | El resumen móvil ajusta su alto al espacio de pantalla para dejar visibles tres ejercicios; conserva el desplazamiento para el resto y mantiene el cierre bajo las áreas seguras. |
| UX-008 | Consultar el historial materializaba todas las sesiones, actividad y snapshots archivados; restaurar una rutina también leía colecciones completas para recuperar un solo estado. El tiempo crecía con el volumen local, haciendo más lenta una navegación frecuente. | IndexedDB v5 añadió una clave de orden para el historial, la consulta se detiene al llegar al límite y la restauración usa búsqueda por clave. En Edge de escritorio, con datos sintéticos y pares alternados, la mediana para 50 registros bajó de 449.4 ms a 3.3 ms (−99.27 %); el resultado es de rendimiento, no una medición de batería. |
| UX-009 | Con una demora de 4 s en `display-mode.css`, la prueba local inicial observó FCP a 252 ms y un gradiente visible antes de aplicar la paleta OLED compartida. | Cada rutina inserta una regla crítica al final de `<head>` que fija negro y elimina imágenes de fondo. Un E2E con la hoja demorada confirma que FCP ocurre con `html` y `body` negros, antes de que la hoja termine; la hoja final conserva su prioridad de cascada. |
| UX-010 | El recomendador ya distinguía volumen medido de fallback en `dataQuality`, pero la portada mostraba solo el motivo en prosa y no la calidad de la evidencia. | Un estado compacto junto al CTA muestra la cantidad de series detalladas de los últimos siete días o avisa cuando faltan datos por ejercicio; también distingue sesión activa y rotación completa. El estado incluye texto y color para no depender solo del color. |
| UX-011 | El estado de fallback agrupaba la falta total de sesiones recientes con el historial sin detalles y los registros parciales; además, una pestaña no instalada podía quedarse con el estado de carga. | El recomendador separa «sin series recientes», «sesiones recientes sin detalle», «detalles incompletos» y «volumen medido». Al iniciar, la portada indica que está revisando las sesiones locales; si no está instalada, explica que debe instalarse para analizar registros, y ante una lectura fallida muestra un error local. Cada caso usa texto y color semántico. |
| UX-012 | El dashboard materializaba todos los snapshots archivados al calcular series, sesiones y actividad, aunque ese resumen no usa el archivo semanal. | El dashboard omite el store `routineArchive`; las exportaciones siguen leyéndolo. Con carga sintética y seis pares de mediciones alternadas, la mediana local de `getDashboard()` fue 500.25→440.25 ms (−11.99 %) y los agregados coincidieron. |
| UX-013 | En una instalación nueva, la lectura inicial del perfil vacío abría automáticamente el editor y cambiaba el hash a `#profile`, desplazando el CTA «Empezar Día 1» fuera de la primera visita a la portada, aunque el perfil es opcional. | El perfil vacío conserva la portada y el editor cerrado; el CTA de iniciar queda en el primer viewport móvil. El botón indica «Guardar perfil». `test_first_run_keeps_home_primary_action_ahead_of_optional_profile` y `scripts/e2e_routine_activity_check.py --first-run-only` cubren el contrato. |
| UX-014 | Los ajustes Lite y de descargas estaban dentro de `details#profileEditor`, por lo que el usuario tenía que desplegar el formulario personal opcional para encontrarlos. | Los ajustes ahora forman un bloque visible separado bajo «Mi perfil y ajustes»; el E2E de primera visita confirma que Lite y red quedan en viewport sobre la navegación fija a 390×844 con el editor cerrado. La preferencia y sus contratos de persistencia no cambian. |
| UX-015 | Exportar o importar el respaldo local exigía abrir el editor opcional del perfil, y los mensajes de esas acciones se escribían dentro del editor. | Los controles se trasladaron a «Datos locales y respaldo», dentro de Ajustes de la app. Exportar e importar son botones accesibles por teclado/tacto y tienen un estado propio con indicadores semánticos de espera, éxito, bloqueo o error. La exportación sigue generando JSON esquema 4; la importación mantiene validación de esquemas 3/4. |
| UX-016 | La confirmación del reemplazo de respaldo y del reinicio general usaba el diálogo del navegador, con una presentación ajena a la app y sin un resumen visual de la acción. | Un diálogo de Gymratik explica el alcance, muestra «Volver» y una acción destructiva explícita, mantiene Tab/Shift+Tab dentro, recibe foco en cancelar, restaura el foco al cerrar, admite Escape y respeta movimiento reducido. No usa blur en el fondo. |
| UX-017 | El panel de progreso de cada rutina reemplazaba el total canónico por el número fijo 28 después de cargar JavaScript; el Día 1 mostraba 0/23 en el resumen y 0/28 en el panel gamificado. | El denominador ahora se deriva de las series planificadas por rutina y se etiqueta «series efectivas». El calentamiento permanece como hito independiente. `test_gamification_series_counter_matches_each_routine_plan` y `scripts/e2e_routine_activity_check.py --gamification-only` cubren los cuatro días. |
| UX-018 | El primer paso de la sesión quedaba varios bloques debajo de una cabecera visual extensa, sin un acceso directo que explicara cómo comenzar. | Cada cabecera muestra «Empezar por el calentamiento» con un indicador de paso y lleva al control real de seguimiento. La llegada animada es breve y se apaga con movimiento reducido o Lite. `test_each_routine_exposes_a_guided_start_link_to_warmup` y `scripts/e2e_routine_activity_check.py --guided-start-only` lo verifican en los cuatro días. |
| UX-022 | La explicación plegable de almacenamiento en Ajustes aún nombraba IndexedDB v5 después de migrar el producto a v7, lo que contradecía el esquema real y podía confundir la recuperación de datos. | El texto visible indica el esquema vigente; una prueba lo compara directamente con `DB_VERSION` para mantener sincronizados la interfaz y la base local. |
| UX-023 | La confirmación de importación advertía que reemplazaría datos, pero no mostraba qué contenía el archivo; un JSON corrupto mostraba el mismo error genérico que otros fallos. | `previewImport()` valida antes de abrir el diálogo y expone solo conteos normalizados de avances, sesiones, series, actividad y archivos. El diálogo los presenta como indicadores accesibles y ligados a `aria-describedby`; JSON mal formado, esquema incompatible y límites de tamaño/estructura reciben mensajes distintos. `scripts/e2e_routine_activity_check.py --first-run-only` verifica preview, foco, error y ausencia del diálogo para JSON corrupto. |
| UX-023 | La portada justificaba la rutina sugerida, pero no explicaba qué significaba el conteo de músculos secundarios ni que la señal de 48 h era solo una cautela; podía parecer una valoración personalizada de recuperación. | El disclosure «Ver explicación completa» presenta el motivo dinámico y el método, incluida la ventana, los pesos y el desempate no clínico. Es accesible por teclado y no cambia la recomendación ni oculta la opción de descansar. `test_recommendation_explains_its_estimates_and_non_clinical_limits` y `scripts/e2e_ui_design_system.py` validan contenido y apertura/overflow a 320 px. |
| UX-024 | La explicación completa del recomendador ocupaba 6–7 líneas junto al CTA y empujaba acciones secundarias fuera del primer viewport móvil. | La portada muestra una síntesis de una frase y concentra el motivo detallado más el método en un solo disclosure nativo. En Chromium móvil sintético 390×844, el bloque pasó de 282 a 107 px y «Mi perfil» quedó visible encima de la navegación fija. La elección y evidencia del algoritmo no cambian; los tests verifican motivo breve/detallado, disclosure plegado y altura/overflow a 320 px. |
| UX-025 | La política de zoom móvil no estaba centralizada y el generador podía retirar directivas de escala, dejando resultados distintos entre vistas. | La portada, el historial y las cuatro rutinas fijan `maximum-scale=1` y `user-scalable=no`; el generador impone ambos valores de forma idempotente. `test_page_zoom_is_disabled_in_all_six_pwa_views` valida exactamente un viewport por vista. `scripts/e2e_ui_design_system.py` ejecuta dos puntos táctiles CDP con un control positivo desbloqueado (la escala aumenta) y en las seis rutas (permanece en 1). Es emulación Chromium, no prueba física del teléfono. |
| UX-026 | El historial mostraba en un párrafo denso los umbrales de récords y revisión, mezclando explicación de uso con los límites de la heurística. | La tarjeta resume que cargas atípicas se apartan y permanecen intactas; un disclosure plegado concentra banda, cambio tolerado, ejercicios sin referencia y límites no clínicos. Prueba de navegador comprueba apertura/cierre real, contenido y lectura a 320 px. |
| PERF-006 | Las ilustraciones de cada tarjeta semanal y el punto de sesión activa mantenían animaciones CSS infinitas en la portada, aunque el estado ya está indicado por texto, forma y color. | Los efectos quedan limitados a dos ciclos; después, las tarjetas conservan el mismo indicador estático y legible. El test de portada protege el límite. Es una reducción de animación ejecutada por el navegador, no una medición de batería. |
| PERF-007 | Las imágenes de rutina declaraban el recurso animado como `src`; Lite lo cambiaba al póster cuando el controlador ya se ejecutaba, después de que el navegador podía iniciar la solicitud y decodificación del GIF. | Los cuatro días parten de un póster local. El recurso animado queda en `data-battery-motion-src` y se activa al entrar en viewport en Full; Lite conserva póster. El E2E de recursos alterna Lite/Full en las 28 tarjetas y comprueba cero solicitudes animadas iniciales en Lite, reanudación en Full y las alternativas del calentamiento. El precache sigue completo. No cuantifica batería. |

## Validación disponible

- `tests.test_homepage`, `tests.test_records`, `tests.test_display_preferences`
  y `tests.test_startup_retry` cubren rutas, estado actual, safe-area, pausa y
  reintentos.
- `tests.test_progress_store_runtime` valida la señal entre pestañas y que las
  pestañas ocultas difieran la lectura hasta primer plano; sin `BroadcastChannel`
  se conserva la actualización al volver a la pestaña.
- `scripts/e2e_routine_activity_check.py --navigation-only` comprueba
  navegación, altura táctil, overflow, orientación baja y el pie del contenido
  en 320, 360, 390 y 560 px.
- `tests.test_plate_picker_contract` comprueba que el selector conserva el
  oscurecimiento y no aplica `backdrop-filter`.
- `tests.test_homepage` valida porcentaje/estado/grupo de cada fila y movimiento
  reducido; `tests.test_records` cubre los estados de carga, aviso, vacío y error;
  `tests.routines.test_battery_motion` comprueba la carga final e idempotente de
  la hoja compartida en las cuatro rutinas.
- `scripts/e2e_ui_design_system.py` compara tokens computados en seis vistas y
  retrasa `display-mode.css` para verificar una primera pintura negra en una
  rutina antes de completar la hoja compartida.
- `tests.test_homepage` valida el estado del indicador de recomendación para
  carga, ausencia de series recientes, historial sin detalle, datos medidos,
  fallback parcial, sesión activa y ciclo completo. `scripts/e2e_ui_design_system.py`
  comprueba también el estado de una pestaña no instalada en móvil.
- `scripts/e2e_routine_activity_check.py --first-run-only` comprueba la primera
  visita de una instalación sin perfil a 390×844: ruta de portada, perfil
  opcional cerrado, etiqueta de guardado y CTA visible; al abrir Perfil,
  comprueba que los ajustes de pantalla y red aparecen sin expandir el editor.
  También confirma que el bloque de respaldo y sus controles están disponibles
  con el editor cerrado, que su estado usa `role="status"` y `aria-live`, y que
  los diálogos de importación y reinicio explican el alcance, inician foco en
  cancelar y restauran el foco al cerrar; se prueban cancelar y confirmar.
- `scripts/e2e_routine_activity_check.py --guided-start-only` valida a 390×844
  el acceso visible al calentamiento, su destino, el botón real de inicio y el
  movimiento breve en Full, `prefers-reduced-motion` y Lite en las cuatro rutinas.
- `scripts/e2e_routine_activity_check.py --interaction-feedback-only` valida
  foco visible con el HUD plegado, bloqueo de controles, restauración de sus
  estados y orden de teclado al liberar; además comprueba nueve estados del HUD
  y que Full usa una pasada ≤650 ms mientras Lite/movimiento reducido la apagan.
- `scripts/ux_ui_release_suite.py` agrupa contratos y E2E UX/UI obligatorios con
  Playwright/Chromium fijados; `.github/workflows/ux-ui-release-gate.yml` lo
  configura como check bloqueante en PR y `main`. Incluye módulos por superficie,
  presupuesto de 30 minutos, reporte de versión/SHA/navegador/duración/log y
  capturas diagnósticas si falla un módulo. Añade el harness de upgrade IndexedDB,
  restauración y rollback de importación como módulo obligatorio para que los
  cambios de esquema y la recuperación entre pestañas queden dentro del gate.
  El módulo runtime `indexeddb-session-projection-atomicity` ejecuta la suite
  de persistencia para verificar alineación de las tres tablas de sesión y
  atomicidad tras rollback/reintento. El total vigente pasó de 13 a 14 módulos;
  el reporte del candidato anterior de 13 módulos no acredita este módulo nuevo.
  El candidato 0.30.19 (`e819fa5`) pasó los 11 módulos anteriores requeridos en
  GitHub Actions. El gate de 12 módulos pasó en el commit `64c06d1` (run
  [#12](https://github.com/Dtcsrni/gymratik/actions/runs/52918058673)); el run
  [#13](https://github.com/Dtcsrni/gymratik/actions/runs/52920060115) sobre
  `efd9a41` también pasó 12/12, incluida la importación v3 corregida, con
  PWA 0.30.19, Chromium 149.0.7827.55 y Playwright 1.61.0. Desde el candidato
  probado, `main` solo ha recibido cambios documentales, sin modificar el
  código de la PWA ni de la suite; la
  validación física en Realme GT 6 sigue pendiente. `six-view-design-system` validó
  un control positivo de pellizco (escala 1→1.538) y las seis rutas bloqueadas
  en escala 1, con dos puntos táctiles CDP.

## Pendientes con evidencia requerida

- El catálogo 0.33.0 contiene 120 citas de 10 culturistas, incluidos retratos
  locales acreditados; la ampliación añadió 44 citas y retiró las frases
  originales de Gymratik. El candidato de pruebas `0093c144` pasó localmente
  los 14 módulos UX/UI en 1 302.15 s con Chromium 149.0.7827.55 y Playwright
  1.61.0. El E2E funcional pasó 4 días, 28 ejercicios y 90 series efectivas;
  el gate remoto #32 seguía en curso al actualizar este registro. La
  validación física GT 6 y la medición de batería siguen pendientes. Ver
  [evidencia del catálogo](evidence/bodybuilder-quotes-0.33.0-2026-12-31.md)
  y [reporte UX/UI 0.33.0](evidence/ux-ui-release-0.33.0-2026-12-31.md).

- El candidato 0.31.0, SHA `a08230058940040e49cd718fcc255e879e54533a`, pasó
  localmente los 13 módulos obligatorios en 1 277.41 s con Chromium
  149.0.7827.55 y Playwright 1.61.0. Incluye 65 citas con retratos, fotos de
  rutina externalizadas con disponibilidad offline y zoom bloqueado en las
  seis vistas. Ver [reporte por módulo](evidence/ux-ui-release-0.31.0-2026-12-31.md).
  El gate de CI #25 terminó correctamente; la instalación/prueba física del GT
  6 permanece pendiente.
- El candidato 0.31.1, SHA `089fbb2e41cc45990da0ab46dbaeec2a82ae0c08`, también
  pasó 13/13 módulos localmente en 1 276.57 s con Chromium 149.0.7827.55 y
  Playwright 1.61.0. Incluye reutilización del índice de ejercicios del
  recomendador, con equivalencia funcional y benchmark −19.20 % en 10 000
  sesiones sintéticas. Ver [suite 0.31.1](evidence/ux-ui-release-0.31.1-2026-12-31.md)
  y [benchmark del algoritmo](evidence/recommendation-profile-cache-0.31.1-2026-12-31.md).
  El gate remoto 0.31.1 se ejecutará al sincronizar; prueba física GT 6 y
  consumo real siguen pendientes.

- Desde 0.30.2, las cuatro rutinas muestran primero póster local y solicitan el
  medio animado solo cuando queda visible en modo Full; Lite, movimiento
  reducido y pestañas ocultas conservan el póster. `--resources-only` comprobó
  28 tarjetas y la alternancia Lite/Full; `--offline-only` comprobó el paquete
  completo y las rutas profundas. Esto valida solicitudes/renderizado, no
  consumo físico de energía.
- En 0.30.19 el manifiesto incluye 223 URL y suma 49 323 887 bytes; al sumar
  `release-manifest.json` y `sw.js`, el paquete conocido suma 49 464 091 bytes,
  bajo el presupuesto de 50 000 000. Los 69 derivados aprobados se incluyen en
  el precache; el E2E offline verificó recursos y rutas profundas sin red. Las
  fuentes originales se conservan en el repositorio.
- El benchmark reproducible de consultas está en
  `evidence/history-query-benchmark-2026-12-30.md`; usa Edge de escritorio y
  fixtures sintéticos, no el teléfono ni una medición de energía física.
- El gate del candidato 0.30.19, SHA `e819fa5`, pasó los 11 módulos requeridos
  en 1660.57 s; `routine-functional-all-days` emitió `E2E_ROUTINES_OK` en
  1396.71 s y el módulo offline validó paquete y rutas profundas. La evidencia
  está en el [run de GitHub Actions](https://github.com/Dtcsrni/gymratik/actions/runs/52909764635).
  Es Chromium Linux con fixtures sintéticos; no cubre una PWA instalada ni el
  teléfono físico. La medición de batería y la verificación física del GT 6
  siguen pendientes.
- El módulo obligatorio `indexeddb-upgrades-import-rollback` pasó en Edge
  headless y GitHub Actions: upgrade desde IndexedDB v1/v2/v4/v5/v6 a v7,
  recuperación al reabrir, rollback atómico de importación, aceptación real de
  respaldo v3 y reexportación a v4, aviso para cliente obsoleto y bloqueo seguido
  de reintento. El run #13 aprobó este módulo sobre el fixture v3 corregido.
- El nuevo módulo obligatorio `service-worker-update-progress` valida en
  Chromium `PRECACHE_PROGRESS` y `APP_UPDATED`, el texto y el conteo visible,
  `aria-valuenow`, `aria-valuetext` y el estado final al 100 %. Su E2E local
  y el gate integral de GitHub Actions pasaron. El run #14 aprobó 13/13 módulos
  en 1320.19 s, con PWA 0.30.19, Chromium 149.0.7827.55 y Playwright 1.61.0;
  el módulo emitió `E2E_UPDATE_NOTICE_OK` en 2.07 s. [Evidencia del run #14](https://github.com/Dtcsrni/gymratik/actions/runs/52925993482).
  La prueba sintética no valida la PWA instalada ni el teléfono físico.
- El candidato 0.30.20, SHA `de9df9ef9303c7c5d8fad14b56cac0da5b2ec957`, pasó
  13/13 módulos UX/UI en el run [#16](https://github.com/Dtcsrni/gymratik/actions/runs/52932735404)
  en 1427.66 s, con Chromium 149.0.7827.55 y Playwright 1.61.0. Incluye zoom
  bloqueado en seis vistas, previsualización de respaldo, upgrade/rollback
  IndexedDB, navegación offline y flujos de las cuatro rutinas. El reporte por
  módulo está en [evidencia 0.30.20](evidence/ux-ui-release-0.30.20-2026-12-31.md);
  no sustituye la prueba física del GT 6 ni mediciones de energía.
- El candidato 0.30.21, SHA `92991abfb19c0b228334627b4f62bd448c8549b4`, pasó
  13/13 módulos UX/UI localmente en 1 306.95 s con Chromium 149.0.7827.55 y
  Playwright 1.61.0 fijado. Incluye el nuevo análisis compartido del historial,
  zoom bloqueado, las cuatro rutinas, Lite/medios, upgrade/rollback IndexedDB y
  rutas offline. Ver [evidencia detallada](evidence/ux-ui-release-0.30.21-2026-12-31.md).
  La publicación en CI y la validación física del GT 6 siguen pendientes.
- Los dos escenarios de gesto sostenido con reloj real validan el controlador
  compartido una vez por corrida; las acciones, series y persistencia se cubren
  en cada día. El módulo `routine-functional-all-days` del run #13 pasó en las
  cuatro rutinas y verificó 28 ejercicios y 90 series efectivas en 1121.45 s.
  Esto conserva una prueba de reloj real para los controles compartidos y evita
  repetirla en los otros tres días.
- El workflow del gate UX/UI conserva la ejecución en cada pull request y en
  pushes de código, medios o configuración; omite solo pushes cuyos cambios
  estén todos bajo `docs/**`. `docs-validation` permanece como gate documental.
- La comparación de consumo Full/Lite y la validación física en Realme GT 6
  siguen pendientes. La demora de CSS se simuló en Chromium local; no mide
  energía ni sustituye una prueba del dispositivo. El modo Lite no reduce el
  tamaño del paquete ni modifica la frecuencia del panel.

| DB-001 | El algoritmo filtra sesiones por `startedAt`, mientras la portada cortaba el cursor por `updatedAt`; una actualización tardía podía excluir un entreno reciente o incluir uno antiguo. | IndexedDB v7 añade `sessions.startedSortAt` y migra/backfillea el índice sin sustituir `historySortAt`; la ventana de recomendación y sugerencias ahora sigue la fecha de inicio, conserva el historial visible por fecha de actualización y no expone índices en API o backup. Tests unitarios cubren ambos desfases y Playwright verifica upgrades v4/v5/v6→v7; la actualización instalada sigue pendiente. |

| DB-002 | La vista de registros limitaba toda analítica al mismo lote de 50 sesiones del historial; con alta frecuencia, filtros de 7/30 días y gráficas de seis meses podían omitir sesiones aunque el periodo las incluía. | `getHistoryWindow(startedAt, 50)` consulta el índice de historial y el de inicio en una sola transacción readonly: deja el listado general en ≤50 y entrega todas las sesiones de seis meses al análisis, deduplicando por `sessionId`. La interfaz explica la diferencia; pruebas cubren 65 sesiones en ventana y 50 visibles. E2E de navegador confirma el flujo de registros; fixture de 65 sesiones prueba la ventana completa y límite visual 50. |
| DB-003 | La normalización del perfil aceptaba fechas de nacimiento imposibles porque `Date` normaliza días fuera del calendario (por ejemplo, 31 de febrero) a una fecha posterior en vez de fallar. | `normalizeProfile` valida componentes UTC para rechazar días/meses inexistentes y compara la cadena ISO con la fecha local actual; conserva año bisiesto válido y rechaza fechas futuras antes de abrir escrituras. `test_profile_is_saved_and_normalized_in_local_fallback` verifica fechas inválidas, bisiesto y preservación del perfil válido. |
| DB-004 | Al subir la versión de IndexedDB, otra pestaña cerraba la conexión anterior, pero el cliente obsoleto retenía el objeto en `databasePromise`; las siguientes operaciones exponían `InvalidStateError` sin orientar al usuario. Una pestaña abierta sin responder a `versionchange` también dejaba el upgrade bloqueado. | El store invalida la conexión al cerrar por `versionchange` y traduce `InvalidStateError`/`VersionError` a una instrucción accesible para recargar, indicando que lo guardado permanece intacto. Un aviso compartido y enfocable aparece en portada, registros y rutinas; las tres superficies explican el bloqueo y permiten reintentar al liberar la otra pestaña. `scripts/e2e_progress_store_browser.py` verifica dos pestañas, upgrade v6→v7, error seguro, persistencia tras recarga y bloqueo/reintento. |
| DB-005 | El respaldo podía contener claves repetidas para progreso, sesiones, actividad o archivos; IndexedDB `put()` resuelve esos registros por clave primaria y el último podía ocultar silenciosamente a los anteriores. | `normalizeImport` ahora rechaza claves primarias inválidas o duplicadas antes de abrir la transacción reemplazante. `test_invalid_backup_does_not_mutate_existing_indexeddb_state` comprueba cada colección y compara el estado completo antes/después. |
| DB-006 | La portada materializaba los arreglos detallados `sessions.performance` al calcular recomendaciones, aunque solo necesitaba IDs de ejercicio, estado y fecha; esto amplía lectura y memoria temporal del dashboard cuando crece el historial. | IndexedDB v8 agrega `sessionAnalysisSummary`, proyección compacta indexada por fecha y actualizada transaccionalmente junto a la sesión; el upgrade la reconstruye desde la fuente `sessions`, y backup/import no cambia de esquema. Edge comprobó v1/v2/v4/v5/v6/v7→v8, conservación del detalle y rollback. En un benchmark sintético pareado v7→v8, `getHomeSnapshot()` mejoró 17.94 % y el JSON serializado de análisis bajó 96.59 % con 1 000 sesiones y 8 KiB de payload; no mide heap ni batería. Ver [benchmark v7→v8](evidence/indexeddb-v7-v8-home-analysis-benchmark-2026-12-31.md). |
| PERF-010 | Las comparaciones de periodo recorrían cuatro veces la misma colección y repetían la suma de repeticiones para los rangos actual/anterior de semana y mes. | `aggregatePeriodStats` recorre sesiones una vez, calcula repeticiones una sola vez por sesión elegible y acumula los rangos coincidentes. El benchmark sintético pareado mantiene resultados idénticos: 10 000 sesiones/12 registros, 101 pares, 1.952→1.856 ms (−4.89 %); carga de estrés 100 000/25, 21 pares, 35.804→25.518 ms (−28.73 %). El caso de 10 000 ahorra ~0.1 ms por render; las cargas no describen la distribución real de usuarios ni prueban reducción de energía. Ver [evidencia de periodos](evidence/records-period-aggregation-benchmark-2026-12-31.md). |
| PERF-011 | `getHomeSnapshot()` materializa la ventana de análisis de 56 días y `getDashboard()` recorre resúmenes y actividades para conservar indicadores históricos exactos. El costo crece con el historial, pero no había perfil separado por volumen. | Perfil sintético pareado en Chromium con 100/100, 1 000/1 000 y 10 000/10 000 sesiones/actividad: mediana de `getHomeSnapshot()` de 15.4 ms, 82.5 ms y 751.2 ms; payload JSON analítico de 28.7 KB, 287.9 KB y 2.91 MB. Con 10 000 sesiones y actividad vacía, la mediana fue 516.4 ms: el análisis de sesiones domina ese estrés. El harness confirma resúmenes del dashboard y cantidades analizadas iguales; también reportó tamaños serializados iguales entre contextos. No se cambia el esquema con cargas sintéticas; hace falta comparar distribución real de uso y mantener todos los estados del historial. Ver [perfil de escala](evidence/home-snapshot-scale-profile-2026-12-31.md). |
| PERF-012 | El estado `update-detected` ejecutaba `updateDetectedGlow` indefinidamente en el splash y el aviso, aunque solo comunica que hay una actualización preparándose. | `display-mode.css` limita ambos pulsos a dos ciclos en Full; Lite mantiene cero animaciones. Unit test y Chromium verifican `animationIterationCount=2` en ambas superficies; la descarga y su indicador de progreso siguen operando. No es una medición de batería. |

| PERF-008 | Al cambiar el filtro de periodo, el historial ejecutaba hasta tres veces la misma validación completa de hitos sobre el mismo lote de sesiones: para la tarjeta de hitos, cargas y marcas de revisión. | `records.js` ahora conserva el resultado puro por identidad del arreglo inmutable de sesiones con `WeakMap`; los tres paneles comparten el cálculo y un refresco con otro lote crea un resultado nuevo. `tests.test_records` protege el contrato y el E2E existente compara valores antes/después del filtro. Se reduce el trabajo repetido del hilo principal; no se atribuye ahorro medido de batería ni porcentaje de rendimiento. |
| PERF-009 | El recomendador ordenaba y recorría dos veces el mismo lote de sesiones para obtener volumen medido de 7 días y exposición reciente de 48 horas; además, construía el mismo índice de ejercicios para cada sesión. | `measuredMuscleVolumes` ordena el lote una vez, aporta cada sesión elegible a ambas ventanas en un recorrido y reutiliza mapas de ejercicios por rutina. Las pruebas cubren límites, duplicados, sesiones futuras y resultado visible. En 10,000 sesiones sintéticas, 0.31.0→0.31.1 bajó la mediana del cálculo 19.20 % con salidas idénticas; la cifra es del host Node, no equivale a batería ni rendimiento de un teléfono. Ver [benchmark reproducible](evidence/recommendation-profile-cache-0.31.1-2026-12-31.md). |

| UX-027 | El historial convertía cualquier estado distinto de `completed` en «En curso», ocultando si una sesión había sido abandonada, editada o expirada. | Portada e historial ahora traducen `active`, `completed`, `abandoned`, `edited`, `expired` y `completionKind=partial` a rótulos separados. `tests.test_records_e2e` importa fixtures de los seis estados y comprueba sus etiquetas renderizadas; el contrato de portada protege «Expirada». |

| UX-028 | El conteo del podio y su texto decían «hasta 50 sesiones», aunque el análisis usa todas las sesiones consultadas en seis meses más hasta 50 recientes y la lista visible sí queda limitada a 50. | El indicador visual y el estado accesible ahora muestran el número analizado; el encabezado del listado mantiene el límite separado. `tests.test_records_e2e` verifica con 65 sesiones que el análisis comunica 65 y la lista general renderiza 50. |

- El candidato 0.30.23, SHA `da3158dcbb77bd800e8e19fce12f23b6bc724e9b`,
  pasó localmente 13/13 módulos en 1 321.63 s, con Chromium 149.0.7827.55 y
  Playwright 1.61.0 fijado. Incluye el conteo de 65 sesiones analizadas frente
  al límite visible de 50, zoom, las cuatro rutinas, persistencia y offline.
  Ver [evidencia detallada](evidence/ux-ui-release-0.30.23-2026-12-31.md).
  CI de este commit y la validación física siguen pendientes.

- El candidato 0.30.22, SHA `569afdb9e7c447d05b2ec0823ad3556a7375d74f`, pasó
  localmente 13/13 módulos UX/UI en 1 314.25 s con Chromium 149.0.7827.55 y
  Playwright 1.61.0 fijado. El E2E del historial verificó los seis estados de
  sesión y la suite volvió a validar las seis vistas, zoom, cuatro rutinas,
  IndexedDB y offline. Ver [evidencia detallada](evidence/ux-ui-release-0.30.22-2026-12-31.md).
  CI de este commit y verificación física siguen pendientes.

- El candidato 0.30.24, SHA `98a5161be96908ed6af9cef4485716a0e74bd2c9`, pasó
  localmente 13/13 módulos UX/UI en 1 296.59 s con Chromium 149.0.7827.55 y
  Playwright 1.61.0 fijado. La suite cubrió seis vistas y zoom bloqueado,
  responsividad, Lite, rutinas, persistencia, importación/rollback y offline.
  Ver [evidencia detallada](evidence/ux-ui-release-0.30.24-2026-12-31.md).
  La instalación en dispositivo y la medición física de batería siguen pendientes.

- El candidato 0.30.26, SHA `f8342edcd8f19ecac7061a3b71d014f9b1a68fd3`, pasó
  localmente 13/13 módulos UX/UI en 1 270.14 s con Chromium 149.0.7827.55 y
  Playwright 1.61.0 fijado. Incluye 65 citas de ocho culturistas y los retratos
  locales, zoom bloqueado en seis vistas, cuatro rutinas, almacenamiento,
  importación/rollback y precache offline. Ver
  [evidencia de citas](evidence/bodybuilder-quotes-2026-12-31.md). La prueba
  física en GT 6 y medición de batería siguen pendientes.

- El candidato 0.30.27, SHA `60f28a92432bd5f5346ec095a08964f20f5a6e4a`, pasó
  localmente 13/13 módulos UX/UI en 1 267.57 s con Chromium 149.0.7827.55 y
  Playwright 1.61.0 fijado. El gate confirmó seis vistas con zoom bloqueado,
  navegación, acciones, cuatro rutinas, estados Lite, IndexedDB, actualización
  del Service Worker y rutas offline. También incluye la agregación de periodos
  del historial medida en PERF-010. Ver
  [reporte de suite](evidence/ux-ui-release-0.30.27-2026-12-31.md). La prueba
  física en GT 6 y medición de batería siguen pendientes.

- El candidato 0.30.28, SHA `8781434d7bdf5fcae679950a23d0bc7c254707ff`, pasó
  13/13 módulos del gate UX/UI en 1 263.25 s, con Chromium 149.0.7827.55 y
  Playwright 1.61.0 fijado. El nuevo E2E confirma dos pulsos para ambas
  superficies de actualización; temporizador y gesto sostenido conservan su
  repetición funcional. Ver [evidencia de 0.30.28](evidence/ux-ui-release-0.30.28-2026-12-31.md).
  El workflow obligatorio de GitHub Actions también pasó en el commit
  `45574b071df058464d373ab510f6dfcbb73f06e0` (run 23). La validación física en
  GT 6 y el ahorro de batería siguen pendientes.

- El candidato 0.30.29, SHA `629e081765dd01bc275dc19de9854118d9201122`, pasó
  localmente 13/13 módulos UX/UI en 1 274.27 s con Chromium 149.0.7827.55 y
  Playwright 1.61.0 fijado. En Historial, el globo decorativo se oculta hasta
  560 px para no cubrir la explicación; los seis flujos y el zoom bloqueado
  quedaron incluidos en el gate. Ver [evidencia de 0.30.29](evidence/ux-ui-release-0.30.29-2026-12-31.md).
  El gate UX/UI de CI también pasó en el run 24 para el commit documental
  `6af580751063ebe11ad00d5cd3b3e2d75a0fa20b`; la validación física en GT 6 y la
  medición de batería siguen pendientes.
