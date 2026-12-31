# Perfil sintético de escala de portada e historial

- **Runtime examinado:** `progress-store.js` de Gymratik PWA 0.30.27,
  commit `60f28a92432bd5f5346ec095a08964f20f5a6e4a` (sin cambios de runtime en
  los commits posteriores de documentación).
- **Herramienta:** `scripts/benchmark_history_queries.py`, Microsoft Edge
  disponible en el host y Playwright para Python.
- **Métrica:** mediana de `getHomeSnapshot()` en nueve iteraciones para 100
  sesiones y cinco iteraciones para 1 000 y 10 000; se alternaron dos contextos
  IndexedDB sembrados con el mismo código y se compararon sus contadores y
  cantidades. El tamaño informado es JSON serializado para dimensionar la
  respuesta del benchmark, no bytes de red de la PWA.

| Sesiones | Actividad | Mediana de portada | Análisis devuelto | JSON de `analysisHistory` |
| ---: | ---: | ---: | ---: | ---: |
| 100 | 100 | 15.4 ms | 100 filas | 28 691 bytes |
| 1 000 | 1 000 | 82.5 ms | 1 000 filas | 287 891 bytes |
| 10 000 | 10 000 | 751.2 ms | 10 000 filas | 2 888 891 bytes |
| 10 000 | 0 | 516.4 ms | 10 000 filas | 2 888 891 bytes |

Comandos ejecutados desde la raíz del repositorio:

```powershell
python scripts/benchmark_history_queries.py --base-ref HEAD --sessions 100 --activity 100 --archives 10 --iterations 9
python scripts/benchmark_history_queries.py --base-ref HEAD --sessions 1000 --activity 1000 --archives 100 --iterations 7
python scripts/benchmark_history_queries.py --base-ref HEAD --sessions 10000 --activity 10000 --archives 1000 --iterations 5
python scripts/benchmark_history_queries.py --base-ref HEAD --sessions 10000 --activity 0 --archives 0 --iterations 5
```

El harness compara dos copias del mismo runtime para verificar determinismo,
no una optimización contra una versión anterior. Los fixtures sintéticos
concentran todas las sesiones dentro de la ventana analítica y no representan
la distribución de entrenamientos reales. El caso de 10 000 sesiones muestra
crecimiento lineal y un costo apreciable de análisis/materialización; por sí
solo no justifica un esquema de agregados que aumentaría las obligaciones de
migración, escritura, restauración y respaldo. La medición no incluye CPU
aislada, heap máximo ni batería. Antes de una proyección persistida adicional
se necesita un conjunto de uso representativo y conservar pruebas de upgrade,
importación, rollback y equivalencia de indicadores.
