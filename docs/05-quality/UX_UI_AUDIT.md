# Auditoría transversal de UX/UI y energía

## Alcance

Se revisaron portada, acceso a plan/perfil/avance, historial, las cuatro
rutinas, preferencias visuales, arranque de la PWA, precarga offline,
animaciones en segundo plano, pruebas y trazabilidad. La revisión usa el
checkout de `main`; una captura de navegador no sustituye a pruebas del código
actual.

## Hallazgos y cambios

| ID | Evidencia del problema | Cambio aplicado |
|---|---|---|
| UX-001 | En `index.html`, `.topbar-meta` se oculta hasta 560 px; desaparecía también el único enlace visible al historial y las rutas principales quedaban dispersas en el documento largo. | Barra inferior OLED persistente en portada e historial, con cinco destinos, `aria-current`, foco visible, áreas seguras y margen de scroll; se oculta en orientación baja. |
| UX-002 | El texto HTML inicial de la próxima rutina mostraba 6 ejercicios y 20 series; el catálogo y la rutina canónica del Día 1 tienen 7 ejercicios y 23 series. | El fallback ahora coincide con los datos canónicos y una prueba compara catálogo, tarjeta, perfil y páginas de rutina. |
| PERF-001 | El historial registraba `data-page-hidden`, pero `display-mode.css` no pausaba todas las animaciones CSS; algunas decorativas podían continuar fuera de primer plano. | Regla compartida pausa las animaciones cuando `data-page-hidden="true"`; el modo Lite sigue eliminándolas. |
| PERF-002 | El arranque incompleto tenía `setInterval(..., 30000)`, incluso sin una tarea útil si la red no estaba disponible o la pestaña quedaba atrás. | Controlador aislado con reintento al volver a primer plano o recuperar conexión, espera exponencial acotada a cinco minutos y cancelación al ocultar la página. |
| PERF-003 | El selector de discos aplicaba desenfoque de fondo durante un diálogo de interacción. | Se conserva un velo oscuro estático y se retira el desenfoque; una prueba de contrato verifica ambos. |

## Validación disponible

- `tests.test_homepage`, `tests.test_records`, `tests.test_display_preferences`
  y `tests.test_startup_retry` cubren rutas, estado actual, safe-area, pausa y
  reintentos.
- `scripts/e2e_routine_activity_check.py --navigation-only` comprueba
  navegación, altura táctil, overflow, orientación baja y el pie del contenido
  en 320, 360, 390 y 560 px.
- `tests.test_plate_picker_contract` comprueba que el selector conserva el
  oscurecimiento y no aplica `backdrop-filter`.

## Pendientes con evidencia requerida

- El manifiesto final incluye 222 recursos y suma 49 231 062 bytes, bajo el
  presupuesto de 50 000 000. Los 69 derivados aprobados se incluyen en el
  precache; el E2E offline verificó recursos y rutas profundas sin red. Las
  fuentes originales se conservan en el repositorio.
- Chromium local validó la versión 0.15.0 en los cuatro días, incluido el
  avance, persistencia, cierre y celebración. No se conectó un Realme GT 6 ni
  se midió energía física.
- La comparación de consumo Full/Lite y la primera pintura de las rutinas en
  red lenta siguen pendientes de dispositivo/navegador controlados. El modo
  Lite no reduce el tamaño del paquete ni modifica la frecuencia del panel.
