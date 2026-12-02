# Evidencia SDD — descanso al terminar un ejercicio

- **Requisito:** `FUN-TRN-025` (P1).
- **Prueba:** `TST-TRN-025`.
- **Comando:** `python -u scripts/e2e_routine_activity_check.py`.
- **Entorno:** Playwright con Microsoft Edge headless y servidor HTTP local; reloj virtual.
- **Resultado:** `E2E_ROUTINES_OK` (exit code `0`).

## Cobertura ejecutada

| Rutina | Ejercicios | Series efectivas validadas | Controles principales |
| --- | ---: | ---: | ---: |
| Día 1 — Espalda y bíceps | 7 | 23 | 7 |
| Día 2 — Pierna y glúteo | 7 | 23 | 7 |
| Día 3 — Pecho, hombro y tríceps | 7 | 22 | 7 |
| Día 4 — Pierna y equilibrio | 7 | 22 | 7 |
| **Total** | **28** | **90** | **28** |

En los cuatro días se comprobó que completar un ejercicio registra el mínimo de descanso prescrito, retira sus contadores activos y muestra el descanso global transcurrido/restante. El ejercicio siguiente no inicia antes del mínimo y puede continuar al quedar listo. El gesto sostenido de 5 s omite el descanso de transición; la sesión completada no crea descanso después del último ejercicio.

La suite integral adicional cubrió 7 tamaños de viewport y 28 comprobaciones rutina/tamaño, sin desbordamiento horizontal; contenido y navegación profunda offline; recursos de las cuatro rutinas; preferencias, carga sospechosa kg/lb y demás flujos de actividad. El E2E terminó con cero errores JavaScript, cero solicitudes requeridas fallidas y cero respuestas requeridas inválidas.

## Límite de validación

La prueba de interacción se ejecutó en Edge headless con reloj virtual. La revisión física en un teléfono Android queda pendiente; esta evidencia no atribuye resultados de hardware real.
