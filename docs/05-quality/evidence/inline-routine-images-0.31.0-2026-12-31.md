# Evidencia: externalización de fotos incrustadas en rutinas

- **Versión candidata:** Gymratik PWA 0.31.0.
- **Base comparada:** `629e081765dd01bc275dc19de9854118d9201122` (0.30.29).
- **Candidato medido:** worktree sobre `d679648d1d3bed9e3ec26fc6aea2fc21326cfbba`, con cambios locales sin commit.
- **Entorno:** Chromium 149.0.7827.55, Playwright 1.61.0, viewport 390×844, cinco contextos nuevos por día y revisión.
- **Método:** servidor local sirve los HTML base desde `git show` y los HTML/recursos actuales desde el worktree; `service_workers="block"`; se mide respuesta HTML, DCL, evento load e imágenes pedidas/cargadas.

| Rutina | Métrica | Base | Candidata | Cambio |
|---|---|---:|---:|---:|
| Día 1 | Bytes de respuesta HTML | 1,236,738 | 829,384 | −32.97 % |
| Día 1 | DOMContentLoaded mediano | 375.2 ms | 382.6 ms | +1.97 % |
| Día 1 | `load` mediano | 397.6 ms | 398.4 ms | +0.20 % |
| Día 1 | Fotos data URI | 2 | 0 | −2 |
| Día 1 | Recursos externalizados pedidos en el primer viewport | 0 | 0 | sin cambio observable |
| Día 2 | Bytes de respuesta HTML | 2,830,605 | 839,530 | −70.34 % |
| Día 2 | DOMContentLoaded mediano | 488.4 ms | 386.9 ms | −20.78 % |
| Día 2 | `load` mediano | 505.7 ms | 404.6 ms | −20.00 % |
| Día 2 | Imágenes cargadas al abrir | 41 | 21 | −48.78 % |
| Día 2 | Fotos data URI | 22 | 0 | −22 |
| Día 2 | Recursos externalizados pedidos/cargados | 0/0 | 2/2 | carga diferida observada |

## Interpretación y límites

Los bytes indican solo el documento HTML. El ahorro del Día 1 reduce transferencia del HTML, pero no mejoró la latencia mediana en esta corrida. En el Día 2 se redujeron tanto el HTML como las imágenes decodificadas en la vista inicial; dos de las 22 referencias externalizadas entraron en el viewport y se pidieron. Las 24 referencias corresponden a 22 archivos únicos (1,735,539 bytes) que conservan los bytes originales, su formato real y su disponibilidad offline; los originales preexistentes del repositorio no se reemplazaron.

Estas mediciones describen carga local de navegador. No miden CPU sostenida, energía ni batería de un Realme GT 6. La salida completa de cinco muestras por condición se generó con `python scripts/benchmark_inline_routine_images.py --base-ref 629e081765dd01bc275dc19de9854118d9201122`; el script informa `candidateWorktreeDirty=true`. Se repetirá sobre el SHA commit del candidato antes del gate de release.
