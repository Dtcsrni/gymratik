# Changelog

Los cambios publicados de la PWA siguen Keep a Changelog y SemVer 2.0.0 según la [política SDD-005](docs/03-architecture/SDD-005-pwa-semver-release-policy.md).

## [Unreleased]

## [0.34.0] - 2027-01-02

### Added

- Se reconstruye la interfaz PWA con portada de instalación y cinco destinos: Hoy, Plan, Entrenar, Progreso y Perfil.
- Se agrega guía híbrida de entrenamiento, historial con gráfica y detalles, colección gamificada con equipamiento, y persistencia local de cosméticos en IndexedDB.
- Se conserva la importación de respaldos 3 y 4 y se exporta el esquema 5; el paquete offline sigue incluyendo 257 recursos.

## [0.33.0] - 2026-12-31

### Added

- El catálogo queda en 120 citas atribuidas de diez culturistas, con sus retratos locales acreditados y rotación disponible sin conexión.

## [0.32.0] - 2026-12-31

### Added

- Se amplía el catálogo a 76 citas atribuidas de diez culturistas con dos nuevos retratos locales licenciados; la rotación y los créditos siguen disponibles sin conexión.

## [0.31.1] - 2026-12-31

### Fixed

- El recomendador reutiliza los índices de ejercicios por rutina al analizar sesiones, en lugar de reconstruirlos por cada fila.

## [0.31.0] - 2026-12-31

### Added

- Las rutinas rotan 65 citas atribuidas y traducidas de ocho culturistas, con fuente y retrato local acreditado. Se eliminan frases originales de Gymratik y se excluyen citas con autoría ambigua.

## [0.30.30] - 2026-12-31

### Changed

- Las fotos incrustadas de Día 1 y Día 2 ahora son archivos locales deduplicados, con MIME correcto y carga diferida; siguen incluidas en el paquete offline.

## [0.30.29] - 2026-12-31

### Fixed

- En móvil, el globo decorativo del historial ya no tapa la explicación de los datos locales.

## [0.30.28] - 2026-12-31

### Fixed

- Se limita a dos pulsos el brillo de aviso de actualización en modo completo mientras prepara el paquete.

## [0.30.27] - 2026-12-31

### Changed

- El historial calcula en una pasada compartida las comparaciones de semana y mes, y suma una vez las repeticiones por sesión antes de aplicar sus rangos.

## [0.30.26] - 2026-12-31

### Changed

- La motivación de las cuatro rutinas ahora rota 25 citas atribuidas a ocho culturistas, con traducción al español, enlaces de fuente y retratos locales con crédito. Se retiraron las frases originales de Gymratik del catálogo y del respaldo offline.

## [0.30.25] - 2026-12-31

### Changed

- IndexedDB v8 agrega una proyección compacta y transaccional para las recomendaciones de portada; migra el historial existente y conserva los registros completos como fuente de verdad.

## [0.30.24] - 2026-12-31

### Fixed

- El recomendador comparte una sola ordenación y análisis para los volúmenes de siete días y 48 horas, conservando sus criterios independientes.

## [0.30.23] - 2026-12-31

### Fixed

- El conteo del análisis de hitos coincide con las sesiones consultadas; el límite de 50 se comunica solo para la lista general.

## [0.30.22] - 2026-12-31

### Fixed

- El historial y la portada distinguen sesiones activas, completas, parciales, abandonadas, editadas y expiradas.

## [0.30.21] - 2026-12-31

### Fixed

- El historial comparte entre sus paneles el análisis validado de la misma captura local; cambiar el filtro deja de repetir la clasificación de hitos.

## [0.30.20] - 2026-12-31

### Fixed

- Antes de reemplazar datos, la importación valida el respaldo y muestra un resumen accesible de su contenido; los errores de JSON, versión y límites ahora tienen mensajes accionables.

## [0.30.19] - 2026-12-31

### Fixed

- El hero de hitos permite que la columna móvil de CSS Grid se contraiga al ancho disponible, evitando que el título se desborde en Chromium a 320 px.

## [0.30.18] - 2026-12-31

### Fixed

- El título de hitos queda limitado al ancho útil de la tarjeta en pantallas de 320 px, incluso cuando cambia la métrica de fuente del navegador.

## [0.30.17] - 2026-12-31

### Fixed

- Se desactiva el zoom de página móvil en portada, historial y rutinas, con una política común en las seis vistas y el generador canónico.

## [0.30.16] - 2026-12-31

### Fixed

- El encabezado de hitos reduce su tamaño en pantallas estrechas para no quedar recortado dentro de la tarjeta.

## [0.30.15] - 2026-12-31

### Fixed

- La importación de respaldos rechaza claves primarias duplicadas en progreso, sesiones, actividad y archivos semanales antes de reemplazar datos.

## [0.30.14] - 2026-12-31

### Fixed

- Los indicadores diarios y las sugerencias de días ignoran sesiones con fecha futura; solo una sesión real de hoy actualiza el avance o descarta el recordatorio.

## [0.30.13] - 2026-12-31

### Fixed

- El contador semanal y la recomendación ignoran sesiones con fecha futura, incluso si caen dentro de la semana local actual.

## [0.30.12] - 2026-12-31

### Fixed

- Las rutinas explican cuando otra pestaña bloquea la recuperación de IndexedDB e indican cómo reintentar sin perder el avance guardado.

## [0.30.11] - 2026-12-31

### Fixed

- La pestaña que recibe un cambio de versión IndexedDB invalida su conexión anterior y ofrece una recarga explícita antes de continuar; los errores de cliente obsoleto dejan de exponer `InvalidStateError` sin contexto.
- Un upgrade bloqueado identifica que otra pestaña mantiene IndexedDB abierta y puede reintentarse al liberarla.

## [0.30.10] - 2026-12-31

### Fixed

- La validación del perfil rechaza fechas de nacimiento inexistentes y futuras antes de escribir, sin reemplazar el último perfil válido.

## [0.30.9] - 2026-12-31

### Fixed

- La vista de registros mantiene el historial general en 50 filas, mientras filtros de 7/30 días y gráficas de seis meses incluyen todas las sesiones del rango.
- Ambas lecturas se hacen en una transacción IndexedDB con índices separados, sin repetir expiración ni migración; la UI explica el alcance de cada vista.

## [0.30.8] - 2026-12-31

### Fixed

- El recomendador usa la fecha de inicio de cada sesión y una ventana IndexedDB v7 independiente del orden visual del historial.
- La migración v6→v7 rellena el índice nuevo sin borrar sesiones; API y respaldos omiten sus claves internas.
- El historial visible conserva el orden por última actualización y su límite de 100 filas; el análisis mantiene toda la ventana de 56 días.

## [0.30.7] - 2026-12-31

### Fixed

- El release incluye la consulta IndexedDB por ventana temporal que entrega al recomendador el historial completo de ocho semanas.

## [0.30.6] - 2026-12-31

### Fixed

- Las recomendaciones y sugerencias de días ahora consideran todas las sesiones registradas dentro de la ventana de ocho semanas, aunque excedan las 100 filas del historial visible.

## [0.30.5] - 2026-12-31

### Fixed

- El refresco del perfil deja de repetir la consulta del historial y ya no puede sobrescribir la lista reciente de sesiones.

## [0.30.4] - 2026-12-31

### Fixed

- La portada compone dashboard e historial desde una única transacción IndexedDB, evita que un refresco lento reemplace una lectura más reciente y elimina la consulta duplicada del historial al refrescar el perfil.

## [0.30.3] - 2026-12-31

### Fixed

- El panel de avance muestra el estado real de protección de almacenamiento, explica cuándo hace falta instalar la PWA y conserva el resultado de la solicitud fuera del resumen de actividad.

## [0.30.2] - 2026-12-30

### Fixed

- Las rutinas cargan pósteres locales primero y activan GIF/SVG visibles solo en Full; Lite evita solicitar medios animados durante la carga inicial.

## [0.30.1] - 2026-12-30

### Fixed

- Las animaciones de las tarjetas de semana en portada terminan tras dos ciclos;
  el estado permanece visible sin mantener movimiento continuo.

## [0.30.0] - 2026-12-30

### Added

- El historial resume la revisión de cargas y ofrece el método completo en un
  disclosure por teclado o tacto, con límites y casos sin perfil explícitos.

## [0.29.1] - 2026-12-30

### Fixed

- Las consultas de portada, historial y restauración solo abren escritura al
  encontrar una sesión vencida. La expiración revalida el progreso y mantiene
  sincronizados el historial canónico y su resumen de dashboard.

## [0.29.0] - 2026-12-30

### Added

- La portada, el historial y las rutinas permiten el zoom nativo del navegador
  para ampliar el contenido; el generador de rutinas conserva el mismo contrato.

## [0.28.0] - 2026-12-30

### Added

- La recomendación de portada ahora muestra un motivo breve; los detalles del
  caso y el método quedan disponibles en un disclosure accesible.

## [0.27.0] - 2026-12-30

### Added

- La portada explica cómo pondera el recomendador el volumen y qué límites
  tiene la cautela de 48 horas, sin presentarla como diagnóstico de recuperación.

## [0.26.8] - 2026-12-30

### Fixed

- El detalle de almacenamiento en Ajustes informa IndexedDB v6 y una prueba lo
  compara con el esquema operativo para evitar descripciones obsoletas.

## [0.26.7] - 2026-12-30

### Changed

- La portada lee un resumen compacto de sesiones en IndexedDB v6; la actualización
  conserva sesiones anteriores y sincroniza el resumen en escrituras, importaciones
  y borrados.

## [0.26.6] - 2026-12-30

### Fixed

- Las animaciones decorativas de Full terminan después de dos ciclos para evitar
  renderizado repetido cuando los estados ya son estables. Los temporizadores y
  gestos mantienen su feedback mientras la interacción está activa.

## [0.26.5] - 2026-12-30

### Fixed

- El bloque de respaldo explica que la copia es manual y no se sincroniza; los
  detalles de almacenamiento y formato quedan disponibles al desplegarlos.

## [0.26.4] - 2026-12-30

### Fixed

- Guardar el perfil ya no recarga la portada: actualiza el resumen en el lugar y
  devuelve la vista al mensaje accesible de confirmación después de cerrar el editor.

## [0.26.3] - 2026-12-30

### Fixed

- Los indicadores de estado dejaron de repetir animaciones de forma continua;
  ahora el pulso termina tras el cambio y reduce trabajo gráfico innecesario.

### Changed

- Los indicadores de actividad, foco, progreso y máquina ocupada usan pulsos de
  una sola pasada; se mantienen el color y el texto del estado en Full.

### Added

- E2E móvil por teclado para foco con resumen plegado, bloqueo reversible y
  movimiento reducido/Lite en las cuatro rutinas.

## [0.26.2] - 2026-12-30

### Fixed

- Las cuatro rutinas carecían de un acceso directo al primer paso; ahora la
  cabecera lleva al control de calentamiento y respeta movimiento reducido/Lite.

## [0.26.1] - 2026-12-30

### Fixed

- El progreso gamificado muestra el total real de series efectivas de cada día
  (23, 23, 22 o 22) y mantiene el calentamiento como hito separado.

## [0.26.0] - 2026-12-30

### Added

- Confirmación propia para reemplazar respaldos o reiniciar registros, con
  alcance claro, foco accesible, cancelación por Escape y movimiento reducido.
- El control «Importar respaldo» ahora es un botón de teclado y tacto; el flujo
  conserva foco al cancelar o terminar.

## [0.25.0] - 2026-12-30

### Added

- El respaldo local queda disponible en Ajustes de la app con mensajes
  accesibles de preparación, éxito, cancelación, error y falta de instalación.

## [0.24.0] - 2026-12-30

### Added

- Acceso a ajustes de pantalla y descargas desde Perfil, sin abrir ni completar
  el editor personal opcional.

## [0.23.0] - 2026-12-30

### Added

- Conserva la portada y «Empezar Día 1» visibles en una instalación nueva; el
  perfil opcional ya no abre ni redirige automáticamente y su acción indica
  «Guardar perfil».

## [0.22.0] - 2026-12-30

### Added

- El dashboard omite la lectura de snapshots archivados que no muestra; la
  exportación completa conserva esos registros.

## [0.21.0] - 2026-12-30

### Added

- La recomendación de portada diferencia la ausencia de series recientes,
  sesiones sin detalle por ejercicio y datos parciales; durante la lectura local
  muestra un estado de carga.

## [0.20.0] - 2026-12-30

### Added

- La recomendación principal muestra un indicador textual de calidad de datos:
  volumen de series detalladas, información incompleta, sesión activa o ciclo
  terminado.

## [0.19.1] - 2026-12-30

### Fixed

- Las rutinas pintan el lienzo OLED negro desde un estilo crítico inline en el
  `<head>`, incluso mientras la hoja compartida de pantalla está retrasada.
- El generador conserva el espaciado de estilos y su salida idempotente al
  repetir la normalización de las rutinas.

## [0.19.0] - 2026-12-30

### Added

- Sistema común de tokens para superficies OLED, texto, estados, acentos,
  navegación y foco en portada, historial y las cuatro rutinas.
- Verificación automatizada de contraste semántico y E2E de tokens computados
  en las seis vistas, incluido el cambio de superficies en modo Lite.

### Changed

- Las paletas locales consumen aliases visuales comunes y conservan compatibilidad
  mientras se migran las reglas restantes.
- Los estados mantienen señales textuales/semánticas; modo Lite sigue apagado por
  defecto y cambia las superficies compartidas sin tocar el progreso guardado.

## [0.18.0] - 2026-12-30

### Added

- IndexedDB sube a v5 con migración aditiva, backfill del índice de historial y
  conservación de registros y stores preexistentes. El respaldo sigue en
  esquema 4; la clave de consulta no aparece en la API ni en el archivo.

### Changed

- La restauración de una rutina usa una lectura por clave y el historial usa un
  cursor descendente limitado a 1–50 sesiones.

### Performance

- En Edge de escritorio y fixtures sintéticos de 10 000 sesiones, 10 000 filas
  de actividad y 1 000 snapshots, con seis pares pareados, calentamiento y
  orden alternado, la mediana de `getHistory(50)` bajó de 449.4 ms a 3.3 ms
  (−99.27 %). No representa una medición física de batería.

## [0.17.0] - 2026-12-30

### Added

- La portada muestra el avance de cada rutina con porcentaje, series registradas,
  estado textual y acento por grupo muscular; las tarjetas adaptan su jerarquía
  a escritorio y móvil.
- El perfil marca a simple vista cuándo es opcional o ya quedó guardado.
- Los indicadores de avance y navegación usan microanimaciones breves que
  respetan movimiento reducido y el modo Lite.

### Changed

- El historial distingue carga, datos disponibles, periodo vacío y errores; el
  estado de filtros sin resultados indica cómo consultar otras sesiones.
- Las rutinas separan el enlace «Portada» de su cabecera y muestran tres
  ejercicios en el resumen móvil apaisado, con desplazamiento para el resto.

## [0.16.0] - 2026-12-30

### Added

- La portada y el historial visibles reciben invalidaciones de cambios de perfil y avance entre pestañas y vuelven a leer IndexedDB; el canal no transporta datos personales y las pestañas ocultas esperan a primer plano.

## [0.15.3] - 2026-12-30

### Fixed

- El historial ya no deja el mensaje de preparación activo cuando Gymratik no está instalada o no puede leer IndexedDB; ambos estados explican qué ocurre y confirman que los datos no se modificaron.

## [0.15.2] - 2026-12-30

### Fixed

- Las escrituras serializadas limpian correctamente su cola después de completar o fallar; una transacción fallida puede reintentarse sin dejar una promesa rechazada sin manejar.

## [0.15.1] - 2026-12-30

### Fixed

- El historial vuelve a animar las mascotas en modo completo; conserva el movimiento reducido y el modo Lite.

## [0.15.0] - 2026-12-30

### Added

- Navegación móvil persistente entre portada, plan, avance, historial y perfil.
- Registro operativo y sesiones en IndexedDB v4, con importación de respaldos v3.
- Derivados WebP verificados para medios aprobados, con fuentes originales conservadas.

### Changed

- La espera del paquete offline reintenta al recuperar conexión o volver al primer plano, con espera escalonada y sin temporizador activo en segundo plano.
- Las animaciones CSS se pausan al ocultar las vistas principales.
- El selector de discos conserva un fondo oscuro sin desenfoque, para reducir composición gráfica.
- Los medios activos optimizados y originales restantes permanecen disponibles offline; el paquete medido queda bajo 50 MB.

### Fixed

- El conteo inicial de la siguiente rutina ahora coincide con el catálogo y el plan canónico.

## [0.14.0] - 2026-12-29

### Added

- Rediseño visual transversal de portada, perfil, rutinas e historial con paleta oscura OLED también en modo completo.
- Ajuste opcional Lite, desactivado por defecto, que reduce efectos y medios animados decorativos sin detener temporizadores ni registro.
- Auditoría de batería y plan de medición reproducible para Realme GT 6 y equipos Android similares.

## [0.13.0] - 2026-12-29

### Added

- Al finalizar la activación de una actualización, la aplicación se recarga automáticamente y vuelve a validar el almacenamiento local.

## [0.12.0] - 2026-12-29

### Added

- Se amplían las 27 animaciones de mascotas a doce poses secuenciales por actividad y ciclos de 2,4 s a 50 fps; la secuencia de inicio recorre el movimiento de ida y vuelta en 4,4 s para cerrar sin salto.

## [0.11.0] - 2026-12-28

### Added

- Las mascotas recorren seis dibujos secuenciales por cada una de las nueve actividades, interpolados a 50 fps en variantes masculina, femenina y neutral; usan pose fija con movimiento reducido o pestaña oculta. Los 28 candidatos 3D se renderizan a 50 fps y permanecen inactivos hasta su revisión técnica y visual.

## [0.10.2] - 2026-12-24

### Fixed

- Cada ejercicio muestra la última carga de calentamiento y la última carga normal; las piezas elegidas en el selector de discos aparecen representadas debajo del selector de peso.

## [0.10.1] - 2026-12-24

### Fixed

- Al completar todas las series de un ejercicio, la vista avanza al siguiente ejercicio disponible y omite los marcados como máquina ocupada.

## [0.10.0] - 2026-12-24

### Added

- La rotación motivacional amplía sus mensajes originales y citas de culturistas; cada cita atribuida incluye el retrato local de su autor, crédito visible y fuente enlazada.
- El cierre de sesión muestra un hito animado junto al resumen de series y progreso, respetando la preferencia de movimiento reducido.

## [0.9.1] - 2026-12-22

### Fixed

- Las rutinas restauran las series, omisiones y registros desde el almacén central cuando falta o queda atrasada la copia local; la portada y la rutina vuelven a mostrar el mismo progreso.
- El botón «Quitar» de repeticiones aparece debajo del selector y conserva su posición en todos los días y anchos móviles.

## [0.9.0] - 2026-12-21

### Added

- La portada permite personalizar una invitación con el nombre de la persona y compartirla desde la hoja nativa o copiar el mensaje y el enlace.

## [0.8.1] - 2026-12-21

### Fixed

- La tarjeta de actualización indica cuándo Gymratik está descargando recursos, muestra su progreso accesible y confirma al terminar.

## [0.8.0] - 2026-12-19

### Added

- El cardio puede omitirse con la pulsación prolongada estandarizada y conserva su estado; completar el calentamiento exige 16 minutos antes de movilidad.
- El selector visual permite añadir, quitar y combinar discos de kg/lb antes de aplicar la carga.

### Changed

- Los cuatro días muestran los grupos musculares en sus nombres; las pills de series ocupan dos columnas y el selector móvil conserva su posición.
- El peso muerto rumano en Smith mantiene la animación sin las tarjetas de atribución bajo el ejercicio; el crédito de las imágenes estáticas queda en el pie de la portada.
- Las rutinas canónicas v4 bloquean el avance de cardio a movilidad hasta completar 16 minutos y muestran la cuenta regresiva; el progreso de fuerza e historial conservan sus claves.
- El encabezado de calentamiento muestra su duración mínima combinada de cardio y movilidad, y aclara que el contador no mide actividad física ni calorías.

### Fixed

- Se estandarizaron los controles de serie, descanso y omisión de ejercicio entre las rutinas.
- Se conservan las referencias de movimiento del Día 1 al regenerar las rutinas canónicas.

## [0.7.26] - 2026-11-17

### Fixed

- El motivo de la rutina recomendada aparece junto al botón principal de inicio, con una explicación explícita para recomendaciones calculadas y para el modo de respaldo sin datos musculares detallados.

### Changed

- Las cuatro rutinas dan un pulso visual y una señal breve, una sola vez, al entrar en los últimos tres segundos de preparación o descanso, según las preferencias activas.
- El perfil, la justificación de la portada y los detalles de sesión en registros tienen transiciones cortas; el movimiento reducido las desactiva.

## [0.7.25] - 2026-11-17

### Changed

- La recomendación de portada compara el volumen por músculo registrado en los últimos siete días con el volumen previsto del plan y sugiere la rutina completa pendiente que mejor cubre los déficits.
- El trabajo secundario aporta media serie estimada; el solapamiento de 48 horas solo da una cautela informativa. Cuando faltan datos por ejercicio, la portada lo indica y usa la rotación como respaldo.
- Las pills mantienen el recuento de la semana local y el Día 4 sigue siendo opcional.

## [0.7.24] - 2026-11-14

### Changed

- La recomendación semanal explica por qué conviene la siguiente rutina y presenta una alternativa de entrenamiento o recuperación.
- Los entrenamientos de la semana aparecen como tarjetas compactas animadas con ilustraciones musculares correspondientes al día y estado/series registradas.

## [0.7.23] - 2026-11-13

### Changed

- La aproximación y cada serie tienen 16 s de preparación persistente antes de iniciar su cronómetro.
- Las fichas comparten el mismo orden móvil: número y título, imagen, prescripción, controles y técnica; se eliminan alturas y márgenes vacíos.
- La mascota animada de la barra inferior aumenta de tamaño y sobresale ligeramente de la barra.
- Los descansos se ajustan por ejercicio, con 15–30 s adicionales en sus mínimos según el tipo de movimiento; el temporizador ya no acorta un valor único prescrito.
- La acción de cierre parcial se oculta al completar todas las series de la rutina.

## [0.7.22] - 2026-11-13

### Added

- La portada muestra las sesiones de la semana como pills animadas y recomienda la siguiente rutina pendiente, alternando grupos musculares cuando el plan lo permite.

## [0.7.21] - 2026-11-12

### Fixed

- La barra expandida conserva el ejercicio elegido al navegar desde la lista y muestra tres ejercicios sin información redundante.
- La aproximación usa el selector de carga compartido y oculta su bloque tras completarse, sin mezclarse con el borrador de las series normales.
- La animación de la mascota conserva el movimiento correspondiente a cada estado.

### Changed

- En móvil, los controles de rutina quedan antes de la referencia visual y el resumen mantiene el foco explícito hasta que se desplaza o se interactúa con otra sección.

## [0.7.20] - 2026-11-12

### Fixed

- El contador animado del resumen se mantiene dentro de su función y no bloquea los controles de las rutinas.

## [0.7.19] - 2026-11-11

### Changed

- Las métricas del resumen final cuentan sus valores, también en progreso muscular, con movimiento reducido y valores accesibles.

## [0.7.18] - 2026-11-11

### Changed

- La barra flotante queda centrada en móvil y destaca más la mascota animada seleccionada.
- El resumen final muestra poses animadas más grandes de la mascota configurada, sin círculo ni manzana.

## [0.7.17] - 2026-11-11

### Changed

- El panel muscular elimina leyendas redundantes y refuerza el pulso visual rojo con un ciclo más marcado, manteniendo el ajuste de movimiento reducido.

## [0.7.16] - 2026-11-11

### Changed

- El resumen de sesión usa ilustraciones musculares anatómicas locales, anterior y posterior, del segmento con mayor trabajo registrado.
- Cada barra muestra series confirmadas frente a las prescritas para el grupo y llega al 100 % al completar su volumen previsto.

## [0.7.15] - 2026-11-10

### Changed

- El cierre de sesión presenta un anillo de progreso, barras por zona y un mapa muscular animado con datos de series confirmadas; el pulso se identifica como decorativo y respeta movimiento reducido.
- El resumen móvil amplía las métricas y conserva la variante de mascota configurada.

## [0.7.14] - 2026-11-10

### Changed

- El cierre de sesión usa un diseño móvil compacto, con métricas y mensaje a ancho completo, mascota local cuando no hay retrato, fruta decorativa animada y adornos que respetan movimiento reducido.

## [0.7.13] - 2026-11-10

### Changed

- En móvil, las imágenes de movimiento aparecen inmediatamente después del nombre de cada ejercicio y antes de la prescripción y los controles.

## [0.7.12] - 2026-11-10

### Fixed

- En móvil, las etiquetas de ejercicio se consolidan en una sola zona legible y dejan de mostrar fichas vacías o repetidas.
- El contenido de las rutinas reserva el alto real de la barra flotante, incluso cuando esta se expande, para permitir desplazar los controles que quedan detrás.

## [0.7.11] - 2026-11-10

### Fixed

- La vista «Posición y recorrido» se apila en móvil con imágenes y textos a ancho completo; la flecha queda entre Inicio y Final.

## [0.7.10] - 2026-11-10

### Fixed

- Se elimina el bloque duplicado de peso de aproximación; el único selector de carga adopta ese modo solo mientras la aproximación está pendiente.

## [0.7.9] - 2026-11-10

### Fixed

- El selector de carga cambia a una aproximación independiente para el primer ejercicio pendiente, guarda su valor por ejercicio y vuelve a la carga normal al terminar.
- La aproximación no hereda la carga normal cuando todavía no tiene un valor propio, y sus indicadores desaparecen al registrarla.

## [0.7.8] - 2026-11-10

### Changed

- La barra flotante móvil ocupa menos alto, conserva el estado y el ejercicio en foco sin duplicar su nombre, y usa fondos ligeramente translúcidos con contraste de texto suficiente.
- Se refuerza el diseño adaptable de las posiciones y el recorrido para evitar columnas angostas y texto fragmentado en pantallas móviles.

## [0.7.7] - 2026-11-10

### Fixed

- La portada, los hitos y las cuatro rutinas recargan la versión activa cuando el Service Worker aplica una actualización, manteniendo un único paquete coherente de pantallas y recursos.

## [0.7.6] - 2026-11-10

### Fixed

- Se elimina la duplicación de funciones en las rutinas que impedía analizar y ejecutar su JavaScript; vuelve a responder el calentamiento y se aplica la mascota elegida en el perfil.
- La regeneración del contrato de cuatro días deja de acumular declaraciones y código repetido.

## [0.7.5] - 2026-11-10

### Changed

- El progreso se identifica como guardado automático; completar la última serie cierra la rutina sin pulsar un botón adicional.
- El cierre manual temprano se presenta como opcional y omitir el último ejercicio registra automáticamente una sesión parcial.

## [0.7.4] - 2026-11-10

### Added

- El cierre del día celebra sesiones completas y parciales con resumen de series, ejercicios, repeticiones y duración, más datos curiosos basados en series confirmadas.
- Se aclara que las aproximaciones no cuentan como trabajo efectivo y se permite reintentar el guardado cuando falla.

## [0.7.3] - 2026-11-09

### Added

- Se comparan la sesión reciente con la anterior, la semana en curso y el mes en curso contra tramos equivalentes previos.
- Se agregan gráficos de actividad diaria, semanal y mensual con deltas y animaciones que respetan movimiento reducido.

## [0.7.2] - 2026-11-09

### Changed

- El panel completo de control de series también queda resaltado en amarillo y difuminado cuando la máquina está ocupada; solo el control para liberarla permanece activo y nítido.

## [0.7.1] - 2026-11-09

### Changed

- Se separan visualmente las secciones de prescripción, cargas, series, referencias y técnica en las cuatro rutinas.
- El peso de aproximación usa un campo y un borrador propios; el peso normal conserva su última carga registrada y se muestra aparte.
- La PWA deja explícito que la carga de aproximación no se mezcla con las series normales.

## [0.7.0] - 2026-11-09

### Changed

- Se diferencian mejor las tarjetas de ejercicios y se anima el ejercicio en foco en la barra flotante, también cuando está plegada.
- Marcar una máquina ocupada resalta y difumina su tarjeta y bloquea sus controles hasta liberar la máquina.
- Se mejora la presentación de frases motivacionales y se desactiva el zoom de página en dispositivos móviles.
- Se mantiene la carga de calentamiento en el registro separado de las series normales.

## [Unreleased]

## [0.26.7] - 2026-12-30

### Changed

- La portada lee un resumen compacto de sesiones en IndexedDB v6; la actualización
  conserva sesiones anteriores y sincroniza el resumen en escrituras, importaciones
  y borrados.

### Added

- Base de gobierno, requisitos, arquitectura, calidad, seguridad, MLOps y operación.
