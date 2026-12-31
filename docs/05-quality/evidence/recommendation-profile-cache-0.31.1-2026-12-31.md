# Benchmark de índices del recomendador — Gymratik 0.31.1

- **Base:** PWA 0.31.0, `a08230058940040e49cd718fcc255e879e54533a`.
- **Candidato:** PWA 0.31.1, `d8c87224b394ed4b17f69ada492201bff22dd113` (código del recomendador y versión publicados en ese commit).
- **Comando:** `node docs/05-quality/evidence/benchmark_recommendation_volume.js a08230058940040e49cd718fcc255e879e54533a 10000 101`.
- **Entorno:** Node.js v24.18.0, Windows x64.
- **Fixture:** 10,000 sesiones sintéticas y 10,000 registros de rendimiento, una serie detallada por sesión; cinco calentamientos por algoritmo y 101 pares.
- **Validez funcional:** ambos algoritmos produjeron resultados idénticos para volumen, confiabilidad y conteo de siete días y 48 horas.

| Mediana base | Mediana 0.31.1 | Cambio |
|---:|---:|---:|
| 11.351 ms | 9.172 ms | −19.20 % |

0.31.1 precalcula los mapas de ejercicios dentro de cada rutina una vez por
ejecución del recomendador y los reutiliza entre sesiones. La diferencia
corresponde a tiempo transcurrido de JavaScript en un fixture sintético de
Node; no es una medición aislada de CPU, no representa uso real y no demuestra
ahorro de batería en un Realme GT 6.
