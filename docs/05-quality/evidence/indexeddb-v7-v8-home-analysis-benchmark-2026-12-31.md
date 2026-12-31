# Benchmark sintético IndexedDB v7→v8: consulta analítica de portada

- **Versión candidata:** Gymratik PWA 0.30.25, con IndexedDB v8.
- **Referencia:** `progress-store.js` de `21cfa645195d147c743bb76fd61e0332ef14e2a1` (IndexedDB v7).
- **Navegador:** Microsoft Edge 159.0.4402.78, headless, local.
- **Comando:** `python scripts/benchmark_history_queries.py --base-ref 21cfa645195d147c743bb76fd61e0332ef14e2a1 --sessions 1000 --activity 1000 --archives 100 --session-payload-bytes 8192 --iterations 5`.
- **Fixture sintético:** 1 000 sesiones con 8 192 caracteres de detalle en cada una, 1 000 actividades y 100 archivos; cinco consultas pareadas, orden alternado. La base y candidata devolvieron 1 000 sesiones analíticas y agregados de dashboard equivalentes.

| Métrica | v7 | v8 | Cambio mediano |
|---|---:|---:|---:|
| `getHomeSnapshot()` | 134,9 ms | 110,7 ms | −17,94 % |
| JSON serializado de `analysisHistory` | 8 451 891 B | 287 891 B | −96,59 % |
| JSON serializado de historia visible + análisis | 9 297 123 B | 374 499 B | −95,97 % |
| `getHistory(50)` | 4,9 ms | 5,0 ms | +2,04 % |
| Dashboard | 54,4 ms | 54,4 ms | 0,00 % |

La v8 materializa 100 filas de estado compactas en la portada y obtiene los detalles de solo las ocho tarjetas visibles; el historial de registros sigue disponible por su API propia. Las diferencias de tamaño describen JSON serializado, no heap real ni tráfico de red. Las mediciones de latencia corresponden a este host y fixture sintético; no acreditan menor consumo eléctrico ni representan el Realme GT 6. Los stores derivados agregan almacenamiento local y costo de backfill durante la migración. La actualización de PWA instalada y la medición física siguen pendientes.
