# TDD-005 — PWA, perfil local y verificación E2E

La gobernanza de cambios y aceptación sigue la [política Spec-Driven
Development](SDD_POLICY.md).

**Estado:** `In progress`
**Versión:** `0.6`
**Fecha:** `2026-12-18`
**Diseño asociado:** [SDD-004](../03-architecture/SDD-004-generacion-validacion-publicacion-pwa.md)
**Fuentes normativas:** [SRS](../01-requirements/SRS.md), [ADR-013](../03-architecture/adr/ADR-013-perfil-local-y-respaldo-pwa.md), [ADR-014](../03-architecture/adr/ADR-014-progresion-e-horarios-locales-pwa.md), [ADR-015](../03-architecture/adr/ADR-015-base-local-v3-exclusiva.md), [ADR-017](../03-architecture/adr/ADR-017-politica-de-actualizacion-y-cache-pwa.md), [ADR-018](../03-architecture/adr/ADR-018-retencion-manual-de-datos-pwa.md), [ADR-020](../03-architecture/adr/ADR-020-rollback-de-actualizacion-pwa.md), [ADR-026](../03-architecture/adr/ADR-026-verificacion-de-publicacion-pwa.md)

## 1. Objetivo y frontera

Demostrar requisitos PWA, perfil, sesión, historial, respaldo y recursos offline
en pruebas automatizadas y navegador. `FUN-TRN-010..014` se limita al
calentamiento, descanso y omisión interactiva en las fichas web. No se afirma
comportamiento de app Android nativa.

Niveles de evidencia: **A** automatizada, **V** navegador/visual, **H**
dispositivo/validación humana. Un check estático no equivale a E2E.

## 2. Matriz de trazabilidad

| Requisito SRS | Caso | Automatizado | E2E/navegador | Evidencia adicional | Estado de esta ejecución |
|---|---|---|---|---|---|
| FUN-PWA-001 | TST-PWA-001 splash, lectura local, error/reintento y estados separados | `test_homepage_shows_a_brief_splash_until_local_data_initialization_settles`; `test_homepage_exposes_persistent_progress_dashboard` | apertura, fallo IndexedDB, reintento sin pérdida | A+V; fallo real de almacenamiento H | Parcial |
| FUN-PWA-002 | TST-PWA-002 tareas paralelas, recarga al activar y recuperación ante fallo | contratos de inicio en `test_homepage.py`; `test_new_version_startup_failure_rolls_back_to_complete_previous_cache_and_offers_retry` | la actualización activa recarga una vez; fallo crítico devuelve a caché estable y deja reintentar | A+V; Android H | Parcial |
| FUN-PWA-003 | TST-PWA-003 inventario offline, cuatro rutinas, medios y completitud | `test_generated_worker_cache_fingerprint_matches_current_precache`, `test_all_routine_images_are_local_and_packaged`, `test_optional_gifs_reveal_packaged_posters_when_offline`, resto de `test_service_worker.py`, `validate_repository.py`, generador | `scripts/e2e_routine_activity_check.py --offline-only`: cotejo de inventario y carga sin red de medios/imágenes de las cuatro rutinas y fallback de ruta profunda desconocida | A+V; publicación y modo avión en Realme GT 6 H | Parcial |
| FUN-PWA-004 | TST-PWA-004 preferencias ask/always/wifi, permiso por apertura y continuar | `test_network_permission_is_explained_and_chosen_inside_the_splash`; `test_cellular_updates_require_explicit_check_and_use_the_mascot_animation`; `test_network_defer_reason_distinguishes_cellular_from_data_saver` | elegir las tres políticas, tipo de conexión desconocido, ahorro de datos activo y abrir sin descargar | A+V; API de conexión variable | Parcial |
| FUN-PWA-005 | TST-PWA-005 cuota/interrupción preserva caché e historial | marcadores de caché, `QuotaExceededError` y lógica de limpieza en pruebas SW | provocar cuota/fallo de red con datos sintéticos; confirmar versión previa | A+V; cuota Android H | Parcial |
| FUN-PWA-006 | TST-PWA-006 poses diferenciadas y movimiento reducido | `test_homepage_uses_animated_original_pair_outside_install_invitation`; CSS reducido | observar poses, contrastar `prefers-reduced-motion` | A+V; lector de pantalla H | Parcial |
| FUN-PWA-007 | TST-PWA-029 preservar stores y snapshots locales ante actualización | `test_existing_indexeddb_v1_or_v2_is_upgraded_without_deleting_stores_or_local_routine_state`; `test_missing_central_progress_is_recovered_from_local_routine_snapshot` | `scripts/e2e_routine_activity_check.py`: recarga en preparación y descanso conserva actividad y progreso; estado legado sin fecha queda archivado y fuera del avance semanal | A+V; migración con datos reales/Realme GT 6 H | Parcial |
| FUN-PWA-008 | TST-PWA-030 mascota local animada por estado/perfil | `tests/test_mascot_motion.py`; `test_service_worker.py` | `scripts/e2e_routine_activity_check.py`: actividad/descanso con perfiles femenino, masculino y neutral; idle/reducido; imagen 128×128, cambio visible de fotogramas, carga offline | A+V; Realme GT 6 H | Parcial |
| FUN-PWA-009 | TST-PWA-031 actualización inmediata al completar, política de red y caché runtime acotada | `test_detected_pwa_updates_activate_automatically_on_allowed_networks`; `test_updates_are_staged_until_the_application_authorizes_activation`; `test_runtime_cache_is_bounded_to_precache_resources_and_revalidates_http_cache`; fingerprint SW | primera instalación toma control al completar; actualización autorizada activa y recarga al completar; red móvil/desconocida requiere acción de la aplicación; query y rutas fuera de scope no crean caché | A+V; host publicado y Chrome Android H | Parcial |
| FUN-PWA-010 | TST-PWA-032 iconos 192/512 coherentes e incluidos offline | `test_pwa_icon_is_the_shared_mascot_mark`; `test_pwa_precache_derives_installed_icons_from_manifest`; `test_generated_worker_cache_fingerprint_matches_current_precache` | E2E offline carga y decodifica ambos iconos | A+V; Chrome Android instalado H | Parcial |
| FUN-PWA-011 | TST-PWA-033 versión explícita y manifiesto de integridad | `test_homepage_shows_the_active_service_worker_version`; `test_release_manifest_verifies_integrity_and_reuses_unchanged_resources` | versión, `buildId`, tamaño y SHA-256 coinciden; manifiesto divergente impide completar el worker | A+V; host publicado H | Partial |
| FUN-PWA-012 | TST-PWA-034 reutilización incremental por hash | `test_release_manifest_verifies_integrity_and_reuses_unchanged_resources`; `test_worker_downloads_complete_package_before_activating_updates` | solo se descargan recursos sin coincidencia con la caché previa completa más el manifiesto | A+V; medición de tráfico en host/dispositivo H | Partial |
| FUN-PWA-013 | TST-PWA-035 salud de arranque y rollback sin mutar datos | `test_service_worker_serves_stable_cache_after_critical_failure_and_can_retry_candidate`; `test_storage_health_probe_round_trips_and_removes_only_its_temporary_meta_record`; `test_new_version_startup_failure_rolls_back_to_complete_previous_cache_and_offers_retry` | simulación SW confirma caché previa, reintento manual y rechazo fuera de 24 h; runtime confirma lectura/escritura y retiro del registro temporal | Automatizada; Chrome Android y Realme GT 6 pendiente | Parcial |
| FUN-PRO-001 | TST-PRO-001 validar/guardar perfil local | `test_profile_is_saved_and_normalized_in_local_fallback`, contrato de campos | editar y recargar cada campo | A+V | Parcial |
| FUN-PRO-014 | TST-PRO-014 formulario inicial progresivo y redirección solo sin datos | `test_initial_profile_form_is_progressive_and_optional`; `test_profile_editor_closes_and_page_reloads_after_successful_save` | perfil vacío abre formulario simple; perfil existente permanece en portada; extras siguen accesibles | A+V | Parcial |
| FUN-PRO-015 | TST-PRO-015 resumen de portada e historial estadístico local | `tests/test_records.py`; `test_homepage_exposes_persistent_progress_dashboard` | validar filtros 7/30/todo, conteos, gráfica semanal, cargas por ejercicio y detalles de sesión con fixture local; verificar que refrescar no muta datos | A+V | Parcial |
| FUN-PRO-002 | TST-PRO-002 asociación al perfil y migración no destructiva IndexedDB v3 | `test_existing_indexeddb_v1_or_v2_is_upgraded_without_deleting_stores_or_local_routine_state`, schema tests | actualizar desde stores v1/v2 con perfil/sesión/snapshot; verificar mismo contenido y que stores desconocidos no se borran | A+V; migración/restauración H | Parcial |
| FUN-PRO-003 | TST-PRO-003 sesiones recientes sin duplicación | `test_activity_requires_completed_warmup_and_at_least_one_work_set_for_all_routines`, store runtime | completar/reabrir una sesión | A+V | Parcial |
| FUN-PRO-004 | TST-PRO-004 backup v3 export/import, inválido no muta | `test_backup_import_round_trip_preserves_profile_and_session_summary`; `test_backup_import_rejects_older_schemas` | exportar, limpiar fixture y restaurar; comparar todo antes/después | A+V; restauración de release H | Parcial |
| FUN-PRO-005 | TST-PRO-005 avatar por sexo y variante general offline | `test_homepage_derives_effort_mascot_from_profile_sex`, inventario SW | cambiar selector y revisar imagen/alt en viewport móvil | A+V | Parcial |
| FUN-PRO-006 | TST-PRO-006 onboarding a perfil solo si vacío | `test_profile_and_progress_reads_are_gated_by_installation`; contrato de homepage | perfil vacío vs definido, conservar hash y avance | A+V | Parcial |
| FUN-PRO-007 | TST-PRO-007 motivación contextual y frases atribuidas | `tests/test_progress_store_runtime.py`; `test_motivation_quotes_alternate_credited_featured_and_original_across_days`; `scripts/e2e_routine_activity_check.py --quote-only` | validar motivación contextual con historial vacío/reciente/antiguo; alternar citas traducidas de al menos seis culturistas con fuente enlazada y frase original Gymratik; distinguir visualmente cada tipo, evitar repetir la frase anterior, usar iniciales sin retrato y conservar fallback original offline | A+V sintético; E2E móvil 320–530 px; [evidencia](evidence/sdd-quotes-2026-12-02.md) | Parcial: pendiente completar los escenarios de contexto de portada |
| FUN-PRO-008 | TST-PRO-008 reps/carga/historial/progresión; no mutación automática | `test_repetition_selector_uses_exercise_range_plus_four_without_defaulting`, `test_capture_persists_only_completed_sets_with_valid_repetitions` | `scripts/e2e_routine_activity_check.py`: selectores de cada ejercicio, gesto, limpiar valores, entrada decimal, cambio kg/lb y progreso de una serie por rutina | A+V; dispositivo H | Parcial |
| FUN-PRO-009 | TST-PRO-009 días frecuentes y avisos flexibles de primer plano | contratos de perfil/runtime | editar días, descartar, ya entrenado, reabrir portada | A+V; PWA cerrada explícitamente fuera | Parcial |
| FUN-PRO-010 | TST-PRO-010 nombre local con `textContent` | `test_homepage_exposes_local_profile_and_backup_controls` y análisis de interpolación | nombre con caracteres HTML se presenta como texto | A+V | Parcial |
| FUN-PRO-011 | TST-PRO-011 gate no instalado/instalado | `test_uninstalled_browser_cannot_read_or_write_profile_or_progress`; homepage gate tests | pestaña: navegar/consultar sin progreso; modo instalado: perfil disponible | A+V; Android H | Parcial |
| FUN-PRO-012 | TST-PRO-012 reanudar sesión activa y avanzar por última rutina de la semana actual | `test_homepage_selects_active_session_or_next_routine_from_latest_activity`; `test_homepage_cta_continues_a_session_started_today_even_before_first_set` | sesión reciente en la misma semana propone el siguiente día; sesión activa hoy con cero series muestra `Continuar Día N` y abre esa rutina; Día 4 → Día 1 | A+V; Realme GT 6 H | Parcial |
| FUN-PRO-016 | TST-PRO-016 rollover semanal archiva todas las capturas previas sin duplicarlas ni contaminar la rotación | `test_home_dashboard_rolls_previous_week_state_but_preserves_a_session_started_today`; `test_home_dashboard_clears_unscoped_legacy_completion_before_it_can_be_adopted`; `test_unscoped_legacy_completion_is_reset_instead_of_adopted_as_current_week`; `test_previous_week_progress_is_excluded_from_current_plan_without_deleting_history`; `test_homepage_weekly_rotation_ignores_previous_week_history` | avanzar reloj a lunes local; conservar historial previo, pero iniciar la rotación en Día 1 si no hay actividad esta semana; si hay actividad esta semana, proponer el día siguiente; la sesión activa de hoy conserva prioridad | A; E2E móvil y zona horaria H pendientes | Parcial |
| FUN-PRO-017 | TST-PRO-017 ubicación y formato de datos | prueba de contenido y export/import v3 | verificar en perfil el origen, IndexedDB v3, clave fallback, snapshots/archivo JSON localStorage y JSON `gymratik-backup` esquema 3 | A+V | Partial |
| FUN-PRO-018 | TST-PRO-018 solo borrar mediante acción manual confirmada | pruebas de llamadas de borrado, importación y reset | instalación/actualización/rotación no borra; reset e importación reemplazante piden confirmación; revisar límites de limpieza externa | A+V; reinstalación física H | Partial |
| FUN-PRO-013 | TST-PRO-013 edición decimal, captura ±150 kg y límites estables durante arrastre | `test_all_26_exercises_have_explicit_orientative_load_profiles`; `test_machine_load_conversion_keeps_real_stack_steps_and_saved_kilograms`; `test_orientative_load_range_is_150kg_each_side_and_slider_bounds_stay_fixed_during_drag` | comprobar los 26 perfiles de carga que cubren las 28 tarjetas de los cuatro días; fórmula `max(0, referencia−150)` / `referencia+150`; conversión exacta a lb; persistencia de carga manual sin ajustarla al paso orientativo; límites no mutantes al arrastrar | A+V; referencias calibrables por persona/aparato; capacidad mecánica instalada sin identificar | Parcial |
| FUN-PRO-019 | TST-PRO-019 formato uniforme de las cuatro rutinas, pills de serie sin duplicar y retención ante reinicio cancelado/confirmado | `tests/routines/test_canonical_routines.py`: orden y unicidad de encabezado, referencia, prescripción, control y técnica en todas las tarjetas; el historial muestra solo el máximo validado y su fecha; pills de serie solo junto al control, con paleta estable por ordinal. `scripts/e2e_routine_activity_check.py`: recorrido de cada serie de los 28 ejercicios y sus pills antes, durante y después de completar; la preparación no elimina sus nodos; formato kg/lb y Enter manual; técnica colapsada con estructura común; cancelar sin mutar y confirmar sin borrar perfil, historial, archivo ni otros días | Pruebas estructurales canónicas y E2E sintético móvil de los cuatro días | A+V sintético; dispositivo H | Parcial |
| FUN-PRO-020 | TST-PRO-020 pills semanales y recomendación de rutina basada en volumen muscular reciente | `test_muscle_volume_profiles_match_all_canonical_exercises_and_series`; `test_homepage_weekly_recommendation_uses_rolling_muscle_volume_without_changing_weekly_pills`; `test_homepage_weekly_pills_and_recommendation_use_local_completed_training`; `test_homepage_cta_continues_a_session_started_today_even_before_first_set`; `test_homepage_copy_matches_start_cta_when_selecting_next_routine` | validar los perfiles y sus series contra las cuatro rutinas canónicas; volumen móvil de 7 días, exposición secundaria fraccional, datos heredados incompletos y sin datos, sesiones parciales, solapamiento cautelar de 48 h, pills solo en semana local, las cuatro rutinas como candidatas de rotación y recuperación al completar todo el ciclo | A+V sintético; Playwright móvil y dispositivo H pendientes | Partial |
| FUN-PRO-021 | TST-PRO-021 justificar recomendación en primer plano y transición respetuosa del movimiento | `test_homepage_prioritizes_next_session_and_gym_flow`; `test_homepage_copy_matches_start_cta_when_selecting_next_routine`; pruebas CSS/JS de perfil y registros | texto junto al CTA y accesible como estado; explica rotación cuando no hay registros musculares; perfil expandible y sesiones desplegables con transición breve; animaciones decorativas se pausan con pestaña oculta; `prefers-reduced-motion` elimina el movimiento | A+V; verificación visual móvil pendiente | Partial |
| FUN-PRO-022 | TST-PRO-022 selector de discos en lb y kg | `tests.test_plate_picker_contract`; `tests.routines.test_canonical_routines` | ambas unidades visibles en móvil; activo local precargado; suma y chips mezclados; añadir/quitar/limpiar; límites del perfil; modal cierra con aplicar/Escape/botón; entrada/salida/bump animados y reduced motion | A estática; E2E visual móvil pendiente | Parcial |
| FUN-TRN-023 | TST-TRN-023 señal única en los últimos 3 s de calentamiento, preparación y descanso | `test_all_routines_expose_final_countdown_feedback` | las cuatro rutinas comparten tono, vibración y pulso visual; solo una señal por cuenta regresiva activa en primer plano; preferencias apagadas suprimen señal; recarga no reproduce señales al abrir; movimiento reducido quita la animación | A+V sintético; E2E móvil de temporizadores pendiente | Partial |
| NFR-REL-001 | TST-PWA-012 serie confirmada después de cierre inesperado | persistencia de capture y v3 | cerrar/reabrir tras guardar; no borrar datos del usuario | A+V; process death H | Parcial |
| NFR-PRF-001 | TST-PERF-001 presupuesto de recursos y reloj ocioso | `tests.test_compress_raster_assets`; `tests.routines.test_battery_motion`; validación de manifiesto/medios | 4 rutinas, animaciones originales, inicio/fin de sesión y temporizador inactivo/activo; FPS, carga y energía en navegador/dispositivo | manifiesto ≤42 000 000 bytes; JPEG/WebP estáticos con dimensiones iguales y PSNR ≥42 dB; animaciones omitidas; verificación física pendiente | Parcial |
| FUN-TRN-010 | TST-TRN-010 preparación fija de 16 s para aproximación y cada serie | contrato persistente en las cuatro rutinas | `scripts/e2e_routine_activity_check.py`: probar aproximación, primera serie, series posteriores al descanso y reanudación tras recarga; comprobar el vencimiento completo | A+V; Realme GT 6 H | Parcial |
| FUN-TRN-011 | TST-TRN-011 mantener 5 s para omitir descanso | `test_series_flow_uses_one_button_and_enforces_minimum_rest`; `test_all_routines_expose_direct_decimal_load_entry_and_hold_feedback`; `test_hold_progress_style_is_shared_and_survives_button_state_backgrounds` | progreso visible y uniforme en los cuatro días y sus 28 ejercicios; liberar temprano cancela y reinicia; teclado, tacto y puntero; respetar el mínimo; `prefers-reduced-motion` elimina el pulso, no el llenado; omitir ejercicio conserva el patrón visual con 10 s | contrato CSS/Python; E2E móvil pendiente; Realme GT 6 H | Parcial |
| FUN-TRN-012 | TST-TRN-012 mantener 10 s para omitir ejercicio sin falsear series | `test_all_routines_expose_direct_decimal_load_entry_and_hold_feedback`; `test_skipped_exercise_advances_completion_without_fabricating_sets` | mantener, liberar temprano, revisar progreso y deshacer | A+V; Realme GT 6 H | Parcial |
| FUN-TRN-013 | TST-TRN-013 cierre manual parcial preserva progreso | `test_partial_session_capture_is_closed_and_distinguishable`; prueba de contrato del control en las cuatro rutinas | iniciar sesión, confirmar una serie, dejar otra sin confirmar, cerrar sesión parcial y recargar; historial marca «Terminada · parcial» y conserva solo series confirmadas. Al completar todas las series, el control de cierre parcial queda oculto | runtime A+V; dispositivo H | Parcial |
| FUN-TRN-014 | TST-TRN-014 Enter solo guarda carga; cada celebración requiere registro de serie confirmado | `test_enter_only_commits_load_and_celebration_requires_a_recorded_series`; contrato aplicado a las cuatro rutinas | Enter guarda el valor sin completar ni celebrar; cancelar el diálogo no cambia conteo ni celebra; completar con datos o confirmar omitirlos registra una vez y celebra | A contractual; E2E navegador V pendiente | Parcial |
| FUN-TRN-021 | TST-TRN-021 gráficas de sesión y mapa muscular usan solo series confirmadas | `test_session_completion_graphs_confirmed_series_and_muscle_zones_on_all_days`; `validate_completed_session_celebration` | completar cada rutina sintéticamente; exigir anillo 100 %, ilustraciones anatómicas locales cargadas, barras por zona al 100 % cuando las series prescritas estén completas y animación `muscleGrowthPulse`; probar variante de mascota configurada y movimiento reducido | A+V; dispositivo H | Parcial |
| FUN-TRN-022 | TST-TRN-022 cada descanso respeta el mínimo declarado por ejercicio | `test_rest_intervals_match_all_routine_cards_and_minimum_timer_contract` | cotejar 28 rangos con las tarjetas canónicas; verificar que el extremo inferior es el umbral del temporizador, que un valor único no se acorta y que el descanso se mantiene separado de los 16 s de preparación | A; navegador móvil V pendiente | Parcial |
| NFR-REL-002 | TST-PWA-013 retry idempotente | `test_progress_store_serializes_writes_and_merges_fallback`, temporales | reintentar mismo evento y comprobar una sola fila | A+V | Parcial |
| NFR-AVA-001 | TST-PWA-014 shell y fichas sin Internet | inventario y cache-first tests | instalar paquete, modo avión, abrir cuatro días | A+V; modo avión H | Pendiente H |
| NFR-REC-001 | TST-PWA-015 restauración íntegra v3 | round-trip/invalid schema tests | comparar perfil, progreso, sesión, actividad y rendimiento | A+V; gate de release H | Parcial |
| NFR-SEC-002 | TST-PWA-020 ausencia de secretos | `validate_repository.py` | revisar bundle publicado y consola/logs | A+V | Parcial |
| NFR-SEC-003 | TST-PWA-021 entradas locales no confiables | import v3 rechaza esquemas inválidos | probar JSON corrupto, grande, mal tipado y nombre HTML | A+V | Parcial |
| NFR-PRI-001 | TST-PWA-022 retención de imágenes | PWA no captura ni persiste fotos personales | verificar import/export e IndexedDB no guardan fotos | A | Parcial |
| NFR-PRI-002 | TST-PWA-023 logs sin contenido personal por defecto | static/runtime log tests | simular error de perfil y revisar console/logs | A+V | Parcial |
| NFR-PRI-003 | TST-PWA-024 no guardar tokens/credenciales | PWA no implementa autenticación | escanear `localStorage`, IndexedDB y bundle | A | Parcial |
| NFR-USA-001 | TST-PWA-025 acción única y límite de acciones | `test_series_flow_uses_one_button_and_enforces_minimum_rest` | completar, descanso, hold 5 s y siguiente serie en cada día | A+V | Parcial |
| NFR-USA-002 | TST-PWA-026 estado textual además de color | labels/status y anunciadores | lector de pantalla, foco/teclado y contraste | A+V; accesibilidad H | Parcial |
| NFR-MAI-002 | TST-PWA-027 cambio arquitectónico con ADR | revisión de docs/ADR | revisar diff de arquitectura | A | Aplicable si hay cambio arquitectónico |
| NFR-COM-001 | TST-PWA-028 compatibilidad de contratos/migración | schema v3 y rechazo v1/v2 | importar/actualizar desde bases de fixture | A+V | Parcial |

Las mediciones físicas de batería, CPU y FPS siguen pendientes en navegador y
dispositivo; el gate estático del paquete y del reloj ocioso se cubre con
`TST-PERF-001`. `NFR-PRI-001` limita el alcance: la PWA no captura ni persiste
fotos personales.

## 3. Definición de casos

### Casos de inicio/actualización

- **TST-PERF-001 — Recursos y trabajo ocioso:** sumar `size` de `release-manifest.json` y exigir ≤42 000 000 bytes; inspeccionar recompresión estática a calidad 95 con dimensiones preservadas y PSNR ≥42 dB; verificar que el compresor omite todos los GIF/WebP animados; en los cuatro días comprobar que no queda intervalo de 1 s sin reloj activo, que se inicia con calentamiento/preparación/sesión y se cancela al cerrar, y que el intervalo activo mantiene 1 s. La energía, el FPS y el tiempo de carga necesitan navegador y dispositivo reales; no se infieren del tamaño del paquete.

- **TST-PWA-001 — Splash y lectura local:** abrir con almacén vacío, demora y fallo de lectura. El texto identifica fase; reintento conserva datos y el splash no termina antes del resultado local.
- **TST-PWA-002 — Paralelismo y timeout:** bloquear actualización hasta 20 s y lectura local independientemente. La UI permite continuar con versión completa sin recarga de sesión activa.
- **TST-PWA-003 — Inventario offline y actualización:** regenerar `sw.js` y comprobar que su fingerprint coincide con el contenido actual de cada recurso precacheado (`test_generated_worker_cache_fingerprint_matches_current_precache`). `scripts/e2e_routine_activity_check.py` instala el worker en contexto aislado, espera el marcador completo, comprueba cada ruta del precache y recorre las cuatro fichas sin red; imágenes fallidas de GIF didácticos opcionales deben revelar un poster local decodificado. La prueba de publicación de una versión nueva sobre una instalación física y preservación con cuota/red interrumpida sigue pendiente.
- **TST-PWA-004 — Preferencias de red:** comprobar `ask` inicial, `always`, `wifi`, permiso de una apertura, conexión desconocida, estimación y opción de continuar.
- **TST-PWA-005 — Fallo de instalación:** simular cuota y respuesta de red interrumpida. Se conserva caché anterior completa e historial; se borra solo la parcial y se reintenta una vez.
- **TST-PWA-006 — Animación accesible:** comprobar dos fases de los personajes, `prefers-reduced-motion`, pose estática y estado legible.

### Casos de perfil local

- **TST-PRO-001 — Edición de perfil:** guardar campos permitidos, rechazar valores fuera de formato y reabrir con valores conservados sin red.
- **TST-PRO-002 — Perfil y esquema v3:** crear esquema actual; fixture v1/v2 añade stores actuales sin borrar stores o claves locales según ADR-015.
- **TST-PRO-003 — Historial reciente:** completar/reabrir una sesión y comprobar estado, fecha, rutina y series sin duplicados.
- **TST-PRO-004 — Backup v3:** exportar e importar datos de fixture; comparar perfil, progreso, sesiones, actividad y rendimiento. Versión inválida no modifica nada.
- **TST-PRO-005 — Avatar:** cambiar variante en vivo, verificar texto alternativo y recursos offline; selección desconocida usa variante general.
- Las definiciones canónicas de TST-PRO-006 y TST-PRO-007 están en `TEST_STRATEGY.md`; las de TST-PRO-008, TST-PRO-009 y TST-PRO-010 están en `TDD_SDD_SERIES.md`. Esta matriz las referencia sin duplicar su definición.
- **TST-PRO-011 — Gate instalado:** pestaña permite consultar rutinas sin leer/escribir perfil/progreso; modo instalado habilita ambos.
- **TST-PRO-012 — Rotación de rutina:** sesión activa de hoy continúa; actividad más reciente en Día 1 de ayer propone Día 2; Día 4 envuelve al Día 1.
- **TST-PRO-013 — Edición precisa de carga:** tocar el valor abre entrada decimal, aplica límites y actualiza slider/borrador; cambiar kg/lb conserva conversión. Incrementos de máquina no se presumen sin modelo identificado.
- **TST-PRO-014 — Formulario inicial progresivo:** perfil vacío abre el editor con solo nombre y selección de mascota visibles; campos opcionales avanzados permanecen cerrados. Perfil con datos guardados no cambia la ruta ni expande el editor. Guardar un perfil aún vacío muestra validación y no cierra el onboarding como si estuviera completo.
- **TST-PRO-015 — Consulta estadística local:** con sesiones sintéticas en varias fechas locales, el selector filtra por periodo y las tarjetas, la tendencia semanal, la distribución por rutina, las cargas por ejercicio y el historial coinciden con los datos guardados. Verificar la comparación de sesión reciente/anterior y semana/mes en curso contra el mismo tramo del periodo previo; al comparar mes, igualar días transcurridos y limitar ambos cortes al último día si el periodo previo es más corto. Los gráficos resumen 12 semanas, 14 días y 6 meses. Cubrir cortes inclusivos, historial vacío, una sola sesión, viewport de 320 px y `prefers-reduced-motion`. Confirmar que la vista es de solo lectura, solo llama a `getHistory`, representa texto mediante `textContent` y no cambia perfil, sesiones ni progreso; la aproximación no se suma a series ni repeticiones normales.
- **TST-PRO-019 — Uniformidad y retención del progreso:** verificar en los cuatro días que cada ficha contiene exactamente un bloque de control de carga, un control de series y un acordeón de técnica dentro de `.coach`, en el mismo orden y sin bloques duplicados; cada ficha presenta cuatro métricas y el acordeón cerrado Posición, Movimiento y Evita. El historial muestra solo el máximo validado y su fecha. El E2E comprueba una pill por serie prescrita antes, durante y después de registrarla: ordinales completos y en orden, repeticiones/carga de cada registro, tiempo transcurrido de la serie activa, tiempo guardado de las completadas y estado pendiente u omitido sin datos ficticios. Las pills aparecen una sola vez junto al control y conservan colores estables por ordinal. La carga se representa en kg con máximo un decimal y en lb con hasta dos decimales para conservar la conversión indicada; Enter confirma el valor manual sin registrar una serie. Cancelar «Reiniciar día» no cambia almacenamiento; confirmar limpia únicamente el progreso semanal de esa rutina y conserva perfil, historial, archivo y snapshots de los demás días.
- **TST-PWA-029 — Actualización no destructiva:** fixtures IndexedDB v1/v2 conservan stores y datos existentes mientras crean los actuales; fallback v1 y snapshots `fitlovers-dayN-series-v1` no se eliminan.
- **TST-PWA-030 — Mascota de actividad:** validar existencia, transparencia, tamaño 128×128 y cadencia mínima 24 fps de cada GIF y pose estática; en cuatro rutinas comprobar estado visual de actividad/descanso, selección local femenina/masculina y fallback neutral; comprobar ocultamiento en idle/preparación, `prefers-reduced-motion` y disponibilidad sin red.
- **TST-PWA-031 — Activación inmediata y caché acotada:** validar que solo la primera instalación se activa automáticamente tras completar el precache; la portada autoriza la activación de una actualización completa según la política vigente. En `ask`, móvil o conexión desconocida, no se inicia una comprobación desde la aplicación hasta una acción manual. Variantes con query y GET fuera del inventario no crean entradas de caché (`test_detected_pwa_updates_activate_automatically_on_allowed_networks`, `test_updates_are_staged_until_the_application_authorizes_activation`, `test_runtime_cache_is_bounded_to_precache_resources_and_revalidates_http_cache`). La activación del navegador y el tráfico real requieren prueba instalada.
- **TST-PWA-032 — Iconos instalables y offline:** validar PNG rasterizados de 192×192 y 512×512 contra las dimensiones declaradas en el manifiesto, su inclusión derivada en el precache y su decodificación en el E2E offline.
- **TST-PWA-033 — Manifiesto y verificación de integridad:** comprobar que `app-version.json`, la versión de portada, el Service Worker y `release-manifest.json` coinciden; validar SHA-256, tamaños, `generatorSha256` y `buildId` de los recursos. `test_homepage_shows_the_active_service_worker_version` y `test_release_manifest_verifies_integrity_and_reuses_unchanged_resources` cubren contratos estáticos/locales; respuesta divergente y descarga corrupta requieren simulación de Service Worker en navegador.
- **TST-PWA-034 — Reutilización incremental:** verificar que el worker considera solo una caché marcada completa, compara tamaño y SHA-256 y toma la ruta de descarga para recursos ausentes o distintos. `test_release_manifest_verifies_integrity_and_reuses_unchanged_resources` comprueba el manifiesto local y el contrato generado; medir bytes realmente transferidos con inventario intacto y con un recurso cambiado queda pendiente para navegador y host publicados.
- **TST-PWA-035 — Estabilización/rollback de versión:** activar una candidata con caché previa completa, provocar error crítico, comprobar que se sirve el shell estable, la versión personal de entrenamiento no se reemplaza y el botón reintenta manualmente; validar escritura/lectura temporal en `meta` y rechazo del rollback después de 24 h. Automatizado: `test_service_worker_serves_stable_cache_after_critical_failure_and_can_retry_candidate`, `test_storage_health_probe_round_trips_and_removes_only_its_temporary_meta_record` y `test_new_version_startup_failure_rolls_back_to_complete_previous_cache_and_offers_retry`. Chrome Android/Realme GT 6 y almacenamiento al límite siguen pendientes.
- **TST-PWA-036 — Publicación servida:** comparar contra el commit del evento de `main` la versión y el manifiesto completos; validar versión/build ID en `sw.js`, versión visible en portada y estado HTTP 200 de cada ruta única precargada. `tests/test_verify_published_pwa.py` cubre divergencia, rutas inaccesibles y rutas inválidas; el flujo `verify-published-pwa` ejecuta esas pruebas y consulta el host en cada push, esperando propagación con límite temporal.
- **TST-MED-007 — Técnica y geometría de animaciones propias:** antes de integrar un recurso, revisar individualmente las cuatro poses contra las referencias exactas del ejercicio. Registrar el ángulo didáctico elegido y verificar orientación del personaje respecto a la máquina, asiento/apoyos, agarre, puntos de contacto, piezas móviles/pivotes, trayectoria y extremos del recorrido. Rechazar si el personaje mira o trabaja en sentido contrario, queda de espaldas al punto de trabajo, usa la pieza incorrecta, pierde un apoyo, cambia de escala/ángulo entre poses o la máquina cambia de geometría. Revisar inicio, final, los dos intermedios y el bucle; que renderice no demuestra técnica correcta.
- **TST-TRN-010 — Preparación reanudable:** aproximación y cada serie efectiva requieren 16 s; recarga durante la preparación conserva el vencimiento y reanuda solo el tiempo restante. Verificar la secuencia de tarjetas, referencias visuales, métricas y controles en los cuatro días a 320–430 px.
- **Lectura del descanso:** en cada rutina, avanzar el reloj sintético 3 s durante un descanso y comprobar que la pastilla coincide con el tiempo transcurrido desde `restStartedAt`, mientras el contador y el botón siguen mostrando tiempo restante; completar el ejercicio debe retirar los temporizadores activos de esa tarjeta.
- **TST-TRN-011 — Omisión de descanso:** mantener 5 s muestra el mismo llenado gradual y pulso en los 28 ejercicios; soltar antes cancela y restablece el progreso; el teclado y el tacto activan el mismo umbral; iniciar antes del descanso mínimo solo ocurre tras mantener el tiempo completo. El movimiento reducido conserva el indicador de avance, y el control de omisión de ejercicio usa la misma señal con 10 s.
- **TST-TRN-022 — Descansos prescritos:** para las 28 tarjetas, cotejar extremo inferior y superior del descanso recomendado; verificar en navegador que ninguna serie empieza antes del extremo inferior y que un valor único no activa tolerancia inferior. Registrar que los rangos son guías prácticas por ejercicio, no un óptimo universal.
- **TST-TRN-012 — Omisión de ejercicio:** mantener 10 s completa la acción, un toque/soltar antes no lo hace; el resumen marca omitido, no aumenta series ni registros de rendimiento y deshacer lo revierte.
- **TST-TRN-013 — Cierre parcial:** confirmar el diálogo termina la sesión con `completionKind=partial`; una serie no confirmada sigue pendiente; se guarda en el almacén local, se reabre con el mismo estado y el resumen/historial la distingue de una rutina completa. Cancelar el diálogo no altera el estado.
- **TST-TRN-014 — Carga manual y celebración:** Enter confirma solo el valor de carga; completar una serie con repeticiones/carga o confirmar su omisión registra exactamente una vez y emite `gymratik:series-completed`; cancelar la confirmación no cambia el progreso ni celebra.
- **TST-TRN-021 — Gráficas del cierre:** en cada rutina, confirmar una sesión completa y comprobar que el anillo alcanza 100 %, las ilustraciones anatómicas locales cargan, cada barra usa confirmadas/prescritas y alcanza 100 % al completar su zona, y las imágenes tienen la animación declarada. El texto aclara que la animación es decorativa y no mide crecimiento; verificar también movimiento reducido y la mascota configurada.

### Casos no funcionales aplicables

- **TST-PWA-012 — Persistencia tras cierre:** guardar serie y reconstruir sesión desde almacenamiento tras cerrar/reabrir; no borrar la base para la prueba.
- **TST-PWA-013 — Idempotencia:** repetir la misma captura y comprobar un registro lógico y estadísticas estables.
- **TST-PWA-014 — Offline:** servir shell y cuatro rutinas tras precache y modo avión; verificar imágenes esenciales y marcar evidencia H solo en dispositivo real.
- **TST-PWA-015 — Restauración:** round-trip v3 y comparación exacta de entidades; requiere gate humano de release.
- **TST-PWA-020 — Secretos:** escanear repo y recursos servidos; no incluir tokens/contraseñas en source o logs.
- **TST-PWA-021 — Entrada no confiable:** importar JSON corrupto, estructura profunda/grande y nombre con HTML; rechazar sin cambio parcial ni ejecución.
- **TST-PWA-022 — Retención de imágenes:** confirmar que PWA no captura ni persiste fotos personales; no atribuirle capacidades de borrado inexistentes.
- **TST-PWA-023 — Logs privados:** provocar errores con datos de fixture y revisar consola/logs sin nombre, fecha de nacimiento ni contenido de registro.
- **TST-PWA-024 — Sin credenciales:** buscar tokens/contraseñas/identificadores de autenticación en `localStorage`, IndexedDB y bundles.
- **TST-PWA-025 — Esfuerzo de serie:** en cada día, acción única y máximo dos acciones deliberadas para completar una serie normal; descanso mínimo bloquea.
- **TST-PWA-026 — Estado no solo color:** probar pendiente/estimado/confirmado con texto, foco y tecnología asistiva; reporte de contraste aparte.
- **TST-PWA-027 — ADR:** cualquier modificación de responsabilidades, almacenamiento o protocolo de actualización incluye ADR aprobado/versionado.
- **TST-PWA-028 — Compatibilidad:** fixtures de esquema v3 aceptan; v1/v2 se rechazan o pasan por migración declarada, nunca por conversión silenciosa.

## 4. Casos transversales de rutina

Para cada tarjeta de cada día se verifica:

1. Hay exactamente una acción de serie visible como máximo; cambia entre
   iniciar, completar, descanso y siguiente serie. El control de calentamiento
   no se cuenta como botón de serie.
2. No se confirma una serie antes de que venza el mínimo de descanso. Mantener
   pulsado durante 5 s omite el descanso y prepara la serie siguiente; el
   llenado indica cuánto falta y soltar antes cancela sin iniciar serie.
3. Selector de repeticiones usa enteros de `min` a `max+4`; un rango `8–12`
   produce `8..16`, no la cadena prescrita ni un rango global. El deslizador y
   los controles `−/+` comparten los límites; el valor elegido se anuncia,
   queda en el borrador y no confirma una serie por sí solo. En los extremos,
   el control correspondiente queda deshabilitado. El estado activo/foco es
   perceptible y la animación de pulsación respeta `prefers-reduced-motion`.
   `test_repetition_selector_uses_exercise_range_plus_four_without_defaulting`
   comprueba contratos y los cuatro días; `scripts/e2e_routine_activity_check.py`
   verifica en Chromium los gestos básicos, limpieza, edición decimal y unidades.
   La ejecución en dispositivo físico sigue pendiente.
4. Cada rutina usa un espacio de claves distinto. No se confunden borrador,
   serie confirmada, historial ni caché de recursos.

5. Calentamiento y preparación previa a la serie conservan el vencimiento persistido de 16 s. Si se
   recarga la PWA durante la cuenta, se recupera el vencimiento persistido.
6. El control independiente de omisión de ejercicio requiere 10 s sostenidos,
   muestra feedback y registra un estado omitido distinto de series completadas.
7. Tocar el número de carga permite introducir un decimal válido, sincronizado
   con el deslizador. No se calibran saltos de máquinas sin identificar el
   modelo físico y su stack.

## 5. Comandos reproducibles disponibles

```powershell
python scripts/validate_repository.py
python scripts/validate_contracts.py
python -m unittest discover -s tests -p 'test_*.py' -q
python scripts/e2e_routine_activity_check.py
python scripts/validate_canonical_routines.py
python scripts/validate_routine_media.py
python scripts/build_mascot_motion_gifs.py
python scripts/build_pwa_service_worker.py
git diff --check
```

`scripts/e2e_routine_activity_check.py` es el driver E2E reproducible de navegador
para cuatro rutinas, controles y actividad visual; requiere Playwright para
Python y Chromium disponible. No es una prueba CI hasta integrarse al pipeline.
La emulación móvil no equivale a validar instalación, publicación, modo avión ni
gestos en un Realme GT 6 físico; esos casos **H** siguen pendientes.

## 6. Estado y cierre

La matriz no cambia requisitos existentes ni convierte objetivos de Realme GT
6 en medidas de escritorio. Mantener `In progress` hasta que cada fila tenga
artefacto reproducible, resultado real y limitaciones. Actualizar
`TRACEABILITY.md` junto con esta tabla al cerrar cada caso.
