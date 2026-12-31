# Benchmark sintético de agregación de periodos del historial

- **Versión candidata:** Gymratik PWA 0.30.27.
- **Referencia:** `records.js` en `d615210337dd66367db7fd6f9eaaf34d66d18983`.
- **Runtime:** Node.js v24.18.0, Windows x64.
- **Método:** el script `scripts/benchmark_records_periods.js` extrae el helper de cada revisión Git, ejecuta cinco calentamientos, verifica igualdad exacta de los cuatro resultados y alterna orden de ejecución durante 21 o 101 pares.

| Fixture | Referencia | Candidato | Cambio | Pares | Salidas |
| --- | ---: | ---: | ---: | ---: | --- |
| 10 000 sesiones · 12 registros por sesión | 1.952 ms | 1.856 ms | −4.89 % | 101 | Idénticas |
| 100 000 sesiones · 25 registros por sesión | 35.804 ms | 25.518 ms | −28.73 % | 21 | Idénticas |

Comandos ejecutados:

```powershell
node scripts/benchmark_records_periods.js --base-ref d615210337dd66367db7fd6f9eaaf34d66d18983 --sessions 10000 --records-per-session 12 --iterations 101
node scripts/benchmark_records_periods.js --base-ref d615210337dd66367db7fd6f9eaaf34d66d18983 --sessions 100000 --records-per-session 25 --iterations 21
```

La pasada compartida evita filtrar cuatro veces la colección y recalcular la
suma de repeticiones para cada rango. El primer fixture ahorra aproximadamente
0.1 ms en este host; el resultado de estrés representa una carga grande
sintética. Ninguna medida es consumo de CPU aislado, heap, energía ni batería,
y no representa el Realme GT 6. Las pruebas funcionales también cubren límites
inclusivos, rangos superpuestos, fechas alternativas, sesiones sin series y
días repetidos.
