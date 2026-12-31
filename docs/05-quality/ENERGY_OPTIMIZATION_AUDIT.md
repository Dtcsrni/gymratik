# Auditoría de batería y optimización visual de Gymratik PWA

- **Fecha de revisión:** 2026-12-31
- **Alcance:** portada, rutinas canónicas, historial, recursos offline y modo de pantalla.
- **Estado:** auditoría estática y E2E local; no se midió consumo en un teléfono físico.

## Hallazgos verificados

| Área | Estado del código | Implicación |
|---|---|---|
| Paleta OLED | Fondo negro y superficies de baja luminancia se aplican en modo completo; la preferencia Lite no controla la paleta. Cada rutina incluye una regla crítica inline al final de `<head>` y conserva `display-mode.css` al final del documento para la cascada compartida. Un E2E retrasa la hoja y comprueba que el primer pintado ya es negro. | Evita el gradiente inicial en la ruta probada. El efecto energético depende del panel y del brillo configurado; no se midió en teléfono físico. |
| Movimiento de rutinas | Los `src` iniciales apuntan a pósteres locales; la URL animada queda en `data-battery-motion-src`. El controlador activa GIF/SVG solo cuando el medio entra en viewport y Full permite movimiento; Lite, pestaña oculta, fuera de pantalla y `prefers-reduced-motion` mantienen el póster. Las cuatro rutinas conservan todos los medios en el precache offline. | Evita que una visita en Lite solicite y decodifique medios animados de rutina, sin retirar disponibilidad offline ni reproducción en Full. El E2E móvil recorrió 28 tarjetas y comprobó cero solicitudes iniciales de medios animados en Lite, y reanudación de movimiento en Full. Esto prueba el comportamiento del navegador local, no una reducción medida de batería. |
| Temporizadores | Hay un único intervalo de un segundo por rutina y solo mientras existe trabajo temporal activo y la página está visible; no se hace escritura al DOM si el valor no cambió. | Preserva la actualización que requiere una sesión y evita refresco periódico ocioso. |
| Animaciones de vistas | Full conserva transiciones decorativas breves; `display-mode.css` pausa CSS cuando se oculta el documento o una sección de rutina queda fuera de pantalla. Las rutinas además cambian los GIF fuera de pantalla a su póster. | Evita mantener animaciones CSS en segundo plano. El modo Lite elimina movimiento mientras permanece activo. |
| Indicadores de estado | Los indicadores estáticos de actividad, foco, descanso, progreso y máquina ocupada ahora ejecutan una sola pasada de hasta 650 ms por cambio; nueve estados se comprueban en las cuatro rutinas. Etiquetas, color y progreso quedan estables tras el pulso. | Retira repetición CSS continua de estos indicadores en Full. Lite y movimiento reducido siguen apagando el movimiento. No cuantifica batería; la mascota, los medios demostrativos, la cuenta regresiva final y los gestos sostenidos conservan animación mientras tienen un propósito activo. |
| Ciclos decorativos | Con `prefers-reduced-motion: no-preference`, Playwright detectó 3 bucles ambientales visibles en portada, 9 en el hero de historial y 2 de feedback/decoración en una rutina al abrirlas a 412×915. El alcance corresponde a animaciones CSS, no a GIFs. | Full conserva el movimiento de entrada y estado, pero limita la decoración CSS identificada a dos iteraciones. El E2E de seis rutas no encuentra bucles indefinidos en ese conjunto y comprueba que temporizador final/gesto sostenido siguen repitiéndose mientras hacen falta. No es una medición de CPU, cuadros ni batería. |
| Aviso de actualización detectada | El brillo de la tarjeta de actualización (`updateDetectedGlow`) podía repetirse indefinidamente durante la preparación offline, que puede durar más que la carga inicial. | Full lo limita a dos pulsos en el splash y el aviso visible; Lite sigue suprimiéndolo por completo. El E2E verifica `animationIterationCount` calculado en ambos estados. La descarga continúa con su progreso accesible; no se mide consumo físico. |
| Espera de paquete offline | La espera de instalación usa un reintento escalonado, reacciona a `online` y al regreso al primer plano, y cancela el timeout pendiente cuando la pestaña queda oculta. | Quita el intervalo periódico fijo de 30 s; no evita el costo de una descarga autorizada ni reduce el tamaño del paquete. |
| Fotos raster en rutinas | Día 1 tenía 2 imágenes data URI (312,622 bytes decodificados); Día 2 tenía 22 referencias (20 imágenes únicas; 1,422,917 bytes) y no declaraba carga diferida. Las declaraciones MIME heredadas tampoco siempre coincidían con el formato real. | El generador ahora extrae archivos por SHA-256, deduplica, detecta el formato de los bytes y añade `loading="lazy"`/`decoding="async"`; mantiene todos los medios en el paquete offline. En el benchmark Playwright reproducible, el HTML del Día 2 bajó 70.34 %, DCL 20.78 % y la carga inicial de imágenes bajó de 41 a 21. El Día 1 bajó 32.97 % en bytes HTML, sin mejora de latencia en esa corrida. No se infiere ahorro de batería. [Evidencia y método](evidence/inline-routine-images-0.31.0-2026-12-31.md). |
| Selector de discos | El fondo del diálogo conserva oscurecimiento estático; se quitó `backdrop-filter: blur(5px)`. | Evita una capa de desenfoque durante la interacción con el selector sin cambiar sus controles ni la legibilidad. |
| Paquete offline | En 0.30.19 el manifiesto contiene 223 URL y suma 49 323 887 bytes; al sumar `release-manifest.json` y `sw.js`, el paquete conocido suma 49 464 091 bytes, bajo el límite de 50 000 000. El manifiesto previo a la optimización de medios medía 57 957 438 bytes. | Conserva fuentes y derivados aprobados para uso offline. `scripts/e2e_routine_activity_check.py --offline-only` pasó con precache completo, las cuatro rutinas y rutas profundas, sin recursos requeridos fallidos. No demuestra consumo sostenido de batería. |
| Consultas locales | El benchmark pareado actual comparó IndexedDB v6 (`c7d67d0`) con v7 (`bb343a6`) en Edge 159.0.4402.78. Con 1 000 sesiones y 8 KiB sintéticos de detalle, 1 000 actividades, 100 archivos y cuatro pares alternados, `getHistory(50)` tuvo medianas 4.45→4.35 ms (−2.25 %); dashboard 44.85→45.20 ms (+0.78 %). Los agregados coincidieron. | El fixture confirma el límite de 50 filas y que los agregados no cambian. Las diferencias son pequeñas y no prueban mejora ni regresión de rendimiento; el benchmark anterior (pre-v6→v6) se conserva por separado en [benchmark de resumen](evidence/dashboard-summary-benchmark-2026-12-30.md). Esta prueba no mide energía, memoria máxima, coste de upgrade ni un teléfono físico. Detalle reproducible: [benchmark IndexedDB v6→v7](evidence/indexeddb-v7-query-benchmark-2026-12-31.md). |
| Expiración local | Dashboard, historial y restauración comprueban si alguna sesión activa pertenece a otra fecha; sin candidatas usan solo IndexedDB `readonly`. Cuando encuentran una, la revalidan dentro de `readwrite` antes de expirar sesión y resumen. El test runtime verifica que sin vencidas las transacciones del dashboard son solo de lectura y que una expiración actualiza ambos registros. | Quita una petición de escritura innecesaria en consultas normales. Reduce trabajo de escritura por contrato; la batería física permanece sin medir. |
| Recomendador de volumen | Las ventanas de 7 días y 48 horas usaban dos análisis independientes sobre el mismo historial, incluyendo ordenación y validación repetidas de sesiones compartidas. | `measuredMuscleVolumes` usa una ordenación y clasifica sesiones elegibles en ambas ventanas durante el mismo recorrido; los conteos y confiabilidad se conservan por ventana. Tres corridas Node reproducibles de 10 000 sesiones sintéticas (21 pares por corrida) registraron medianas de referencia de 16.071–25.019 ms y candidatas de 11.619–17.665 ms (−27.59 % a −29.39 %), con resultados idénticos. La variación entre corridas confirma la sensibilidad a la carga del host. Es tiempo JS transcurrido, no consumo de CPU ni batería; ver [evidencia y método](evidence/recommendation-volume-benchmark-2026-12-31.md). |
| Comparación de periodos | El historial recorría la misma colección cuatro veces para semana/mes actual/anterior y volvía a sumar repeticiones en cada rango coincidente. | El agregador comparte una pasada y calcula una suma de repeticiones por sesión. Con 10 000 sesiones sintéticas mejoró 4.89 % (1.952→1.856 ms); el stress test de 100 000 mejoró 28.73 %. La primera escala ahorra ~0.1 ms en el host; no demuestra ahorro de batería y no representa el GT 6. Ver [benchmark de periodos](evidence/records-period-aggregation-benchmark-2026-12-31.md). |
| Derivados de medios | `scripts/build_optimized_media.py` aprobó 27 WebP animados y 42 WebP estáticos lossless; el ahorro conjunto de los archivos aprobados es 8 734 350 bytes. Los cuatro iconos PWA permanecen PNG. Los candidatos no aprobados conservan su fuente como formato activo. | Los 69 derivados activos aparecen en el inventario offline; el E2E offline comprobó precache completo y rutas profundas sin solicitudes requeridas fallidas. Las fuentes originales siguen en el repositorio. |
| Candidatos adicionales | `python scripts/build_optimized_media.py --summary-only` sobre el manifiesto 0.30.19 evaluó 137 medios; 69 ya estaban optimizados, 24 no redujeron tamaño, 15 no alcanzaron calidad, uno falló dimensiones/fotogramas y 28 no admiten el formato. | No hay otro derivado que cumpla automáticamente los umbrales actuales; el dry-run no modificó fuentes, medios ni manifiesto y no produjo ahorro adicional aprobado. |
| Reoptimización de derivados | La inspección dry-run del manifiesto 0.24.0 propuso codificar nueve archivos `*.optimized.webp` otra vez, lo que produciría nombres encadenados y mediría PSNR solo frente al derivado ya comprimido. | `build_optimized_media.py` ahora los marca `already-optimized`; evita degradación acumulativa no medida contra la fuente original. Al agregar aprobaciones nuevas, conserva el manifiesto previo validado. Las pruebas confirman ambas reglas. |
| Medios pesados | Los dos GIF más grandes del Día 2 pesan 7 123 900 y 4 339 552 bytes; los derivados aprobados miden 2 537 714 y 2 354 798 bytes respectivamente, con metadatos de animación validados. | Reduce la transferencia y almacenamiento de esos recursos en instalaciones nuevas sin retirar la animación ni el acceso offline. No es una medición de batería. |
| Preferencia de energía | `gymratik-display-mode-v1` se guarda localmente, separado de perfil e historial; Lite está apagado por defecto. | No añade migración, exportación ni escritura a datos de entrenamiento. |

## Nueva consulta compacta de recomendaciones

IndexedDB v8 conserva `sessions` como fuente de verdad y agrega
`sessionAnalysisSummary` para consultar recomendaciones sin materializar los
arreglos detallados de rendimiento de cada serie. `sessionDashboardSummary`
ahora incluye metadatos recientes indexados; la portada consulta hasta 100
resúmenes y obtiene registros completos solo para las ocho tarjetas visibles.
El benchmark sintético local con 1 000 sesiones de 8 KiB, 1 000 actividades y
cinco pares redujo el JSON serializado de análisis de 8 451 891 a 287 891 bytes
(−96,59 %), el payload combinado de portada de 9 297 123 a 374 499 bytes
(−95,97 %) y la mediana de `getHomeSnapshot()` de 134,9 a 110,7 ms (−17,94 %).
Son medidas de salida y latencia del host, no de heap ni batería. Los stores
derivados aumentan disco local y requieren backfill en upgrade; el backup
conserva el detalle completo. El Realme GT 6 físico y una PWA instalada siguen
pendientes.

## Evaluación para Realme GT 6 y equipos similares

Las fichas oficiales regionales no son idénticas. La ficha de realme MEA declara
panel de 6,78 pulgadas, hasta 120 Hz y batería típica de 5500 mAh; la página
oficial china identifica panel AMOLED, hasta 120 Hz y batería típica de 5800
mAh. Registrar la región/SKU del teléfono evita mezclar configuraciones en una
comparación. La ficha MEA no etiqueta explícitamente la tecnología de panel.

Android documenta que el tema oscuro puede reducir el uso de energía según la
tecnología de pantalla. Esto justifica la paleta OLED oscura como base, pero no
permite asignar un porcentaje de ahorro a Gymratik sin medir el teléfono y el
escenario concretos.

Fuentes oficiales: [especificaciones realme GT 6 MEA](https://www.realme.com/mea-en/realme-gt-6/specs),
[especificaciones realme GT 6 China](https://www.realme.com/cn/realme-gt-6/specs),
[tema oscuro y consumo en Android](https://developer.android.com/develop/ui/views/theming/darktheme).

## Opciones priorizadas

1. **Medir Full frente a Lite en el teléfono objetivo.** Mantener iguales brillo,
   frecuencia configurada, red, temperatura inicial, estado de carga, tiempo en
   primer plano y acciones. Comparar una vista ociosa y una rutina con
   temporizador activo. Registrar versión Android, Chrome, región/SKU y
   repeticiones. Recoger CPU/cuadros cuando la herramienta del dispositivo lo
   permita y delta de batería del dispositivo; informar la atribución limitada
   del consumo del proceso del navegador.
2. **Mantener la verificación de derivados aprobados.** Actualizar solo
   referencias verificadas, preservar sus fuentes, regenerar el inventario y
   comprobar carga/animación offline de las cuatro rutinas y pantallas
   principales. No excluir medios del precache para cumplir el presupuesto.
3. **Mantener el gate de calidad y tamaño.** Los derivados solo se publican si
   son más pequeños y pasan fidelidad, dimensiones, alfa y tiempos; revalidar el
   manifiesto final después de cambiar cualquier fuente o referencia.
4. **Conservar el reintento de descarga ya aplicado.** El backoff (espera que
   aumenta tras cada fallo) está limitado, reacciona al evento `online` y al
   regreso al primer plano, y cancela la espera pendiente al ocultarse o al
   completarse. Mantener esos contratos y evitar tareas duplicadas; modificar
   la política solo si una medición reproducible muestra un costo o una demora
   de recuperación.
5. **Mantener el refresco por demanda.** Las rutinas ya evitan intervalos ociosos;
   preservar esa regla y comprobar CPU con sesión activa y después de cerrar o
   abandonar. El historial ya vuelve a leer al mostrarse/activarse, sin bucle de
   refresco propio.
6. **Dejar brillo, frecuencia y ahorro del sistema en manos de Android.** La
   PWA no cambia esos ajustes. Para comparar, fijarlos desde el sistema y probar
   el mismo perfil de refresco en ambos modos; repetir por separado a 60 y 120 Hz
   si el dispositivo permite seleccionarlos.

## Procedimiento físico pendiente

1. Instalar una versión idéntica del paquete completo y esperar a que termine la
   caché offline antes de cada prueba. Desconectar la red durante las corridas
   de interfaz para excluir descargas variables.
2. Desactivar brillo adaptativo y fijar el mismo nivel de brillo y refresco. No
   cargar el teléfono durante la medición; empezar con temperatura y carga
   similares. Dejar igualados sonido, vibración y ahorro del sistema.
3. Ejecutar cinco corridas de 20 minutos por modo en orden alternado: portada
   visible sin interacción y rutina con temporizador activo. Usar el mismo día,
   la misma ruta y la misma secuencia de acciones.
4. Registrar consumo/porcentaje, temperatura, uso de CPU, cuadros perdidos,
   tiempo con animación visible y cualquier actividad de red. Incluir la
   incertidumbre del indicador de batería y no atribuir automáticamente todo el
   consumo al contenido web.
5. Aceptar solo una conclusión reproducible. Hasta ejecutar este protocolo, el
   ahorro físico de Full OLED o Lite permanece **sin medir**.
6. El E2E local ya demora `display-mode.css` y valida el lienzo OLED antes de
   que esa hoja responda. Repetir la comprobación en Chrome de Android/Realme
   GT 6 para confirmar diferencias del navegador y del dispositivo.

## Próximos cambios sujetos a evidencia

- Tras cada cambio de runtime, regenerar `release-manifest.json`, medir su suma
  real y ejecutar el E2E offline; la cifra cambia con cada paquete versionado.
- Si la medición muestra costo de animación, priorizar póster estático en vistas
  que no requieren mostrar movimiento; conservar la reproducción a demanda en
  el modo completo.
- Si el arranque en espera aporta costo medible en el teléfono, ajustar el
  backoff existente sin perder recuperación offline, registrar el resultado y
  ampliar las pruebas afectadas.
- La pantalla Lite conserva funciones, temporizadores y escritura local; no
  reduce el tamaño de descarga/cache ni fija los ajustes del sistema.
- La navegación inferior es fija solo en pantallas estrechas, usa fondo negro y
  no aplica desenfoque ni animaciones continuas.
