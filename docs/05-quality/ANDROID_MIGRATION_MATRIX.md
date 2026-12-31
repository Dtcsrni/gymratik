# Matriz de migración PWA → Android

El baseline inicial del port se congeló con Gymratik PWA **0.10.1**. La
referencia vigente para paridad Android es Gymratik PWA **0.30.8**, commit
`52f6520689404d7964d4d38a7e8b90b25eeeaaa8`, con huellas SHA-256 de producto en
[`android-pwa-baseline.json`](android-pwa-baseline.json). Esta aceptación
conserva OLED en Full, Lite apagado por defecto, IndexedDB v7 y el inventario
offline optimizado; además incorpora jerarquía visual compartida para portada,
rutinas e historial, tokens de color/estado/foco con contraste automatizado,
superficies OLED consistentes, primera pintura negra verificada con demora de
CSS y comprobación del modo Lite en seis vistas;
mantiene estados semánticos, indicadores de progreso, navegación accesible y
zoom nativo del navegador disponible en todas las vistas.
La comprobación de expiración local evita escrituras cuando no existen sesiones
activas de fechas anteriores y conserva la atomicidad de sesión/resumen cuando
sí debe cerrar una sesión vencida.
El historial explica la heurística de validación de cargas en un disclosure
accesible, con sus límites y el fallback sin perfil.
También conserva la recuperación limpia de la cola de escrituras, invalidaciones
de IndexedDB entre pestañas sin payload personal y las consultas acotadas de
historial/restauración.
El E2E Playwright actualiza desde IndexedDB v4→v7, verifica el índice y el
backfill, conserva datos anteriores y restaura tras recarga. Los cambios
posteriores requieren revisión explícita; la referencia no se actualiza
automáticamente.

## Estados y evidencia

Cada fila usa `passed`, `failed`, `skipped` o `not-run`. `skipped` requiere
justificación y no cuenta como aprobado. La evidencia registra versión de la
app, sistema/API, emulador o dispositivo, commit y archivo de salida. Si falla,
se anota el fallo reproducible y el siguiente paso. Evidencia sintética,
emulada y del Realme GT 6 se reporta en columnas distintas; ninguna sustituye a
otra.

| Flujo/estado PWA | Contrato que debe conservar Android | Requisito | Prueba / evidencia | Estado | Fallo y siguiente paso |
|---|---|---|---|---|---|
| Elegir Día 1–4 e iniciar | Mismo día y orden canónico, interfaz Compose nativa | FUN-AND-001, FUN-AND-002 | E2E de lista a sesión para los 4 días | not-run | Implementar catálogo y fixtures; luego ejecutar en emuladores API 34 y estable |
| Calentamiento, cardio y movilidad | Fases, duración, omisión y avance iguales a PWA | FUN-AND-003 | E2E de flujo normal, omisión permitida y límites | not-run | Extraer contrato PWA congelado y probar transiciones |
| Preparación/descanso | 16 s por serie/fase aplicable, cuenta regresiva persistente y descanso específico | FUN-AND-004 | E2E con reloj controlable y avance de proceso | not-run | Implementar reloj monotónico y persistencia de deadline |
| Registrar series | Repeticiones/carga opcionales, cada confirmación durable e idempotente | FUN-AND-005 | E2E guarda, vuelve, mata proceso y reabre | not-run | Room y transacción; luego restauración de sesión activa |
| Saltar descanso/ejercicio | Mantener 5 s para descanso; 10 s para omitir ejercicio; cancelación al soltar antes | FUN-AND-006 | E2E tacto/teclado y umbrales justo antes/en el límite | not-run | Implementar gesto accesible y usar reloj inyectable |
| Cierre completo/parcial e historial | Cierre automático al terminar; parcial conserva solo confirmadas | FUN-AND-007 | E2E completa y parcial, consulta de historial | not-run | Implementar estados terminales y verificar duplicados |
| Perfil/progreso semanal | Reglas actuales, perfil local, rotación semanal e historial preservado | FUN-AND-008 | Importación fixture, rotación y reapertura | not-run | Portar contrato sin cambios de producto |
| Offline y retorno de fondo | Entrenamiento sigue usable sin red; retoma fase y tiempo restante | FUN-AND-009 | E2E modo avión, background/foreground y proceso recreado | not-run | Usar datos/medios empaquetados y Room |
| Importar respaldo Web v3 | Vista previa; fusionar nuevos; no sobrescribir cambios Android; conflictos explícitos | FUN-AND-010 | Upgrade/restore con fixtures v3 válidos e inválidos | not-run | Definir identidad/deduplicación y validar sin mutación previa |
| Exportar Android | Archivo cifrado con frase; archivo/frase permiten restaurar; pérdida de frase no recuperable | FUN-AND-011 | Round-trip, frase errónea, truncado y límites de tamaño | not-run | Elegir formato/versionado y pruebas de restauración |
| Temporizador con app cerrada/reinicio | Alarmas exactas solo tras permiso contextual; denegación no bloquea sesión | FUN-AND-012 | Permiso permitido/denegado, reinicio y alarma vencida | not-run | Implementar receiver y comprobar en emulador/GT6 |
| Arranque/splash | Inicialización local antes de portada; sin chequeo/descarga obligatoria de red | FUN-AND-013 | cold/warm start y apertura offline | not-run | Medir baseline antes de congelar umbrales |
| Accesibilidad visual | Semántica, foco, tamaño, movimiento reducido y estados legibles nativos | NFR-AND-005 | Capturas y assertions por flujo/configuración | not-run | Definir referencias después del primer render Android |

## Rutas de prueba proporcionales

- **E2E de UI:** inicio → rutina → calentamiento → series/descansos → cierre →
  historial. Es el camino principal; cubre las cuatro rutinas y estados
  relevantes sin probar el producto cartesiano infinito de cada número.
- **Offline:** datos locales, medios, inicio y una sesión completa en modo avión;
  transición de conexión sin duplicación ni pérdida.
- **Restauración:** actualización IndexedDB v4→v7; fixture de respaldo PWA
  esquema 3 compatible, previsualización, fusión/conflicto, archivo dañado,
  exportación Android cifrada y restauración en instalación limpia.
- **Rendimiento/batería:** TTFD y frames en emulador reproducible; consumo
  energético y tiempo prolongado se miden en el GT 6 real y se reportan por
  separado. No se infiere consumo físico de una captura del emulador.
- **Recursos de app vs QA:** solo recursos de producto incluidos por el baseline
  congelado entran a Android. Capturas, trazas, logs, prototipos 3D y archivos de
  `tmp/` son evidencia/QA o artefactos locales; no se empaquetan como recursos de
  la app sin una decisión de producto y procedencia.

## Preflight de referencia

`python scripts/validate_repository.py` verifica raíz Git, commit disponible,
versión PWA y hashes antes de validar requisitos, documentos y rutinas. Los
archivos modificados y no rastreados se cuentan y se informan; por sí solos no
invalidan el baseline ni se incorporan a la migración. Cualquier hash del
baseline que no coincida bloquea el preflight y exige revisar/aceptar una nueva
versión fuente explícitamente. Los datos personales y respaldos locales no son
evidencia de prueba ni se leen por el preflight.
