# Benchmark sintético de consultas IndexedDB v6→v7

- **Runtime de referencia:** IndexedDB v6 en `c7d67d0`.
- **Runtime actual:** IndexedDB v7 en `bb343a6beeeccad2ec57dae6851bf32289a1502b`.
- **Navegador:** Microsoft Edge 159.0.4402.78, headless; Playwright for Python 1.61.0.
- **Comando:** `python scripts/benchmark_history_queries.py --base-ref c7d67d0 --sessions 1000 --activity 1000 --archives 100 --session-payload-bytes 8192 --iterations 4`.
- **Fixture sintético:** 1 000 sesiones con 8 192 caracteres de detalle por registro, 1 000 actividades y 100 archivos; cuatro pares alternados después de calentar las dos consultas. No contiene datos personales.
- **`getHistory(50)`:** mediana v6 4.45 ms; v7 4.35 ms (−2.25 %). Ambos retornaron 50 filas.
- **Dashboard:** mediana v6 44.85 ms; v7 45.20 ms (+0.78 %). Los agregados coincidieron: 1 000 sesiones iniciadas/completadas, 10 000 series registradas y un día de actividad.
- **Interpretación:** las diferencias son pequeñas en este host y fixture; no permiten afirmar mejora o regresión. El resultado caracteriza consultas posteriores al calentamiento, no el costo de migración v6→v7, la memoria máxima, la energía ni el comportamiento en un teléfono.
