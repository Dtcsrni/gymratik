# Auditoría del algoritmo de validación de cargas

**Alcance:** hitos y progresión del historial local (`records.js`).  
**Estado:** heurística de control de calidad del registro; no es una evaluación
clínica ni una medición de capacidad física.  
**Persistencia:** solo lectura; el algoritmo no edita ni borra sesiones.

## Flujo verificado

1. Recibe el lote analítico de seis meses más las hasta 50 sesiones recientes,
   deduplicado por `sessionId`; considera registros de sesiones con al menos una
   serie completada, fecha disponible y carga seleccionada válida en kg o lb.
2. Convierte las cargas a kg para compararlas; la interfaz presenta kg/lb según
   la preferencia local.
3. Agrupa por rutina y ejercicio. En una sesión conserva el peso máximo válido
   y el número de series que coinciden con ese máximo.
4. Si el ejercicio tiene un perfil de referencia, admite la captura dentro de
   la banda `0.25 × referencia ≤ carga ≤ 2.5 × referencia`. Una captura fuera de
   esa banda queda en revisión.
5. Para capturas siguientes del mismo grupo, el cambio permitido es
   `max(paso del equipo, 0.10 × última carga aceptada)`. Un salto mayor queda
   para revisión y no se usa como nueva base.
6. Si no hay perfil de referencia, las capturas del ejercicio quedan para
   revisión. Las sesiones de otros ejercicios sí se procesan normalmente.
7. Un nuevo máximo se cuenta al superar el máximo aceptado anterior por más de
   0.001 kg. Empates no crean un récord nuevo.

## Perfiles y supuestos

`LOAD_PROFILES` contiene 26 perfiles con nombre/patrón, referencia en kg y paso
orientativo. Son constantes de producto por clase de ejercicio. No proceden de
una calibración de todas las máquinas, personas o gimnasios, ni están
respaldadas como umbrales universales por evidencia clínica. La banda amplia y
el paso/10 % intentan detectar errores de captura evidentes sin afirmar el
límite corporal o mecánico.

El agrupamiento incluye `routineId` y `exerciseId`; por ello una clave de
ejercicio distinta o la misma máquina en otra rutina no se unifica
automáticamente. El redondeo y la regla de empate se mantienen deterministas.

## UX y límites

El historial muestra la razón de revisión sin cambiar el dato original. El
resumen visible identifica la acción y un disclosure nativo explica banda,
salto, falta de referencia y límites. Quien entrena puede revisar el valor
apartado; el sistema no confirma automáticamente una carga dudosa.

El resultado depende de que nombre, ejercicio, unidad y carga hayan quedado
registrados correctamente. Una captura dentro de la banda no demuestra técnica,
RIR, esfuerzo, precisión de la máquina ni progreso fisiológico. La prueba de
Chromium usa sesiones sintéticas; comprensión con usuarios y validación física
siguen pendientes.

## QA

- `tests.test_records` verifica el contrato de contenido y marcadores.
- `tests.test_records_e2e` importa un fixture local sintético, comprueba
  categorías/valores, abre y cierra el disclosure y verifica los reportes a
  320, 390 y 1280 px.
- El test no escribe por consultar el historial; el round-trip del backup se
  verifica por separado en los contratos de persistencia.
