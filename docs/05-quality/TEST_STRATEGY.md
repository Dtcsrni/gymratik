# Estrategia de pruebas de Gymratik PWA

La política obligatoria de especificación, trazabilidad y cierre es
[SDD_POLICY.md](SDD_POLICY.md).

## Objetivo

Demostrar los comportamientos del [SRS activo](../01-requirements/SRS.md), vinculando cada conclusión con una prueba y su nivel de evidencia. La estructura documental está en [TDD_SDD_SERIES.md](../00-governance/TDD_SDD_SERIES.md).

## Capas

| Capa | Ejemplos | Uso |
|---|---|---|
| Validadores | Markdown, enlaces, requisitos, rutinas, medios, contratos | Cada cambio pertinente |
| Unitarias | persistencia, esquema, estados, Service Worker | Cada cambio pertinente |
| Integración local | IndexedDB, migración y respaldo con fixtures | Cambios de datos |
| Navegador | flujo de inicio, sesión, instalación y offline | Cambios de interfaz/PWA |
| Dispositivo | PWA instalada, modo avión, permisos reales | Solo para confirmar comportamiento físico |

## Casos críticos

- **TST-CAN-008:** comprobar en las cuatro rutinas el contrato de foco, bloqueo por máquina ocupada, zoom móvil desactivado, rótulos visuales por sección y almacenamiento/visualización independiente de carga de aproximación y última carga normal registrada; la última aproximación histórica por ejercicio se restaura con su unidad sin sustituir un borrador actual.
- **TST-CAN-009:** comprobar en las cuatro rutinas el resumen de cierre completo/parcial, series y repeticiones confirmadas, ejercicios omitidos, duración, exclusión del calentamiento y reintento de guardado sin éxito prematuro.
- **TST-CAN-010:** comprobar en las cuatro rutinas que cada serie se persiste automáticamente, la última serie cierra el día sin botón, omitir el último ejercicio cierra una sesión parcial y el control de cierre anticipado se identifica como opcional.
- **TST-CAN-011:** revisar cada tarjeta de los cuatro días en 320–430 px; misma secuencia encabezado → referencia visual → prescripción/control/técnica, títulos presentes, sin huecos vacíos amplios, barra fija sin recorte y mascota animada de 74–86 px según ancho. La comprobación de las 16 s reanudables de aproximación/series queda en **TST-TRN-010** de TDD-005.
- **TST-UX-001:** en navegador móvil/teclado, verificar que el foco de ejercicio se muestra también con la barra plegada, que cada control bloqueado permanece inerte y que liberar la máquina restaura el estado previo. La ejecución física queda pendiente.
- **TST-PRO-006:** perfil vacío presenta el formulario inicial; guardar conserva navegación y progreso; perfil ya definido no se redirige.
- **TST-PRO-007:** mensajes de actividad se derivan de datos locales disponibles sin inventar resultados ni modificar registros.
- **TST-PRO-016:** mover un reloj de prueba al inicio de una semana local nueva; el avance anterior deja de contar, pero cada snapshot completo queda archivado; repetir apertura de portada y comprobar archivo idempotente. Una sesión fechada iniciada hoy persiste incluso con cero series.
- **TST-PRO-017:** la interfaz identifica el origen, IndexedDB v3, claves fallback/snapshots/archivo de localStorage y JSON `gymratik-backup` esquema 3; exportar/importar conserva cargas de aproximación históricas, y un respaldo v3 sin ese campo se importa con historial de aproximación vacío.
- **TST-PRO-018:** revisar cada llamada de borrado y probar que solo se alcanza mediante reinicio confirmado o importación de reemplazo confirmada; esas acciones incluyen snapshots archivados. Actualizar/reabrir/migrar/rotar conserva snapshots e historial. Documentar que la limpieza del navegador/sistema operativo está fuera del control de la PWA.
- **TST-PRO-020:** fijar un reloj local y sesiones de cuatro días con estados completos, parciales, activos, duplicados, sin series, fuera de semana y datos heredados de snapshots; comprobar conteo, orden, grupos y recomendación entre los cuatro candidatos, incluido el Día 4 como parte de la rotación cuando cubra mejor los déficits, ciclo cubierto y continuación de sesión activa. En Playwright móvil, verificar pills, texto legible y ausencia de overflow a 320×568 y 390×844; `prefers-reduced-motion` elimina su animación de entrada.
- **TST-PRO-021:** comprobar que la portada presenta junto al CTA el motivo concreto de la rutina recomendada, también ante falta de datos de volumen; verificar transiciones breves en portada, perfil y registros, que la pestaña oculta pausa animaciones decorativas y que `prefers-reduced-motion` las elimina.
- **TST-PRO-022:** en las cuatro rutinas, agregar varias piezas lb/kg, verificar la conversión mixta, quitar piezas, limpiar, aplicar y reabrir/cerrar el panel; comprobar límites y que la carga confirmada se guarda mediante el borrador existente sin añadir peso de barra/máquina.
- **TST-PRO-023:** probar que full es el valor por defecto y conserva paleta OLED oscura; alternar Lite en portada, rutina e historial, recargar y abrir otra pestaña; verificar sincronización de control, pausa/restauración de medios animados, ausencia de animación/sombra/desenfoque decorativo y persistencia intacta de temporizadores, captura de series y datos de perfil/backup.
- **TST-TRN-023:** recorrer los temporizadores de calentamiento, preparación y descanso en las cuatro rutinas; verificar una única señal en los últimos tres segundos cuando la página está visible y el sonido está habilitado, sin señal al cargar/reanudar automáticamente, y con movimiento reducido.
- **TST-TRN-024:** en las cuatro rutinas, comprobar que la pastilla de descanso cuenta el tiempo transcurrido y que el contador y la acción siguen mostrando el restante; al completar el ejercicio desaparece el contador activo.
- **TST-TRN-025:** en las cuatro rutinas, completar la última serie de un ejercicio y verificar que su tarjeta no conserva pills activas; el estado global mide tiempo transcurrido y restante según el mínimo de ese ejercicio, bloquea el siguiente inicio hasta el umbral y permite omitir solo con gesto de 5 s; comprobar persistencia tras recarga y que la última serie de la rutina completa cierra la sesión sin descanso final.

Los casos específicos de actualización, privacidad, rutinas y medios están en [TDD-005](TDD-005-pwa-perfil-e2e.md), [TDD-002](TDD-002-integridad-rutinas-canonicas.md) y [TDD-004](TDD-004-medios-formato-y-correspondencia.md).

## Casos frontera

- Cambio de fecha local al cruzar lunes, zona horaria o horario de verano.
- Cierre/recarga durante calentamiento, descanso o sesión sin series completadas.
- Snapshot sin fecha semanal confiable.
- Migración interrumpida, store desconocido o transacción fallida.
- Archivo v3 corrupto, sobredimensionado, mal tipado o de versión incompatible.
- Cuota insuficiente o red interrumpida durante actualización de recursos.
- Movimiento reducido, almacenamiento privado o IndexedDB no disponible.

## Evidencia de entrega

- El recorrido E2E SDD del 2026-12-01 está en [evidencia de E2E](evidence/sdd-e2e-2026-12-01.md); declara ejecuciones, correcciones, fallos iniciales y límites del entorno.
- Registrar comando, salida, fecha, plataforma y limitaciones.
- Diferenciar prueba automatizada, navegador emulado, navegador publicado y dispositivo físico.
- No presentar una prueba sintética como publicación o compatibilidad física.
- Usar fixtures sintéticos; no copiar datos personales reales al repositorio.
- Ejecutar `python scripts/validate_repository.py` antes de integrar cambios.

El gate estático de rendimiento se especifica como **TST-PERF-001** en [TDD-005](TDD-005-pwa-perfil-e2e.md) y queda registrado en la [auditoría del 2026-12-04](evidence/performance-audit-2026-12-04.md). Las mediciones de FPS, CPU, carga y batería requieren navegador y dispositivo reales; siguen pendientes y no se infieren del tamaño de los recursos.
