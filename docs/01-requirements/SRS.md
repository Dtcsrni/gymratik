# Requisitos de software de Gymratik: PWA y Android

## 1. Propósito y alcance

Este SRS conserva los requisitos de Gymratik-Web/PWA y agrega el alcance aprobado para el cliente Android nativo. La PWA permite consultar cuatro rutinas canónicas, registrar y revisar progreso local, y usar recursos offline. `PWA` significa aplicación web progresiva: una aplicación web instalable desde un navegador. Android portará las funciones vigentes de la referencia PWA congelada, conservando sus reglas y datos mientras adopta pantallas y componentes nativos.

El usuario es una sola persona. La PWA no tiene cuenta, backend ni sincronización de datos de usuario. Los datos de progreso permanecen en almacenamiento local del origen. El respaldo es manual mediante un archivo exportado e importado por el usuario.

Quedan fuera del alcance vigente de ambos clientes: nutrición y suplementos; administración o detección de gimnasios y equipos; IA; Amazfit/Zepp, Health Connect y otras integraciones; cuentas, nube y sincronización remota. Los identificadores heredados de esos temas se conservan como diferidos en [DEFERRED_SCOPE.md](DEFERRED_SCOPE.md); no son trabajo comprometido ni requisitos activos.

## 2. Convenciones

- **SHALL / deberá:** obligatorio.
- **SHOULD / debería:** recomendado, con desviación justificada.
- **MAY / podrá:** opcional.
- Prioridad: P0 imprescindible para la PWA; P1 importante; P2 experimental.
- `Implemented` solo se asigna cuando existe evidencia ejecutada; `Partial` indica cobertura incompleta; `Planned` indica ausencia de evidencia de implementación.

## 3. Actor y entorno

- `PwaUser`: persona que abre la PWA en un navegador compatible, instalada o en una pestaña.
- `Browser`: proporciona almacenamiento local, Cache API, Service Worker y, si está disponible, señales de conectividad.
- `LocalFile`: respaldo JSON elegido, guardado o restaurado por el usuario.

La compatibilidad efectiva depende del navegador y el sistema operativo. Las pruebas automatizadas o emuladas no demuestran por sí solas comportamiento en un teléfono físico.

## 4. Requisitos funcionales

### 4.1 Inicio, instalación y recursos offline

- **FUN-PWA-001 · P0:** el inicio deberá distinguir la lectura de datos locales de la comprobación y preparación de recursos; solo mostrará porcentajes medibles.
  - Aceptación: el progreso de descarga informa recursos completados y total; la lectura local no se cancela por un timeout fijo; los errores explican la causa disponible y ofrecen reintentar sin borrar datos.
- **FUN-PWA-002 · P0:** la inicialización local y la preparación de recursos deberán poder avanzar en paralelo; cuando una actualización esté lista, se aplicará de inmediato y recargará las pantallas abiertas.
  - Aceptación: el avance personal se conserva fuera de Cache API; el cambio de controlador recarga cada pantalla una sola vez; ante error crítico en las primeras 24 horas, se sirve la caché estable previa y se ofrece reintentar la candidata.
- **FUN-PWA-003 · P0:** la preparación offline deberá incluir la portada, las cuatro rutinas canónicas y el inventario visual local vigente.
  - Aceptación: solo se declara completo el paquete después de guardar todo el inventario requerido; las cuatro rutinas abren sin red y muestran los recursos locales disponibles.
- **FUN-PWA-004 · P1:** el usuario podrá elegir `Preguntar cada vez` (predeterminado), `Permitir siempre` o `Solo Wi-Fi` para descargas gestionadas por la PWA.
  - Aceptación: con `Preguntar cada vez`, la aplicación solicita una acción antes de comprobar/descargar una actualización en red móvil o de tipo desconocido; la autorización manual solo dura esa comprobación; la preferencia queda local; `Solo Wi-Fi` no inicia descarga automática si el navegador no identifica Wi-Fi.
- **FUN-PWA-005 · P0:** una descarga interrumpida o un error de cuota no deberá eliminar la versión offline completa anterior ni los datos de usuario.
  - Aceptación: la descarga incompleta no se activa; la recuperación elimina solo cachés Gymratik obsoletas/incompletas y reintenta una vez; los almacenes de progreso no se borran.
- **FUN-PWA-006 · P1:** el splash deberá animar los personajes locales y respetar `prefers-reduced-motion`.
  - Aceptación: con movimiento reducido se muestra una pose estática accesible y el estado sigue explicado en texto.
- **FUN-PWA-007 · P0:** una actualización de la PWA no deberá eliminar progreso de sesión ni almacenes IndexedDB existentes.
  - Aceptación: las actualizaciones preservan stores y registros; si falta el registro central se recuperan snapshots conocidos de las cuatro rutinas antes de consultar historial. En una pestaña no instalada se pueden consultar rutinas, pero no leer ni guardar progreso personal; en modo instalado se habilitan perfil e historial.
- **FUN-PWA-008 · P1:** durante actividad y descanso de una sesión, el resumen podrá mostrar una mascota animada local según el perfil instalado.
  - Aceptación: usa variante neutral si no hay preferencia aplicable; los recursos se sirven offline, se ocultan fuera de actividad/descanso y respetan `prefers-reduced-motion`.
- **FUN-PWA-009 · P1:** las actualizaciones deberán respetar la política de red y aplicarse de inmediato al quedar completamente preparadas.
  - Aceptación: la primera instalación toma control al completar el inventario; la aplicación conserva una versión completa durante la descarga y recarga al cambiar el controlador; bajo `Preguntar cada vez`, red móvil o desconocida requiere acción explícita antes de una comprobación iniciada por la aplicación; solicitudes runtime no amplían la caché fuera del inventario.
- **FUN-PWA-010 · P1:** el manifiesto declarará iconos raster locales válidos de 192×192 y 512×512, incluidos en el paquete offline.
  - Aceptación: dimensiones, rutas y archivos coinciden; iconos externos, ausentes o inválidos fallan la validación.
- **FUN-PWA-011 · P0:** cada compilación PWA tendrá una versión semántica explícita y un manifiesto de lanzamiento determinista con tamaño y SHA-256 por recurso precacheado.
  - Aceptación: la versión visible, el Service Worker y el manifiesto coinciden; antes de activar, el Service Worker verifica el manifiesto y el tamaño/hash de cada recurso; una discrepancia cancela la instalación y conserva la versión activa.
- **FUN-PWA-012 · P1:** las actualizaciones reutilizarán desde la última caché completa los recursos cuyos bytes coincidan con el manifiesto nuevo.
  - Aceptación: pruebas con inventario sin cambios reutilizan todos los recursos; al modificar uno, solo ese recurso y el manifiesto se descargan; cachés previas incompletas no se usan como fuente incremental.
- **FUN-PWA-013 · P0:** la versión recién activada deberá validar el inicio y la escritura/lectura local sin modificar datos de entrenamiento; ante un fallo crítico durante las 24 horas de estabilización, la aplicación volverá a la caché completa previa y ofrecerá reintentar la versión nueva.
  - Aceptación: las pruebas fuerzan errores de inicio y persistencia, verifican que se sirve íntegra la versión previa, que IndexedDB conserva sus stores y registros, que el usuario ve la opción de reintento, y que un error tras 24 horas no cambia la versión ni borra datos.
- **FUN-PWA-014 · P1:** cada cambio publicado desde `main` deberá comprobar que GitHub Pages sirve la misma versión y manifiesto del commit publicado, junto con el Service Worker, la portada y todas las rutas precargadas.
- **FUN-PWA-015 · P1:** desde la portada, la persona usuaria podrá preparar una invitación a Gymratik personalizada con el nombre del destinatario y compartirla con el enlace de la aplicación.
  - Aceptación: el diálogo solicita un nombre, muestra el texto y el enlace antes de enviarlos, abre la hoja nativa mediante Web Share cuando está disponible y ofrece copiar mensaje y URL en otros navegadores. El nombre del destinatario solo se usa en esa invitación y no se guarda.
  - Aceptación: al hacer push a `main`, la verificación compara `app-version.json` y el manifiesto completos con el commit exacto, contrasta versión/build ID del Service Worker y versión visible, consulta todas las rutas únicas del manifiesto, y falla tras un periodo acotado si la publicación aún no converge.

### 4.2 Perfil, sesiones e historial local

- **FUN-PRO-001 · P0:** el usuario podrá crear y editar un perfil local básico.
  - Aceptación: los campos disponibles se validan y persisten tras recargar sin conectividad. La fecha de nacimiento, si se indica, debe ser una fecha gregoriana existente y no posterior al día local actual; los valores inválidos no reemplazan el perfil válido almacenado. Al guardar, la portada refleja el perfil y presenta una confirmación accesible sin recargar ni perder el contexto; un fallo mantiene el formulario disponible y anuncia el error.
- **FUN-PRO-002 · P0:** el progreso y las sesiones deberán almacenarse en IndexedDB v7 del origen PWA.
  - Aceptación: IndexedDB `entrenamiento-progress` es la fuente operativa para series, sesiones, actividad y archivo; Cache API contiene recursos de la aplicación y `localStorage` solo puede ser origen de datos heredados durante migración. La actualización conserva stores/registros existentes. La migración de snapshots y fallback localStorage valida los datos y solo elimina cada clave heredada después de confirmar la transacción que los guarda en IndexedDB; datos inválidos se conservan como archivo bruto, sin limpieza silenciosa.
- **FUN-PRO-003 · P0:** el usuario podrá consultar sesiones locales recientes.
  - Aceptación: estado, fecha, rutina y series completadas se muestran sin duplicar una sesión al recargar.
- **FUN-PRO-004 · P0:** el usuario podrá exportar e importar un archivo de respaldo JSON esquema 4 de su perfil y registros locales.
  - Aceptación: el bloque de datos locales y respaldo está disponible en Ajustes de la app sin abrir el editor opcional del perfil. Antes de usarlo, la interfaz indica claramente que el respaldo es manual y no se crea ni se sincroniza automáticamente; los detalles técnicos quedan disponibles bajo una explicación plegable. Se exporta esquema 4 y se aceptan respaldos compatibles de esquema 3; ambos se validan antes del reemplazo y requieren confirmación en un diálogo accesible, con consecuencias y acciones claras. Un archivo inválido o de versión incompatible no muta los datos. El estado de exportación/importación se anuncia con texto y estado visual accesible, incluso cuando la función requiere instalar la PWA. El esquema de perfil sigue siendo 3.
- **FUN-PRO-005 · P1:** la portada reflejará localmente la preferencia de ilustración del perfil y ofrecerá una variante general.
  - Aceptación: imágenes y textos alternativos cambian al editar la preferencia; los recursos están en el paquete offline.
- **FUN-PRO-006 · P1:** la portada ofrecerá completar el perfil inicial cuando no existan datos definidos.
  - Aceptación: el formulario inicial no elimina ni altera progreso existente.
- **FUN-PRO-007 · P1:** la portada podrá mostrar una frase derivada del historial local reciente.
  - Aceptación: el texto no usa datos corporales, no promete resultados y no se envía a un servicio. En las fichas, la rotación alterna entre una cita breve relacionada con el culturismo, atribuida a un culturista reconocido y con fuente enlazada, y contenido original de Gymratik cuando ambas categorías están disponibles. El catálogo destacado cubre al menos seis autores distintos, conserva el original inglés y la traducción española para verificación, muestra un rótulo que distingue ambas categorías, evita repetir la frase anterior y mantiene una alternativa original offline. No entran frases de celebridades o deportistas de otras disciplinas por tener palabras genéricas de motivación.
- **FUN-PRO-008 · P1:** el usuario podrá registrar repeticiones y carga por serie y consultar una sugerencia local de progresión.
  - Aceptación: solo datos de series completadas alimentan la sugerencia; nunca se cambia automáticamente una rutina o carga.
- **FUN-PRO-009 · P1:** el usuario podrá consultar días frecuentes y configurar avisos que aparecen al abrir o volver a la PWA.
  - Aceptación: la PWA no promete avisos con la aplicación cerrada.
- **FUN-PRO-010 · P1:** el nombre visible podrá contextualizar localmente el mensaje de portada.
  - Aceptación: se representa como texto, nunca como HTML interpolado ni se envía remotamente.
- **FUN-PRO-011 · P0:** perfil, historial y escritura del avance solo estarán disponibles en modo instalado.
  - Aceptación: una pestaña sin instalar no lee ni modifica datos personales de entrenamiento.
- **FUN-PRO-012 · P1:** la portada propondrá continuar una sesión activa de hoy o el siguiente día de la rotación.
  - Aceptación: una sesión activa iniciada en la fecha local actual se conserva aun con cero series y abre el día correcto; al cambiar la fecha local se marca expirada, permanece disponible en historial/respaldo y no ofrece «Continuar»; la rotación vuelve al día 1 después del día 4.
- **FUN-PRO-013 · P1:** la carga se podrá editar mediante entrada numérica además del deslizador.
  - Aceptación: la conversión kg/lb mantiene la misma carga canónica y el registro guarda `loadKg` coherente con el valor/unidad mostrados; el deslizador y la entrada directa conservan la carga elegida sin ajustarla al paso orientativo del perfil y presentan hasta dos decimales en ambas unidades. En las 28 tarjetas de los cuatro días, cubiertas por 26 perfiles de carga, el intervalo de captura se calcula desde la referencia del perfil como `mínimo = max(0, referenciaKg − 150 kg)` y `máximo = referenciaKg + 150 kg`; en lb se convierten ambos límites con `1 kg = 2.20462262185 lb`. El rango no representa capacidad mecánica ni prescripción individual. El deslizador mantiene sus límites estables durante cada gesto de arrastre para evitar realimentación exponencial; las cargas históricas/manuales fuera del rango siguen preservándose sin ampliar los límites durante ese gesto. Solo se limita a capacidad física cuando el modelo instalado y su ficha estén verificados. Ajustar la carga al esfuerzo y ejecución observados. [ACSM, Position Stand 2026](https://acsm.org/resistance-training-guidelines-update-2026/).
- **FUN-PRO-022 · P1:** el usuario podrá construir la carga con un selector desplegable de discos individuales en lb y kg.
  - Aceptación: cada toque agrega una pieza; se permite mezclar unidades y se convierte cada pieza con `1 lb = 0.45359237 kg`; el total en kg se valida y al aplicarse repliega el selector y usa el borrador de carga existente. Los discos se pueden retirar uno por uno y limpiar antes de aplicar. El panel modal presenta ambos sistemas a la vez en móvil, la combinación con miniaturas reales del activo local offline y el total convertido; sus animaciones de apertura, cierre y selección respetan `prefers-reduced-motion`. Controles y cierre por teclado conservan nombre accesible y foco. No se infiere peso de barra, máquina o lado de montaje.
- **FUN-PRO-023 · P1:** la interfaz tendrá una paleta OLED oscura en modo completo y un modo Lite de bajo consumo, opcional y desactivado por defecto.
  - Aceptación: todas las vistas principales usan fondo negro y superficies de luminancia baja también en modo completo; Lite se activa manualmente desde los ajustes visibles en la sección Perfil, sin abrir ni completar el editor personal; en 390×844 los controles de pantalla y red aparecen en el área visible, por encima de la navegación fija; la preferencia se conserva solo en almacenamiento local y nunca se incluye en el perfil ni en respaldos; Lite elimina animaciones, sombras, desenfoques y medios animados decorativos sin detener temporizadores, persistencia, controles ni registro de entrenamiento; el estado se anuncia accesiblemente y se sincroniza entre pestañas del mismo origen.
- **FUN-PRO-024 · P1:** en pantallas móviles, portada e historial ofrecerán navegación persistente a los destinos principales existentes.
  - Aceptación: a 560 px CSS o menos se muestran enlaces a Hoy, Plan, Avance, Historial y Perfil; cada destino usa su ruta o ancla local correcta, el actual se anuncia con `aria-current`, los controles tienen al menos 48 px de alto y respetan las áreas seguras; el contenido final no queda oculto detrás de la barra. En pantallas bajas en horizontal la barra se oculta y no reserva espacio. En escritorio la navegación móvil no aparece y los enlaces existentes siguen disponibles.
- **FUN-PRO-025 · P0:** el progreso activo de cada rutina se persistirá en IndexedDB y solo podrá reanudarse durante la misma fecha local.
  - Aceptación: series, temporizadores, calentamiento, omisiones y cargas se restauran desde IndexedDB v7 después de recargar o abrir de nuevo la rutina; no se escriben snapshots operativos en Cache API ni `localStorage`. Al cambiar la fecha local, la sesión se marca expirada, su snapshot queda conservado en el historial/archivo y no aparece como continuable. La migración desde claves heredadas de `localStorage` no pierde datos si falla IndexedDB: las claves de origen se eliminan solo tras completar la transacción de destino.
- **FUN-PRO-014 · P1:** el perfil será opcional y el primer inicio mantendrá la acción principal de la portada como ruta visual prioritaria.
  - Aceptación: una instalación sin perfil no abre automáticamente el editor ni cambia la ruta; «Empezar Día 1» permanece visible en el primer viewport móvil. El perfil sigue disponible desde su control, y un perfil existente no causa redirección ni pérdida de datos.
- **FUN-PRO-015 · P1:** la portada y el historial mostrarán un resumen de sesiones, series, repeticiones, cargas locales e hitos por ejercicio.
    - Aceptación: los filtros no escriben ni borran registros; las cargas se comparan solo dentro del mismo ejercicio y se normalizan a kg para validar, mostrando la unidad preferida del perfil; las series sin carga no se convierten en cero. La vista de hitos lee hasta 50 sesiones con actividad confirmada y marca como revisión los ejercicios sin referencia, cargas fuera de 25 %–250 % de la referencia orientativa o cambios entre sesiones superiores a `max(paso del equipo, 10 % de la carga anterior válida)`; dichos registros no contribuyen al máximo validado y permanecen intactos. La gráfica de cada ejercicio representa únicamente sus máximos de sesión validados y muestra el delta absoluto y porcentual frente a la captura válida anterior, además del avance neto desde la primera. Estadísticas locales comparan la sesión con series más reciente frente a la anterior, la semana en curso contra el mismo día y hora de la semana previa y el mes contra el mismo número de días del mes anterior (limitado al último día si ese mes es más corto), para sesiones, series, repeticiones y días activos; los gráficos muestran 12 semanas, 14 días y 6 meses. Los cortes usan hora y calendario local, los datos incompletos no se inventan y las animaciones respetan `prefers-reduced-motion`. Se informa que el filtro de cargas es una heurística local, no un límite físico ni una valoración individual.
- **FUN-PRO-016 · P0:** el avance operativo pertenecerá a la semana local actual y se renovará sin eliminar capturas anteriores.
  - Aceptación: avance anterior deja de contar para la semana actual; el historial de otras semanas permanece consultable, pero no avanza la rotación actual; sin sesiones ni sesión activa en la semana actual, la portada propone Día 1; snapshots fuera de semana se conservan en el archivo IndexedDB antes de renovar la vista operativa; abrir portada varias veces no duplica el archivo; una sesión iniciada en la fecha local actual conserva calentamiento, series, tiempos y selecciones al navegar o actualizar, incluso con cero series; cambiar la fecha local marca la sesión activa como expirada y la vuelve no reanudable sin borrar el snapshot; la ficha restaura desde IndexedDB las series confirmadas, omisiones, capturas de rendimiento y hora de inicio disponibles; portada y ficha muestran el mismo conteo de series de la rutina.
- **FUN-PRO-017 · P1:** la interfaz explicará dónde residen los datos y sus formatos.
  - Aceptación: identifica IndexedDB `entrenamiento-progress` v7 como almacenamiento operativo, la exportación `gymratik-backup` esquema 4 (compatible con importación v3) y que snapshots/fallback de `localStorage` solo se leen para migración heredada.
- **FUN-PRO-018 · P0:** Gymratik solo eliminará datos de usuario tras una acción manual explícita.
  - Aceptación: los controles de reinicio y reemplazo por importación explican el alcance y requieren confirmación; instalación, inicio, actualización, migración y rotación semanal conservan datos; la documentación distingue el ciclo de vida externo del almacenamiento del navegador/sistema operativo.
- **FUN-PRO-019 · P0:** todas las fichas de ejercicio mantendrán un formato uniforme y las acciones de reinicio no eliminarán datos ajenos a su alcance confirmado.
  - Aceptación: en las cuatro rutinas, cada ejercicio presenta el mismo orden móvil: encabezado, referencia visual, prescripción, control de series/cargas y técnica; cada tarjeta contiene una sola sección de control de series y un solo acordeón de técnica dentro de `.coach`, con el control antes del acordeón. El resumen de carga histórica muestra solo el máximo validado y su fecha; las pills de temporización aparecen una sola vez junto al control y existe una por cada serie prescrita, incluso antes de registrarla. Cada pill muestra número de serie, repeticiones y carga de esa serie cuando estén disponibles; las completadas muestran el tiempo registrado, la activa su tiempo transcurrido y las pendientes u omitidas su estado sin inventar datos. Las pills usan colores consistentes por ordinal y estados legibles; descanso, preparación y tiempo total conservan tonos semánticamente distintos. Los contenedores vacíos no reservan espacio y no hay huecos entre título, métricas y control. Cada ejercicio presenta las mismas cuatro métricas y el acordeón cerrado de técnica con Posición, Movimiento y Evita; las cargas se muestran con hasta dos decimales tanto en kg como en lb para conservar la selección exacta y una conversión legible; Enter confirma la edición de carga sin completar una serie; cancelar un reinicio no muta datos y confirmarlo solo limpia el progreso semanal del día elegido, conservando perfil, historial, archivo y progreso de otros días.
- **FUN-PRO-020 · P1:** la portada mostrará las sesiones registradas en la semana local y recomendará una rutina completa según el volumen muscular reciente y el plan semanal.
  - Aceptación: las pills cuentan sesiones con series efectivas en la semana local (lunes a domingo), deduplicadas, y muestran fecha, día, foco, ilustración local y estado. Para recomendar, la app analiza las series confirmadas por ejercicio en una ventana móvil de 7 días, suma 1 serie al músculo principal y 0.5 al secundario como estimación, y compara el volumen observado con los cuatro días del ciclo. Selecciona entre las rutinas pendientes la que mejor cubra déficits; en empate usa menor solapamiento registrado en 48 h como cautela suave y luego la rotación de cuatro días. Los cuatro días forman parte de la rotación y el ciclo queda completo al finalizar los cuatro. La ventana de 48 h no diagnostica recuperación ni bloquea sesiones. Si faltan datos detallados, explica esa limitación y alterna grupos siguiendo la misma rotación; una sesión parcial aporta solo sus series registradas y no completa el día. Tras completar las cuatro rutinas recomienda recuperación y el siguiente ciclo. Toda recomendación muestra primero un motivo breve junto al CTA; el motivo completo y la alternativa de descansar aparecen en un disclosure accesible. El mismo disclosure explica la ventana de 7 días, el conteo fraccional de series y que la cautela de 48 h no valora la recuperación individual. El estado junto al CTA indica, con texto y color, si se usó volumen basado en series detalladas de los últimos 7 días, si no hay series recientes, si el historial reciente carece de detalle por ejercicio, si los detalles son incompletos, si hay una sesión activa o si terminó la rotación. Mientras carga informa que revisa sesiones locales; en modo no instalado explica que hace falta instalar para analizar esos datos y, ante error de lectura, informa que el historial local no se pudo leer. No presenta el solapamiento como una valoración de recuperación individual. No recomienda ejercicios individuales, no añade volumen al plan, no declara que el usuario esté recuperado ni modifica datos.
- **FUN-PRO-021 · P2:** la portada, el perfil y la vista de registros tendrán microanimaciones para cambios de contexto e interacción.
  - Aceptación: la justificación de la rutina recomendada aparece junto al CTA principal; abrir el editor de perfil, revelar la justificación y desplegar el detalle de una sesión tienen una transición breve. Las animaciones decorativas se pausan mientras la pestaña está oculta y no hay sonido automático de navegación. Las animaciones respetan `prefers-reduced-motion` y no cambian datos ni bloquean controles.

### 4.3 Interacción de rutina en la PWA

- **FUN-TRN-010 · P0:** cada serie de aproximación y cada serie efectiva tendrá siempre 16 s de preparación antes de iniciar el cronómetro de actividad.
  - Aceptación: tanto la aproximación como cada serie, incluida la primera y las siguientes al descanso, muestran 16 s; la hora de vencimiento persiste y al recargar/reabrir solo transcurre el tiempo restante; la serie no empieza antes de vencer el temporizador.
- **FUN-TRN-011 · P1:** durante el descanso mínimo, el usuario podrá omitirlo manteniendo pulsado 5 s el control de serie.
  - Aceptación: el llenado del gesto y su pulso se muestran de forma idéntica en los controles equivalentes de los cuatro días; soltar antes de 5 s cancela y reinicia el progreso; un descanso vencido no se marca como omitido; reducir movimiento elimina el pulso decorativo, pero conserva el llenado temporal y el umbral de 5 s. El botón para omitir ejercicio mantiene el mismo patrón visual y tarda 10 s.
- **FUN-TRN-022 · P1:** cada ejercicio mostrará una ventana de descanso individualizada por tipo de movimiento, con un mínimo que el temporizador debe respetar antes de iniciar la siguiente serie.
  - Aceptación: las 28 tarjetas muestran el rango vigente; el mínimo del temporizador coincide con el extremo inferior indicado, nunca se reduce mediante una tolerancia porcentual; una indicación de un solo valor se interpreta como mínimo exacto. La preparación de 16 s de FUN-TRN-010 es independiente del descanso. Se permite descansar más y omitir el mínimo solo con el control deliberado de FUN-TRN-011.
- **FUN-TRN-023 · P2:** los temporizadores de actividad tendrán una señal breve de últimos segundos en todas las rutinas.
  - Aceptación: calentamiento, preparación de series y descanso muestran una animación de énfasis al entrar en los últimos 3 s y emiten un único tono/vibración por cuenta regresiva si sus preferencias están activas y la página está visible; cada rutina produce el mismo resultado, volver a renderizar no repite la señal, recargar/no abrir una rutina no reproduce tonos automáticamente, no hay sonidos al navegar y el movimiento visual respeta `prefers-reduced-motion`.
- **FUN-TRN-024 · P1:** la interfaz distinguirá el tiempo de descanso ya transcurrido del tiempo de descanso restante.
  - Aceptación: durante el descanso activo, la pastilla de la tarjeta cuenta hacia arriba desde `00:00`; el indicador de descanso y la acción para continuar mantienen la cuenta regresiva restante. Al completar el ejercicio, sus pastillas activas de serie y descanso desaparecen.
- **FUN-TRN-025 · P1:** al terminar todas las series efectivas de un ejercicio, se iniciará un descanso de transición salvo que la rutina haya terminado.
  - Aceptación: el descanso dura al menos el mínimo prescrito para el ejercicio que terminó; aparece en la barra global como tiempo transcurrido y restante; no conserva un temporizador activo en la tarjeta completada; el siguiente ejercicio no inicia su preparación antes del mínimo, salvo que se mantenga su control 5 s; omitir o cerrar parcialmente la rutina actualiza/limpia el estado, y la última serie de la rutina cierra la sesión sin añadir descanso final.
- **FUN-TRN-012 · P1:** el usuario podrá omitir un ejercicio manteniendo pulsado 10 s un control independiente.
  - Aceptación: la interfaz registra solo la omisión, permite deshacer y no inventa series o rendimiento.
- **FUN-TRN-013 · P0:** el usuario podrá terminar manualmente una rutina incompleta y conservar el progreso local de esa sesión.
  - Aceptación: «Cerrar sesión parcial» cierra una rutina incompleta, persiste hora de cierre y series confirmadas en IndexedDB v7; no confirma series activas/no marcadas, no borra snapshots ni historial y se distingue de una rutina completada en el resumen y el historial. Al completar toda la rutina, esa acción se oculta; el guardado automático y el cierre automático siguen activos. Una nueva instalación o actualización no cambia estos datos.
- **FUN-TRN-014 · P0:** la entrada manual de carga y la celebración de series solo modificarán o reaccionarán a acciones confirmadas.
  - Aceptación: Enter confirma únicamente la carga editada y no avanza ni completa la serie; al completar la serie con carga/repeticiones o confirmar omitir esos datos se registra exactamente una vez y aparece una celebración; cancelar la confirmación, salir del editor o hacer un clic que no complete la serie no celebra ni altera los marcadores.
- **FUN-TRN-015 · P1:** las cuatro rutinas ofrecerán una jerarquía móvil orientada al registro, con el contexto no operativo del día plegado y las métricas/controles de serie antes del material visual.
- **FUN-TRN-016 · P1:** el plan de hipertrofia se compone de cuatro días en rotación; priorizará máquinas y Smith para la bisagra, permitirá hasta siete ejercicios y programará 21–24 series por sesión, con mínimo de 3 series y rango de 8–12 repeticiones por ejercicio.
  - Aceptación: los cuatro días suman 23, 23, 22 y 22 series (90 por ciclo); ninguna rutina supera siete ejercicios ni dos horas estimadas con calentamiento; la versión de contenido es 4; los índices y las claves históricas se conservan y los ejercicios nuevos se agregan solo en índices vacantes; el recomendador rota entre los cuatro días y solo propone recuperación al completar el ciclo; una sesión activa conserva prioridad; validadores y E2E sintético recorren los cuatro días y cada serie efectiva.
  - Aceptación de calentamiento: cada rutina recomienda al menos 16 minutos de cardio moderado antes de movilidad; si el cardio no se omite, el avance normal permanece bloqueado mientras el tiempo transcurrido desde `cardioStartedAt` sea menor de 960 000 ms, incluso ante un clic sintético; al recargar, conserva el tiempo transcurrido usando la marca persistida. La rutina v4 mantiene intactas las claves de series y los datos de rendimiento de v3.
  - Aceptación: cada rutina presenta un desplegable nativo, accesible por teclado, para objetivo y grupos musculares, cerrado por defecto; en móvil la tarjeta conserva título → métricas/registro → referencias visuales → técnica; en escritorio el orden de las tarjetas no cambia y el contexto expandido conserva objetivo y anatomía en columnas; los cuatro días mantienen la misma plantilla y los mismos controles.
- **FUN-TRN-017 · P1:** cada ejercicio animado se demostrará con un recurso GIF o WebP animado local correspondiente al movimiento; no se usarán animaciones SVG para demostrar técnica.
  - Aceptación: las 7 tarjetas de cada rutina declaran exactamente un recurso GIF/WebP local que carga y se anima; el mapa de ejercicio a recurso es verificable, la descripción coincide con el movimiento visible y no hay elementos SVG animados dentro de las tarjetas. Un derivado WebP debe ser menor que la fuente, conservar dimensiones, número de fotogramas, duraciones, bucle y transparencia, y alcanzar PSNR mínimo de 42 dB en todos los fotogramas. La fuente original permanece en el repositorio y el medio activo/fallback requerido está disponible offline. La correspondencia se revisa visualmente por ejercicio y se prueba en E2E; si una referencia local no representa la técnica, se buscará una fuente oficial o fiable y no se publicará un recurso parecido como si fuera correcto. Los GIF/derivados se consideran referencias del patrón y no confirman el modelo exacto de máquina instalada.
- **FUN-TRN-021 · P1:** el cierre de sesión mostrará gráficamente las series confirmadas y las zonas musculares asociadas a ejercicios que tengan al menos una serie confirmada.
  - Aceptación: el anillo representa la proporción entre series confirmadas y planificadas; las barras por zona muestran series confirmadas respecto de las prescritas para los ejercicios asociados y llegan al 100 % cuando se completan esas series. Solo se listan zonas con al menos una serie confirmada. Se usan ilustraciones anatómicas locales en vistas anterior y posterior, seleccionadas para el tren con más series registradas. Aproximaciones, calentamiento, series pendientes u omitidas no se cuentan como confirmadas. La animación anatómica es ilustrativa y no mide hipertrofia. La mascota conserva la variante elegida y las animaciones respetan `prefers-reduced-motion` en las cuatro rutinas.
- **FUN-TRN-018 · P1:** la tarjeta enfocada se identificará en la rutina y en la barra flotante; una máquina ocupada bloqueará las acciones de su ejercicio hasta liberarla; la carga del calentamiento permanecerá separada de las series efectivas.
  - Aceptación: foco por puntero, teclado y visibilidad marca el mismo índice en la tarjeta y barra, aun plegada; al ocupar una máquina solo el control para liberarla sigue activo, y el bloqueo visual es amarillo y difuminado; la carga de aproximación se edita y persiste en `__warmupDraft`/`__warmupPerformance`, y su última carga registrada se conserva por ejercicio entre sesiones, se precarga al entrar en aproximación y se identifica explícitamente; la última carga normal se muestra desde el registro normal y ninguna se sobrescribe con la otra; el peso de aproximación no suma al contador ni al volumen de trabajo. Los respaldos v4 y los v3 compatibles conservan esta carga; los respaldos sin ese campo importan el historial de aproximación vacío. Las secciones de prescripción, registro, series, referencia visual y técnica tienen rótulos visuales inequívocos. Los cuatro días usan el mismo contrato y el aviso respeta movimiento reducido.
- **FUN-TRN-019 · P1:** al cerrar una sesión, la interfaz celebrará el resultado y mostrará un resumen fiel tanto para sesiones completas como parciales.
  - Aceptación: el cierre parcial conserva solo series confirmadas; el resumen muestra series confirmadas/planificadas, ejercicios completados/total, ejercicios omitidos, repeticiones registradas y duración cuando existe; los datos curiosos se derivan de repeticiones confirmadas o del avance real. Aproximaciones/calentamiento no se suman ni se presentan como trabajo normal; no se declaran completados ejercicios omitidos; fallos de persistencia permiten reintentar y no muestran éxito prematuro.
- **FUN-TRN-020 · P0:** el progreso de entrenamiento se guardará automáticamente durante el registro; completar la rutina no requerirá una acción adicional para cerrar o persistir la sesión.
  - Aceptación: cada serie confirmada actualiza el snapshot local y el historial disponible; al finalizar la última serie se registra automáticamente la hora de cierre y la sesión completa; si el último ejercicio se omite, queda registrada como parcial. El cierre manual anticipado es opcional y no se presenta como requisito para guardar; al reabrir la rutina el progreso sigue disponible.
- **FUN-TRN-026 · P1:** el cardio recomendado del calentamiento podrá omitirse con el mismo control de pulsación prolongada que la omisión de ejercicio.
  - Aceptación: un control independiente permite omitirlo manteniendo pulsado durante 10 s; tocarlo o soltarlo antes cancela y reinicia el llenado. El gesto funciona con puntero, tacto y teclado, usa el mismo pulso/llenado y respeta `prefers-reduced-motion`; al completar el gesto se persiste `cardioSkipped` y su marca temporal, se muestra «Omitido» y se permite continuar con movilidad. El botón normal continúa bloqueado hasta cumplir 16 minutos; omitir cardio no inventa tiempo realizado.
- **FUN-TRN-027 · P1:** cada control de series identificará el ejercicio al que pertenece dentro del mismo bloque de registro.
  - Aceptación: las 28 tarjetas muestran junto al contador el número y nombre del ejercicio correspondiente; la etiqueta precede a sus botones de serie, es legible en móvil/escritorio y se expone como encabezado accesible.

La rutina canónica no cambia automáticamente según el objetivo del perfil, el calendario o una inferencia.

## 5. Requisitos no funcionales

### Rendimiento y consumo

- **NFR-PRF-001 · P1:** la suma de `size` en `release-manifest.json` no superará 50 000 000 bytes y todos los recursos activos requeridos conservarán disponibilidad offline. Los PNG pueden tener derivados WebP sin pérdida con dimensiones, píxeles y transparencia idénticos; JPEG/WebP estáticos con pérdida deben conservar dimensiones y PSNR ≥42 dB; GIF animados solo pueden usar WebP derivado si todos los fotogramas alcanzan PSNR ≥42 dB y se preservan dimensiones, número de fotogramas, duraciones, bucle y transparencia. En todos los casos, el derivado debe ser menor y la fuente original permanece en el repositorio; los iconos declarados para instalación no se convierten. La aceptación verifica el manifiesto, los cuatro días, los medios activos y que los temporizadores no mantengan un intervalo de 1 s cuando no existe calentamiento, preparación ni sesión activa. El presupuesto de bytes no equivale a una medición de batería: FPS, tiempo de CPU y consumo físico se reportarán aparte en los dispositivos objetivo.

- **NFR-PRF-002 · P1:** las consultas de lectura local limitarán trabajo y memoria a los datos solicitados.
  - Aceptación: el historial limita filas con índice; restaurar una rutina usa su clave primaria; el dashboard no lee snapshots archivados que no presenta; exportar sí incluye los archivos completos. El límite de 50 sesiones se mantiene. Una medición sintética de navegador no se declara como ahorro energético físico.
  - Aceptación: `getHistory(limit)` consulta ascendentemente una clave numérica inversa en `sessions.historySortAt`, conservando el orden por fecha descendente y la clave primaria ascendente en empates; respeta el límite 1–50 y no llama `getAll()` en sesiones, actividad o archivo. `getRoutineState(routineId)` usa lookup por clave primaria en `routineProgress`. Con fixtures de 10 000 sesiones, 10 000 actividades y 1 000 snapshots se registra mediana antes/después y el tamaño del resultado; la migración crea/backfillea el índice y API/respaldo no exponen su clave interna.
  - Aceptación: al consultar dashboard, historial o restauración, la comprobación de expiración usa solo transacciones `readonly` si no hay sesión activa de otra fecha; al hallar una candidata, revalida su estado dentro de `readwrite` antes de actualizar la sesión canónica y el resumen derivados atómicamente.
  - Aceptación: la portada obtiene dashboard e historial con `getHomeSnapshot(historySince)` en una transacción `readonly`; el historial visible conserva su límite de 100 filas y el algoritmo dispone de todas las sesiones de la ventana de 56 días, usando el índice `startedSortAt` y deteniéndose al alcanzar el cutoff. El refresco de perfil no vuelve a consultar historial ni muta sesiones recientes; una respuesta anterior no reemplaza la posterior.
  - Aceptación: la vista de registros consulta `getHistoryWindow(startedAt, 50)` en una sola transacción `readonly`; conserva el listado general de hasta 50 sesiones, pero los periodos 7/30 días y las gráficas con ventana de seis meses incluyen todas las sesiones del rango mediante índices, aunque superen 50. La migración/expiración se ejecuta una vez por carga de la vista; las claves internas no salen por el API.
- **NFR-PRF-003 · P1:** los pulsos de indicadores estáticos de actividad, descanso, progreso, foco y ocupación de máquina no se repetirán indefinidamente en modo completo.
  - Aceptación: al cambiar de estado cada indicador conserva color y etiqueta y ejecuta como máximo una iteración de hasta 650 ms; los ciclos decorativos de las vistas principales se limitan a dos iteraciones en Full. Lite y `prefers-reduced-motion` eliminan la animación. Temporizadores y gestos sostenidos conservan feedback repetido solo mientras dure la interacción delimitada. Este contrato reduce animación CSS recurrente; no equivale a una medición de batería.

### Fiabilidad y disponibilidad

- **NFR-REL-001 · P0:** una serie confirmada deberá sobrevivir a una recarga o cierre ordinario de la pestaña mientras el almacenamiento del origen siga disponible.
- **NFR-REL-002 · P0:** reintentar la persistencia de la misma acción no duplicará la sesión o serie.
- **NFR-REL-003 · P0:** cada cambio de runtime PWA deberá incrementar `app-version.json` según SemVer y registrar el lanzamiento con fecha/categoría en `CHANGELOG.md`; la portada, Service Worker y `release-manifest.json` deberán coincidir. Durante una descarga, el aviso visible deberá indicar que Gymratik se está actualizando y mostrar el progreso de recursos con semántica accesible; al terminar, comunicará que la actualización está lista. Cambios solo de documentación o pruebas no exigen incremento.
- **NFR-AVA-001 · P0:** la portada, rutinas y datos locales ya guardados deberán seguir disponibles sin conexión después de completar la preparación offline.
- **NFR-REC-001 · P0:** la exportación e importación del respaldo v4 y la compatibilidad de importación v3 deberán validarse con restauración de fixtures sintéticos antes de considerar fiable el flujo de respaldo.

### Seguridad y privacidad

- **NFR-SEC-002 · P0:** secretos y datos personales reales no deberán existir en el repositorio, fixtures ni logs.
- **NFR-SEC-003 · P0:** importaciones y entradas de usuario se tratarán como datos no confiables, con validación de tipo, tamaño y esquema antes de usarse.
- **NFR-PRI-001 · P0:** la PWA no solicitará ni almacenará fotografías personales en el alcance vigente.
- **NFR-PRI-002 · P0:** los diagnósticos no incluirán nombre, perfil, sesiones ni cargas por defecto.
- **NFR-PRI-003 · P0:** la PWA no implementará autenticación; no almacenará credenciales ni tokens.

### Usabilidad y mantenibilidad

- **NFR-USA-001 · P0:** completar una serie normal requerirá como máximo dos acciones deliberadas, además de capturar repeticiones/carga si el usuario decide ingresarlas.
- **NFR-USA-002 · P0:** pendiente, guardado, error y dato opcional se distinguirán con texto o semántica además del color.
- **NFR-USA-003 · P1:** portada, rutinas e historial usarán tokens visuales compartidos para superficies, estados, acentos y foco. Los estados semánticos de texto y control mantendrán contraste mínimo 4.5:1 contra superficies OLED; Lite podrá oscurecer las superficies sin cambiar el fondo negro ni ocultar el significado de los estados. En las rutinas, el lienzo negro deberá mantenerse desde la primera pintura aunque la hoja compartida de pantalla tarde en cargar.
- **NFR-USA-004 · P1:** los indicadores de progreso de una rutina presentarán el mismo total de series efectivas que su plan canónico; el calentamiento se identificará como hito aparte y no inflará ni cambiará ese total.
  - Aceptación: los cuatro días muestran denominadores 23, 23, 22 y 22 antes y después de inicializar JavaScript; el valor dinámico se deriva de las claves planificadas por ejercicio y se etiqueta como «series efectivas».
- **NFR-USA-005 · P1:** cada rutina ofrecerá en su primera pantalla un acceso visible al primer paso guiado, el calentamiento, con área táctil de al menos 48 px.
  - Aceptación: en 390×844 el acceso aparece antes de desplazarse, usa la etiqueta «Empezar por el calentamiento», lleva al control de seguimiento de calentamiento y desactiva su animación en movimiento reducido y Lite.
- **NFR-USA-006 · P0:** la portada, el historial y las cuatro rutinas permitirán ampliar el contenido mediante el zoom nativo del navegador.
  - Aceptación: sus metadatos viewport no declaran `maximum-scale` ni `user-scalable`; el ancho adaptable y `viewport-fit=cover` se conservan donde corresponda, y el generador de rutinas no vuelve a imponer una restricción de zoom.
- **NFR-USA-007 · P1:** el historial presentará primero una explicación breve de la validación de cargas y permitirá consultar sus umbrales, casos sin referencia y límites en un detalle accesible.
  - Aceptación: el resumen está visible con el disclosure cerrado; teclado y tacto lo abren/cerran; el texto describe el filtro 25–250 %, el cambio máximo por paso de equipo o 10 % (el mayor), el fallback sin perfil, y que es una heurística no clínica que conserva los datos originales.
- **NFR-MAI-002 · P0:** los cambios de arquitectura significativa de la PWA tendrán un ADR actualizado.
- **NFR-COM-001 · P0:** los cambios incompatibles del esquema de respaldo o almacenamiento tendrán versión explícita y una migración probada.

## 6. Restricciones y límites

- Cache API contiene recursos de la aplicación; IndexedDB/localStorage contienen datos locales del usuario. La caché de recursos no es sincronización ni respaldo del historial.
- No hay recuperación automática entre dispositivos. El usuario guarda una exportación fuera del dispositivo y controla su traslado.
- IndexedDB y localStorage pertenecen al origen y perfil del navegador. `navigator.storage.persist()` puede solicitar persistencia adicional, pero la PWA no controla la política de borrado del navegador o del sistema operativo durante una desinstalación, limpieza manual o cambio de origen/perfil.
- Actualizar la PWA y migrar IndexedDB debe preservar los datos aún disponibles en el mismo origen.
- No se afirma compatibilidad física ni cobertura offline completa hasta probar recursos y flujos en el navegador objetivo.

## 7. Supuestos por verificar

- Navegadores objetivo y capacidades de instalación/almacenamiento.
- Comportamiento del paquete offline en el dispositivo Android objetivo.
- Tamaño de descarga real, distinto del tamaño de archivos del inventario.
- Restauración manual desde un archivo v3 en el navegador objetivo.

## 8. Requisitos del cliente Android nativo

La primera migración se limita a los comportamientos que funcionan en Gymratik-Web 0.10.1 y se encuentran en `docs/05-quality/android-pwa-baseline.json`. No reinterpreta prescripción ni agrega funciones experimentales. Sus pruebas y estados de entrega se registran en [ANDROID_MIGRATION_MATRIX.md](../05-quality/ANDROID_MIGRATION_MATRIX.md).

### 8.1 Funcionales

- **FUN-AND-001 · P0:** Android deberá ofrecer las cuatro rutinas canónicas, con ejercicios, orden, prescripción, recursos, avisos y reglas equivalentes a la referencia congelada.
  - Aceptación: comparación estructural detecta el mismo orden y contenido de los cuatro días; E2E recorre cada rutina y no usa una pantalla web como interfaz primaria.
- **FUN-AND-002 · P0:** el usuario podrá seleccionar una rutina y comenzar una sesión local sin conectividad.
  - Aceptación: el día y el orden seleccionados coinciden con la PWA y se puede continuar con la red desconectada.
- **FUN-AND-003 · P0:** Android deberá conservar el flujo vigente de calentamiento, cardio, movilidad y transición a ejercicios, incluidas sus duraciones, controles y omisiones permitidas.
  - Aceptación: pruebas de cada transición verifican estado persistido, límites temporales y que omitir no inventa trabajo completado.
- **FUN-AND-004 · P0:** preparación y descanso deberán persistir el deadline de pared/monotónico necesario para reabrir la app y mostrar tiempo restante correcto.
  - Aceptación: al pausar, reabrir o recrear proceso el tiempo no se reinicia; vencimientos y cambio de hora no producen duración negativa ni descanso duplicado.
- **FUN-AND-005 · P0:** cada serie confirmada deberá guardarse automáticamente y de forma idempotente, incluyendo repeticiones/carga cuando existan.
  - Aceptación: reintentar la misma confirmación no duplica series; una escritura fallida no muestra éxito y permite reintentar.
- **FUN-AND-006 · P0:** los gestos de omisión conservarán los umbrales vigentes: 5 s para saltar descanso y 10 s para omitir ejercicio; soltar antes cancela.
  - Aceptación: E2E verifica `umbral−1 ms`, umbral y cancelación por tacto/teclado; el gesto anuncia nombre y estado accesibles.
- **FUN-AND-007 · P0:** al completar el último trabajo se cerrará la sesión automáticamente; un cierre anticipado podrá producir resumen parcial sin inventar series.
  - Aceptación: completo/parcial guarda hora, estado, ejercicios omitidos y solo series confirmadas; reabrir historial no duplica sesiones.
- **FUN-AND-008 · P0:** Android deberá conservar perfil local, historial, avance semanal y reglas actuales de rotación.
  - Aceptación: reinicio de semana no borra capturas históricas; navegación/reinicio no altera la rutina siguiente ni elimina una sesión activa.
- **FUN-AND-009 · P0:** entrenamiento, recursos requeridos e historial deberán funcionar offline y recuperarse al volver de segundo plano o muerte de proceso.
  - Aceptación: el flujo completo de una sesión se ejecuta en modo avión; al volver no se pierde ni duplica el último estado confirmado.
- **FUN-AND-010 · P0:** la persona podrá importar una exportación Gymratik-Web esquema 3 con vista previa y fusión controlada.
  - Aceptación: datos nuevos se añaden, cambios Android se preservan, duplicados se deduplican y cada conflicto se muestra antes de resolver; inválidos no mutan datos.
- **FUN-AND-011 · P0:** Android podrá exportar un respaldo cifrado que la persona restaure con la frase de paso que conserva.
  - Aceptación: round-trip en instalación limpia conserva registros; frase errónea, archivo truncado o incompatible fallan sin alterar datos; se comunica que perder la frase impide recuperar.
- **FUN-AND-012 · P1:** si el temporizador debe avisar con la app cerrada, Android solicitará acceso a alarmas exactas en contexto; la denegación no bloqueará entrenamiento ni persistencia.
  - Aceptación: con acceso, se agenda aviso local y se reprograma el descanso activo tras reinicio; sin acceso, el estado se restaura al abrir y no se promete puntualidad de fondo.
- **FUN-AND-013 · P0:** el arranque mostrará primero una pantalla de inicio nativa mientras inicializa datos locales; el uso offline no dependerá de buscar o descargar una versión remota.
  - Aceptación: sin red abre la versión instalada; la portada no aparece antes de terminar la inicialización local ni espera una comprobación de actualización.

### 8.2 No funcionales

- **NFR-AND-001 · P0:** el diseño Android será nativo en Kotlin y Jetpack Compose, con separación de UI, dominio y datos dentro de `:app`; no usará WebView para los flujos principales.
  - Aceptación: pantallas y navegación de sesión usan componentes Compose; contratos de dominio y persistencia son comprobables sin UI.
- **NFR-AND-002 · P0:** Room almacenará rutinas/estado estructurado de sesión/historial; DataStore se limitará a preferencias pequeñas; no habrá cuenta, servidor ni sincronización remota en el piloto.
  - Aceptación: una inspección del esquema confirma datos locales; la app opera íntegra sin credenciales, backend o cuota externa.
- **NFR-AND-003 · P0:** la base de entrenamiento no se incluirá en Android Auto Backup; migraciones de esquema y de archivo deberán probar actualización y restauración.
  - Aceptación: reglas de backup excluyen la base y archivos derivados; prueba desde esquema anterior y round-trip detecta pérdida/corrupción.
- **NFR-AND-004 · P0:** la aplicación tendrá `minSdk 34` y validará emuladores API 34 y la versión estable Android más reciente, además del GT 6 físico para el piloto.
  - Aceptación: build y E2E pasan en los dos emuladores; resultados físicos se informan aparte y no se infieren del emulador.
- **NFR-AND-005 · P0:** los flujos, estados, errores y denegaciones relevantes tendrán pruebas automatizadas UI/E2E con verificación visual; cada requisito activo enlaza a evidencia.
  - Aceptación: las cuatro rutinas recorren la ruta completa; captura inesperada falla; una referencia solo cambia con revisión registrada; un retry diagnóstico no convierte un fallo flaky en aprobado.
- **NFR-AND-006 · P1:** objetivos iniciales de inicio: cold start TTFD P95 ≤ 2 s y warm/hot P95 ≤ 1 s en escenario reproducible; ≥95% frames ≤16.67 ms a 60 Hz y cero congelamientos >700 ms.
  - Aceptación: mediciones reportan dispositivo, versión, calentamiento de caché, repeticiones y distribución; si el sistema impide medición estable se reporta sin proclamar cumplimiento.
- **NFR-AND-007 · P0:** el sistema no eliminará datos por iniciar o actualizar, no guardará secretos en logs/fixtures y tratará archivos importados como entrada no confiable.
  - Aceptación: validación por esquema y tamaño sucede antes de mutar; pruebas de archivo hostil, error transaccional y arranque conservan último estado válido.
