# Gymratik · contratos

Especificación propuesta para revisión. Prioridad crítica en datos, sesión, actualización y QA. Alta en el resto. Cada ID hereda Fnn y Tnn por el número inicial. Aplicar al proyecto PWA exclusivamente. Los nombres de módulos nuevos son destinos propuestos. No editar salidas generadas a mano.

# F01 · Arquitectura y decisiones

01A. Registrar en docs/03-architecture/adr el mapa de rutas, dependencias y paridad de los 14 módulos. Base elegida: módulos ES nativos, JavaScript y salida estática con rutas relativas; el microbenchmark preliminar no sustituye medición del sistema completo. Mantener Python para generación y pruebas existentes. Sin servidor de datos, framework CSS ni gestor global adicional inicialmente. Una dependencia de producción exige ADR y comparación reproducible de tamaño, rendimiento, accesibilidad y mantenimiento.

01B. La decisión inicial de ES nativo frente a React DOM y Preact está documentada en ADR-037; no establece que el sistema completo ya esté optimizado. React Bits queda evaluado como fuente de patrones, no como dependencia. Reabrir la decisión solo con evidencia de coste total del sistema y migración reversible.

01C. Separar src/domain (catálogo, sesión, logros, tiempo), src/application (comandos, consultas), src/adapters (fachada de IndexedDB, reloj, medios y SW), src/ui (componentes y vistas) y src/app (ensamblaje). El dominio permanece sin navegador; UI no escribe directamente en almacenamiento. Prohibir dependencias circulares. Comprobar importaciones al compilar.

# F02 · Datos y concurrencia

02A. Mantener entrenamiento-progress v8 y usar window.TrainingProgressStore como fachada durante la transición. Consultas mediante getHomeSnapshot, getDashboard, getRoutineState y getHistoryWindow. Guardado mediante capture. Respaldo mediante exportData, previewImport e importData. Verificar firmas y estructuras en progress-store.js en el SHA efectivo. No cambiar el esquema para datos derivables.

02B. Contrato de lectura. Sesión identificada por profileId, routineId y sessionId. Conservar label, startedAt, endedAt, expiredAt, status, completionKind, completedSeries, totalSeries, completedExercises, skippedExercises, warmupCompleted, performance y warmupPerformance. Mantener setKey, exerciseId histórico, exerciseName, setNumber, reps, load, loadUnit, loadKg, durationMs y updatedAt cuando existan. Cero y ausente son distintos. Usar valores originales para exportar. No inferir fechas de actividad a partir de edición.

02C. Un solo escritor por sesión. Cada comando incluye identidad, versión de lectura y operación. Releer dentro de la transacción y rechazar estado obsoleto antes de escribir. Serializar cambios, bloquear doble toque mientras se confirma y mostrar éxito únicamente tras commit. Duplicados de la misma serie no suman. Si dos ventanas divergen, conservar el borrador, recargar el estado confirmado y pedir revisión sin sobrescribirlo. Verificar consistencia de sesión, resumen, análisis y progreso ante aborto.

02D. Ante VersionError o versionchange cerrar referencias obsoletas y ofrecer recarga segura. Ante bloqueo identificar que otra ventana debe liberarse y ofrecer reintento. Ante cuota insuficiente mantener valores editados, indicar «Sin guardar» y ofrecer liberar recursos descargables o exportar. No borrar datos de entrenamiento. Una migración nueva exige ADR, transformaciones versionadas, pruebas de actualización y cliente de recuperación compatible.

# F04–F06 · Estado de navegación y entrenamiento

05A. Mantener ./, #routines, #progress, #profile, records.html y los cuatro HTML históricos como enlaces compatibles. Resolver primero modo de ejecución, después sesión y destino. En web pública mostrar instalación. La interfaz pública no es una frontera de seguridad. En instalada abrir el destino solicitado, con Atrás predecible. Si se elige otro día con sesión activa, ofrecer volver a ella o cerrar parcialmente con confirmación antes de iniciar otro día.

05B. Consultar una sola instantánea por navegación. Entrenar y Hoy usan la misma decisión con día, motivo y sesión reanudable. Mantener la recomendación actual como referencia. Ante lectura fallida ofrecer reintento sin presentar contadores ficticios en cero. Si hay múltiples sesiones activas incompatibles mostrar selección explícita sin fusionar.

06A. Catálogo versionado por rutina, ejercicio, identificador histórico, orden, series de aproximación y efectivas, rango, descanso, material y técnica. Comparar la extracción contra las cuatro páginas canónicas. Preservar variantes unilaterales y equivalencias históricas. Identificadores estables aunque cambie el texto. Rechazar duplicados, recursos faltantes o series sin ejercicio.

06B. Estados y eventos. Abrir → preparado. Iniciar → cardio → movilidad → aproximación si aplica → listo. Iniciar serie → en ejecución. Completar → editar datos. Confirmar → guardando. Commit → descanso o cierre si era la última. Error → edición con borrador. Terminar descanso → siguiente disponible. Mantener mínimos, pausas y omisión deliberada actuales. Cambiar de vista solo cambia presentación.

06C. Calcular tiempos desde instantes confirmados y pausas, no sumando ticks. Al volver del fondo recalcular una vez. Una máquina ocupada conserva series ya realizadas y evita elegir el ejercicio hasta liberarlo. Si todos están pendientes, ofrecer lista y cierre parcial. Nunca iniciar serie por liberar equipo. Deshacer modifica las proyecciones en la misma transacción. Reiniciar conserva la sesión previa cerrada sin fila activa residual.

06D. Al reabrir otro día local archivar la sesión anterior conforme al contrato vigente. No descartar silenciosamente una serie en edición al cruzar medianoche. Conservar su sesión de origen al confirmar y probar cambio de fecha, zona y hora estacional. Ante incertidumbre de identidad bloquear la escritura y ofrecer recuperación.

# F07–F08 · Estadísticas y derivación

07A. Separar el filtro de sesiones (7 días, 30 días o últimas 50) de las tendencias de 14 días, 12 semanas y 6 meses. Etiquetar el periodo real. Conservar reglas de validación de records.js. Comparar solo ejercicios compatibles, convertir unidades por la misma regla existente y excluir valores apartados del récord sin eliminar originales. Mantener resumen textual incluso sin gráfica.

08A. Leer todas las sesiones mediante una consulta completa o cursor paginado sin límite de 50. Desduplicar por identidad. No sumar nuevamente actividad, resúmenes ni series de aproximación. Si una migración carece de detalle, usar agregados confirmados solo para el hecho que acreditan. Si son contradictorios señalar revisión. Un cierre íntegro exige status completed, completionKind complete, totalSeries positivo, completedSeries igual a totalSeries y skippedExercises igual a cero. Un cierre parcial nunca recibe el bono de cierre.

08B. Aplicar F08 y F08.1 a enteros no negativos. Propuesta de coste fijo por prestigio de 212 160 XP. Definir rango por grupos de diez niveles desde Iniciado hasta Leyenda. Las veinte etapas físicas avanzan cada cinco niveles. Recalcular antes de mostrar cambios. Las preferencias de cosméticos equipados necesitan almacenamiento propio versionado separado de los premios derivados. Proponer tabla adicional solo si v8 no ofrece un campo compatible. Incluir cualquier nueva preferencia persistente en el contrato de restauración o declarar expresamente su alcance local.

08C. Derivar conjuntos de premios mediante el catálogo. Proyectar por perfil y versión de reglas. Actualizar solo sesiones afectadas cuando sea demostrablemente equivalente al cálculo completo. Comparar ambos resultados con historial sintético de 0, 51 y 10 000 sesiones. Reprocesar al importar sin repetir celebraciones. La animación nunca confirma una escritura.

# F09–F12 · Recuperación y distribución

09A. Exportar gymratik-backup esquema 5 y mantener lectura v3, v4 y v5. El perfil se normaliza al esquema 4 e incluye loadout cosmético opcional. Validar antes de reemplazar. Mostrar origen, conteos y efecto real de la importación. Cancelar conserva todo. Comprobar copia previa y reversión atómica ante fallo. No usar datos personales en pruebas. Un respaldo de una versión que no incluye borradores no demuestra recuperación de esos borradores.

10A. Estados del paquete. Sin permiso → autorizado → descargando → verificando → listo. Error de red o espacio → parcial → reintentar. Mantener activa la última versión completa hasta validar la siguiente. Usar manifiesto por versión y separar descarga, activación y migración. No permitir que una pestaña antigua escriba tras cambiar de versión.

10B. Consultar todas las ventanas y el estado persistido antes de ACTIVATE_UPDATE. Bloquear nuevos comandos solo durante el intercambio final y volver a verificar que no aparecieron operaciones. Si hay edición, importación, entrenamiento o cliente desconocido, aplazar. Probar también cierre de la última ventana, activación automática del navegador y arranque tras interrupción. Garantizar compatibilidad de arranque incluso si el navegador cambia de worker antes del intercambio.

11A. Mantener artefactos firmemente identificados por SHA y huellas del manifiesto. La ventana de caché anterior de 24 h no protege la base. Ensayar recuperación con un registro creado después de actualizar. Si el cliente antiguo no puede leerlo, entregar cliente correctivo compatible. Nunca restaurar automáticamente una copia vieja sobre registros recientes.

11B. Una solicitud de integración debe enlazar Fnn, contratos afectados, Tnn, cambios de activos y evidencia. No rebajar una prueba para adaptarla a una regresión. Si cambia deliberadamente el flujo, sustituir la aserción por una que demuestre el nuevo resultado y registrar la razón. Ejecutar el conjunto completo sobre el SHA final.

12A. Después del despliegue registrar por separado evidencia física y defectos. Un fallo de conservación de datos, inactividad de controles o imposibilidad de reanudar requiere contención inmediata. Una meta energética incumplida exige diagnóstico con métricas reproducibles.
