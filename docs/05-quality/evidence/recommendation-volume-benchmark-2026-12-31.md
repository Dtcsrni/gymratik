# Benchmark sintético de ventanas del recomendador

- **Código evaluado:** PWA 0.30.24, commit `98a5161be96908ed6af9cef4485716a0e74bd2c9`.
- **Referencia:** PWA 0.30.23, commit `117a1b729696f3e2005ac347ccfd556f30f2d074`.
- **Comando:** `node docs/05-quality/evidence/benchmark_recommendation_volume.js 117a1b729696f3e2005ac347ccfd556f30f2d074`
- **Entorno:** Node.js v24.18.0, `win32 x64`.
- **Fixture:** 10 000 sesiones sintéticas `day1`, una serie detallada por sesión, marcas separadas por 8 minutos; 10 000 registros de rendimiento. La ventana resultante abarca aproximadamente 56 días.
- **Método:** tres corridas independientes; cada una hizo cinco calentamientos por algoritmo y 21 pares secuenciales referencia/candidato. Se comparan volumen, confiabilidad y conteo en las ventanas de siete días y 48 horas antes de medir.

| Corrida | Mediana referencia (.23) | Mediana candidato (.24) | Diferencia | Salidas iguales |
|---|---:|---:|---:|---|
| 1 | 16.351 ms | 11.841 ms | −27.59 % | Sí |
| 2 | 16.071 ms | 11.619 ms | −27.70 % | Sí |
| 3 | 25.019 ms | 17.665 ms | −29.39 % | Sí |

La cifra corresponde a tiempo transcurrido para este fixture en Node sobre el host. No es una medición aislada de CPU, no estima batería y no representa el rendimiento de Chrome en Realme GT 6. El script permite repetir la comparación con el mismo baseline o probar otro commit de referencia.
