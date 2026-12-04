# Auditoría de rendimiento de rutinas y recursos — 2026-12-04

## Alcance y criterio de evidencia

Se analizaron las cuatro páginas canónicas, sus 28 tarjetas de ejercicio, los medios de imagen/animación referenciados por HTML y JavaScript, el manifiesto PWA, los refrescos de temporizadores y las pausas existentes para animaciones. Las cifras de recursos proceden de `release-manifest.json` y de los archivos locales. Son tamaños sin comprimir; no representan bytes transferidos por HTTP, CPU, FPS ni energía medida.

La aceptación está en `NFR-PRF-001` y `TST-PERF-001`: paquete ≤42 000 000 bytes; dimensiones estáticas preservadas y PSNR ≥42 dB; animaciones sin recompresión; ningún intervalo de 1 s en páginas sin actividad temporizada. El límite de bytes se usa como presupuesto reproducible, no como sustituto de una prueba física.

## Resumen por día

| Día | Ejercicios / series | HTML del día (bytes) | Medios visuales locales únicos citados por la página | Bytes de esos medios | Animados incluidos en ese subtotal |
|---|---:|---:|---:|---:|---:|
| 1 · Espalda y bíceps | 7 / 23 | 1 190 628 | 37 | 3 423 290 | 9 · 1 596 683 bytes |
| 2 · Pierna y glúteo | 7 / 23 | 2 784 157 | 29 | 6 950 758 | 9 · 5 315 529 bytes |
| 3 · Pecho, hombro y tríceps | 7 / 22 | 763 465 | 39 | 3 291 414 | 9 · 1 503 990 bytes |
| 4 · Pierna y equilibrio | 7 / 22 | 768 564 | 40 | 3 408 079 | 8 · 1 013 548 bytes |

Cada subtotal cuenta recursos únicos dentro de esa página; los recursos compartidos entre días se vuelven a contar en cada fila. Los medios se identificaron en atributos de imagen y registros locales de GIF; no son una medición de lo que descarga una visita concreta, porque varios se cargan de forma diferida o se sustituyen por su póster.

### Inventario de medios asociado a cada ejercicio

La columna “medios asociados” suma archivos externos únicos por tarjeta más la cadena `data:` embebida en esa tarjeta. En `data:` los bytes ya forman parte del HTML, no son una petición de red separada. Los archivos compartidos entre tarjetas se cuentan una vez en cada fila. “Animación” reporta el GIF/WebP animado asociado al patrón; cuando es cero, la tarjeta usa referencias estáticas.

| Día | # | Ejercicio | Medios asociados (bytes aprox.) | Animación (bytes) | `data:` dentro de HTML (bytes) |
|---|---:|---|---:|---:|---:|
| 1 | 1 | Jalón al pecho | 541 310 | 79 512 | 0 |
| 1 | 2 | Remo alto unilateral | 823 303 | 125 741 | 0 |
| 1 | 3 | Remo horizontal en máquina | 565 068 | 129 100 | 416 877 |
| 1 | 4 | Apertura inversa en máquina | 246 163 | 137 477 | 0 |
| 1 | 5 | Curl de bíceps en máquina | 196 751 | 142 830 | 0 |
| 1 | 6 | Curl de bíceps sentado en máquina | 196 330 | 151 545 | 0 |
| 1 | 7 | Press de pecho sentado en máquina | 212 555 | 128 680 | 0 |
| 2 | 1 | Hack squat | 549 979 | 108 943 | 433 704 |
| 2 | 2 | Hip thrust | 4 680 845 | 4 339 552 | 324 854 |
| 2 | 3 | Prensa de piernas | 438 671 | 111 122 | 319 932 |
| 2 | 4 | Curl femoral en máquina | 472 672 | 134 618 | 329 255 |
| 2 | 5 | Extensión de piernas | 470 918 | 134 615 | 328 880 |
| 2 | 6 | Pantorrillas de pie | 379 724 | 106 314 | 266 587 |
| 2 | 7 | Abducción de cadera sentada | 232 304 | 178 656 | 0 |
| 3 | 1 | Press de pecho sentado en máquina | 212 555 | 128 680 | 0 |
| 3 | 2 | Press inclinado convergente en máquina | 224 091 | 139 906 | 0 |
| 3 | 3 | Pec deck / contractor de pecho | 192 147 | 115 639 | 0 |
| 3 | 4 | Press de hombro en máquina | 216 833 | 130 298 | 0 |
| 3 | 5 | Elevación lateral en máquina | 217 368 | 146 548 | 0 |
| 3 | 6 | Jalón de tríceps en polea | 135 335 | 79 897 | 0 |
| 3 | 7 | Extensión de tríceps sobre cabeza con cuerda | 115 419 | 61 224 | 0 |
| 4 | 1 | Prensa unilateral alterna | 165 168 | 123 412 | 0 |
| 4 | 2 | Peso muerto rumano en Smith | 352 401 | 0 | 0 |
| 4 | 3 | Curl femoral tumbado | 155 436 | 114 778 | 0 |
| 4 | 4 | Abducción de cadera sentada | 232 304 | 178 656 | 0 |
| 4 | 5 | Aducción de cadera sentada | 172 192 | 134 395 | 0 |
| 4 | 6 | Elevación de pantorrilla sentada | 143 879 | 108 148 | 0 |
| 4 | 7 | Crunch con elevación de piernas sentada | 199 014 | 152 450 | 0 |

## Hallazgos de rendimiento

### Paquete PWA y medios

- El manifiesto actual contiene 175 recursos y suma **40 865 884 bytes**; queda **1 134 116 bytes** bajo el presupuesto de 42 000 000.
- Hay 40 GIF/WebP animados con un total de **23 407 625 bytes**. Los mayores son el GIF de movilidad de tobillo (7 123 900), el GIF de hip thrust (4 339 552), el WebP de respiración de portada (2 813 316) y el GIF de rotación de hombros (1 849 783).
- El Día 2 concentra el coste de animación por el hip thrust. El HTML de ese día también incluye 22 referencias `data:` en 20 payloads únicos: alrededor de 1 502 013 bytes decodificados, y aproximadamente 2 003 212 bytes de cadenas codificadas en el documento antes de descontar duplicados. Como están dentro del HTML, `loading="lazy"` no puede diferir la descarga del propio texto HTML ni su análisis.
- El Día 1 incluye dos imágenes `data:` (dos payloads únicos) dentro de la tarjeta 3, con unos 416 877 bytes de cadenas embebidas. Es una oportunidad de mejora de carga inicial si se trasladan a archivos locales independientes y se conserva el precache offline.
- Las cuatro páginas ya declaran `loading="lazy"` para 21/25 imágenes del Día 1, 4/26 del Día 2 y todas las imágenes de tarjetas de los Días 3 y 4. Los GIF de ejercicio registrados por JavaScript se agregan al entrar en el flujo; por eso no aparecen todos como `<img>` iniciales.
- El código existente pausa animaciones CSS con `prefers-reduced-motion`, pestaña oculta o secciones fuera de vista; con `IntersectionObserver` también cambia los GIF fuera de vista por pósteres estáticos. Esta auditoría conserva ese contrato y no reescribe GIF/WebP animados.

### Temporizadores y trabajo de UI

- Antes del cambio, cada página iniciaba un `setInterval(..., 1000)` al cargar, aunque no hubiera sesión, calentamiento ni temporizador. Ahora `hasActiveTimingWork()` comprueba el estado del día y el intervalo inicia solo cuando hay actividad temporizada; se cancela cuando la página queda oculta, la sesión termina/abandona o no queda trabajo activo. Al volver a primer plano o tras una acción de UI se sincroniza el estado y se refresca inmediatamente. El intervalo activo sigue siendo de 1 s para conservar la lectura del temporizador.
- La actualización de botones sigue recorriendo las siete tarjetas durante un tick activo. El barrido que sincroniza los marcadores de aproximación ahora tiene caché por índice objetivo y solo vuelve a mutar las siete tarjetas cuando cambia ese objetivo; antes el barrido de marcadores se anidaba en la actualización de cada botón. Esto reduce operaciones repetidas del DOM, pero no se midió CPU/FPS en navegador.

## Cambios aplicados y resultado estático

- Se comprimieron **32 imágenes estáticas** referenciadas por el manifiesto con calidad 95. La comparación local confirma las dimensiones preservadas, PSNR mínimo **42.183 dB** con la misma función del compresor y ahorro binario total de **8 262 212 bytes** entre esos archivos.
- Los 40 recursos animados que siguen en el manifiesto son byte por byte idénticos a `HEAD`; el compresor también tiene pruebas de que no reescribe medios animados.
- El manifiesto entero pasa de 50 161 383 bytes en `HEAD` a 40 865 884 bytes actuales (−9 295 499; −18.53 %). Esa diferencia global incluye cambios de contenido de rutina concurrentes con esta auditoría, incluida la sustitución de medios de peso muerto; no se atribuye íntegramente a la compresión.
- Los cambios conservan los tamaños y fotogramas de animación, pero no se declara un porcentaje de ahorro de batería: no existe una medición física en esta ejecución.

## Validación ejecutada

| Comando | Resultado |
|---|---|
| `python -m unittest tests.routines.test_battery_motion tests.test_compress_raster_assets tests.routines.test_routine_media -q` | 20 pruebas aprobadas |
| `python -m unittest tests.test_service_worker -q` | 25 pruebas aprobadas; se ajustó el mínimo del inventario GIF a 31 porque el peso muerto en Smith usa tres fotogramas SVG estáticos |
| `python -m unittest tests.routines.test_canonical_routines -q` | 84 pruebas ejecutadas; 26 fallaron en contratos existentes de selector/carga, layout y medios, interacción de serie y idempotencia del estandarizador. No se atribuyen a la optimización sin una comparación aislada del estado de entrada del turno. |
| `python scripts/validate_canonical_routines.py` | `CANONICAL_ROUTINES_OK routines=4` |
| `python scripts/validate_routine_media.py` | `ROUTINE_MEDIA_OK routines=4` |
| `python scripts/build_pwa_service_worker.py` | `PWA_SERVICE_WORKER_OK resources=176 cache=./` |
| `node --check sw.js` | Aprobado |
| `git diff --check` | Aprobado; Git mostró avisos de conversión LF/CRLF, sin errores de whitespace |
| `python scripts/validate_repository.py` | Falla por ocho enlaces rotos preexistentes bajo `tmp/mujoco-rdl-poc-deps`; el validador también detectó inicialmente la fila de trazabilidad faltante de `NFR-PRF-001`, corregida en este cambio |

No se ejecutó una prueba E2E visual en navegador ni medición en teléfono. El repositorio no configura una URL pública de producción: `docs/08-operations/PWA_ANDROID.md` solo indica publicar la PWA en un host HTTPS estático. El remoto Git configurado apunta al repositorio fuente, no a una instalación web. Quedan pendientes carga real inicial, uso de CPU, FPS, temperatura y consumo de batería en navegador/dispositivo objetivo.

## Siguientes oportunidades, sujetas a compatibilidad

1. Extraer las imágenes `data:` de los Días 1 y 2 a archivos locales, con deduplicación y carga diferida; regenerar manifiesto/worker y volver a probar modo offline. Esto puede reducir transferencia y análisis inicial del HTML, aunque no elimina por sí mismo el coste total de precache.
2. Evaluar los GIF de 7.12 MB y 4.34 MB con un formato animado eficiente en una rama candidata. Antes de sustituirlos hay que comparar dimensiones, número de cuadros, duración/loop, calidad visual y reproducción real en los navegadores/dispositivos soportados.
3. Medir cuatro escenarios en dispositivo objetivo: apertura fría, scroll por cada día, sesión activa con temporizador y pestaña en segundo plano. Registrar tiempo de carga, CPU/FPS y batería con condiciones repetibles; aceptar un cambio solo si las animaciones y controles conservan su comportamiento.
