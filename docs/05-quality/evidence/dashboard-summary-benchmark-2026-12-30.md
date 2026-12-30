# Benchmark sintético del resumen del dashboard

- **Runtime:** Microsoft Edge headless en el host de desarrollo.
- **Revisión base:** `HEAD` previo al cambio de IndexedDB v6.
- **Comando:** `python scripts/benchmark_history_queries.py --base-ref HEAD --sessions 1000 --activity 1000 --archives 100 --session-payload-bytes 8192 --iterations 4`.
- **Fixture:** 1 000 sesiones con 8 192 caracteres sintéticos por detalle, 1 000 actividades y 100 snapshots archivados.
- **Dashboard:** mediana base 81.3 ms; v6 47.95 ms (−41.02 %). Los cuatro agregados coinciden.
- **Historial:** `getHistory(50)` mediana base 4.6 ms; v6 4.9 ms (+6.52 %).
- **Límite:** prueba sintética pequeña de navegador de escritorio. No mide energía, memoria máxima ni costo de backfill en un GT 6; no permite atribuir el pequeño cambio del historial al código frente a variación del host.
