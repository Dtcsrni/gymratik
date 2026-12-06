# Día 2 · Pierna + Glúteo · contenido y maquetación

**Actualización documental:** 2026-12-06; v4 bloquea el avance desde cardio hasta cumplir 16 minutos y conserva las claves e historial de las series.

## Estado y objetivo

La versión canónica es `canonicas/Rutina_Dia_2_Pierna_Gluteo_V1.html`. Su objetivo es presentar una sesión de tren inferior para un adulto sano con prioridad práctica en máquinas, 23 series efectivas, instrucciones visuales y progresión reproducible. Esta ficha describe el contenido HTML v4 visible el 2026-12-06.

La prioridad de máquinas es una restricción y preferencia de diseño: favorece estabilidad, disponibilidad y registro de carga. El hip thrust se presenta en máquina, de acuerdo con la referencia de equipo y la secuencia de fases de la fuente local. No se presenta la selección como superioridad fisiológica universal frente al peso libre.

La maquetación hereda directamente la plantilla canónica vigente del Día 1: cabecera de sesión, guía rápida, calentamiento visual, seguimiento del calentamiento, resumen de sesión, progreso de las 23 series, tarjetas de ejercicio, reglas de ejecución y reinicio de sesión. El builder toma el HTML del Día 1 como `TEMPLATE` para evitar una segunda plantilla divergente.

## Prescripción aprobada

| # | Ejercicio | Series | Repeticiones | Descanso | Función principal |
|---:|---|---:|---:|---:|---|
| 1 | Hack squat | 3 | 8–12 | 3.25–3.75 min | Sentadilla guiada; cuádriceps, con glúteos como sinergistas |
| 2 | Hip thrust en máquina | 3 | 8–12 | 2.75–3.25 min | Extensión de cadera; glúteo mayor |
| 3 | Prensa de piernas | 3 | 8–12 | 2.5–3.5 min | Extensión de rodilla y cadera |
| 4 | Curl femoral sentado en máquina | 4 | 8–12 | 2.25–2.75 min | Flexión de rodilla; isquiosurales |
| 5 | Extensión de piernas | 4 | 8–12 | 1.75–2.25 min | Extensión de rodilla; cuádriceps |
| 6 | Pantorrillas de pie | 3 | 8–12 | 1.75–2.25 min | Flexión plantar; gastrocnemio y sóleo |
| 7 | Abducción de cadera sentada | 3 | 8–12 | 1.25–1.75 min | Abductores; glúteo medio como objetivo regional |

La suma es `3 + 3 + 3 + 4 + 4 + 3 + 3 = 23` series efectivas. Las series de aproximación no se contabilizan.

## Criterio científico aplicado

- **ACSM 2026** sintetiza 137 revisiones en adultos sanos y respalda que el entrenamiento de resistencia mejora hipertrofia; un volumen mayor puede ayudar, con rendimientos decrecientes. No prueba que esta selección exacta sea superior.
- **Pelland et al. 2026** encontró una relación positiva entre volumen y tamaño muscular con rendimientos decrecientes; las series indirectas importan para el cálculo semanal.
- El rango de `8–12` repeticiones y las series múltiples son opciones plausibles para hipertrofia, pero no se presentan como el único rango eficaz ni como dosis individual óptima.
- La regla de RIR 2–3 en compuestos al inicio y 1–2 al final/aislamientos evita exigir fallo sistemático. El metaanálisis de **Refalo et al. 2023** no encontró superioridad clara del fallo momentáneo.
- La revisión de **Singer et al. 2024** incluyó pocos estudios y las estimaciones son inciertas; los descansos configurados son márgenes operativos que se amplían si cae el rendimiento, no óptimos universales.

Fuentes: [ACSM 2026](https://pubmed.ncbi.nlm.nih.gov/41843416/), [Pelland et al. 2026](https://pubmed.ncbi.nlm.nih.gov/41343037/), [Refalo et al. 2023](https://pubmed.ncbi.nlm.nih.gov/36334240/), [Singer et al. 2024](https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2024.1429789/full) y [Heidel et al. 2022](https://pubmed.ncbi.nlm.nih.gov/34609100/).

## Calentamiento y duración

- Cardio moderado: `16 min mínimo` por sesión; podrás hablar en frases, pero no cantar. Mantén el esfuerzo moderado y elige una máquina que no fatigue las piernas antes de las series.
- Movilidad dinámica: `3–5 min`, cadera, rodilla y tobillo, sin dolor ni rebotes.
- Aproximación: `2–3 series` progresivas antes del primer ejercicio pesado; no son series efectivas.
- Preparación: cardio (`≥16 min`) más movilidad (`3–5 min`) suma `≥19 min`. El dashboard del HTML muestra `90–115 min`; sigue siendo una estimación no medida y puede subestimar la sesión tras aumentar el cardio.

## Reglas de progresión y seguridad

Completa el extremo alto del rango en todas las series con técnica estable y RIR objetivo; después aumenta ligeramente la carga y vuelve al extremo bajo. Si el apoyo, la alineación o el control pélvico se deterioran, reduce la carga o aumenta el descanso. Dolor agudo, síntomas neurológicos, respiratorios o cardiovasculares, o pérdida clara de función requieren detener la sesión y buscar valoración apropiada.

## Medios y límites de evidencia

La salida canónica actual tiene siete tarjetas: cinco parejas estáticas Inicio/Final, una guía estática de tres pasos para el hip thrust y una tarjeta de abducción con pareja estática más GIF local. Las tarjetas 1–6 declaran `data-media-mode="STATIC_ONLY"`; la tarjeta 7 declara `GIF`. El hip thrust conserva una referencia visual de máquina y una liga opcional a la demostración oficial `CORRECT FORM`; no promete un GIF local. La guía indica apoyo de espalda y cabeza, pies firmes, ajuste del rodillo y flexión/extensión controlada. No se muestra el panel `INCORRECT FORM`.

Los GIFs de ejercicio registrados en `evidencia/dia2_media_manifest.json` son candidatos históricos y no forman parte del render canónico. El calentamiento tiene su propio visor GIF, separado de las tarjetas. La auditoría visual del 9 de octubre verificó las cinco parejas y la guía de hip thrust; la secuencia está en [la evidencia visual](../../docs/05-quality/evidence/routine-phase-pairs-2026-10-09.jpg).

El visor de calentamiento conserva sus GIF y miniaturas estáticas. La revisión visual registrada cubre las cinco parejas y la guía de hip thrust; la pareja y el GIF de la séptima tarjeta se deben revisar con el mismo criterio. La procedencia individual de algunas imágenes embebidas permanece pendiente.

## Criterios de aceptación

- El encabezado y dashboard muestran exactamente `7 ejercicios · 23 series efectivas`.
- Las métricas de tarjetas muestran `3, 3, 3, 4, 4, 3, 3` series.
- La cabecera, guía rápida, calentamiento, resumen, tarjetas y cierre siguen la jerarquía del Día 1.
- El seguimiento del calentamiento y el progreso de sesión están presentes y conservan los identificadores funcionales del template (`warmupTracker`, `sessionGamification`, `resetSession`).
- El hip thrust se identifica como ejercicio en máquina; su referencia de equipo y guía no mezclan imágenes de barra.
- Las tarjetas 1–6 declaran `STATIC_ONLY`; la tarjeta 7 declara `GIF`. Se conservan cinco parejas Inicio/Final, la guía `hipThrustGuide` de tres pasos y la pareja/GIF de abducción.
- La revisión visual del 9 de octubre cubre las cinco parejas y la guía del hip thrust; registrar una revisión visual de la pareja y el GIF de la tarjeta 7 antes de afirmar cobertura completa. Los GIF del calentamiento se documentan y validan por separado.
- La ficha conserva alternativas, RIR, progresión, señales de detención y límites de evidencia.
- Se ejecuta `python scripts/validate_repository.py` y se revisa el render en escritorio y móvil.
