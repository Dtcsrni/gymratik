# Gymratik · plan

Gymratik debe facilitar que quien entrena sepa qué sigue, registre sus series y entienda su avance incluso sin conexión. La referencia es la PWA 0.33.0 en móviles como el Realme GT 6.

# Plan maestro para implementación

El desarrollo paralelo abarca F01–F11. La validación física F12 se reporta después. Cada fase se entrega con su prueba T correspondiente y un registro de continuidad para que otro modelo pueda retomar el trabajo sin el chat. Los diseños técnicos y las cifras propuestas siguen sujetos a revisión.

[Especificación de ejecución por fases](https://chatgpt.com/space/page_f666d4054b2c8191872cd171b695e12c)

[Matriz de aceptación y recuperación](https://chatgpt.com/space/page_e4d6f398092081918defe3445f1d5321)

[Gymratik · Contratos técnicos y tareas para GPT‑6 Luna](https://chatgpt.com/space/page_eec5ce2d11e8819193cb538533113325)

[Gymratik · Pantallas, componentes y pruebas de interacción](https://chatgpt.com/space/page_a530fc6fe9a88191a81adb06a5c56cd6)

[Gymratik · Catálogo propuesto de 400 entradas](https://chatgpt.com/space/page_f024e3ec6b60819180c1d932dac0be5f)

**Orden de ejecución propuesto.** F01 decide la tecnología con evidencia. F02 y F03 establecen datos y componentes. F04–F09 cubren entrada, entrenamiento, progreso, catálogo y perfil. F10–F11 integran el paquete y prueban la transición. F12 recoge mediciones físicas posteriores. Las reglas detalladas de los anexos se someten a aprobación.

**UX-14 · Prioridad alta.** Combinar misiones permanentes y temporales diarias, semanales y mensuales recurrentes sin penalizaciones. Los premios obtenidos se mantienen al vencer el plazo. Propuesta para el catálogo inicial de 100 misiones: 91 permanentes y 9 temporales, tres por frecuencia. Una corrección del historial solo retira el premio si ya no existe ningún periodo válido.

# Alcance

- Reorganizar Hoy, Plan, Avance, Historial, Perfil, ajustes, instalación y actualizaciones.

- Rediseñar las cuatro rutinas desde el calentamiento hasta el cierre, incluidos descansos, máquinas ocupadas, reanudación y citas con retratos.

- Conservar la identidad oscura OLED, el zoom bloqueado y el modo Lite opcional desactivado por defecto. Mejorar controles, indicadores, legibilidad y animaciones.

- Proteger el progreso en IndexedDB, los respaldos y todos los medios locales sin conexión.

- Planificar cambios reversibles con pruebas de interfaz, actualización y recuperación. La batería y el uso físico en GT 6 siguen pendientes de medición.

# Entrenamiento guiado híbrido

**UX-01 · Prioridad alta.** Al continuar, se abre la guía con el ejercicio activo, el temporizador y el registro de series. La lista completa permite cambiar de ejercicio si la máquina está ocupada. Al alternar entre vistas deben conservarse las series confirmadas, los pendientes y el tiempo de descanso.

# Navegación principal

**UX-02 · Prioridad alta.** La PWA instalada tendrá cinco destinos en la barra inferior. Hoy muestra la recomendación y la semana. Plan reúne las cuatro rutinas. Entrenar ocupa el centro y permite iniciar o retomar la sesión. Progreso reúne estadísticas, récords e historial. Perfil contiene los ajustes y respaldos. Durante el entrenamiento, los controles de sesión sustituyen la barra.

**UX-03 · Prioridad alta.** Si hay una sesión reanudable de hoy, Entrenar vuelve a la guía en el punto guardado. En caso contrario, un toque abre la rutina recomendada en Hoy, sin selector ni pantalla de preparación intermedia. Plan permite elegir otro día.

**UX-04 · Prioridad alta.** En una pestaña del navegador, Gymratik presenta la aplicación y guía su instalación. Incluso al abrir enlaces directos a rutinas, historial o perfil, la experiencia de entrenamiento y los datos personales quedan reservados a la PWA instalada.

**UX-05 · Prioridad alta.** Tras recibir permiso, Gymratik descargará todos los medios en segundo plano mientras se usa la aplicación. Mostrará el progreso y permitirá reintentar si se interrumpe. Solo indicará «Disponible sin conexión» tras comprobar el paquete completo.

# Identidad visual y recompensas

**UX-06 · Prioridad alta.** Combinar una estética deportiva premium con celebraciones al cumplir objetivos. Durante la serie deben destacar la carga, las repeticiones y el tiempo. Al alcanzar un hito, las mascotas y los indicadores pueden ganar protagonismo sin tapar controles. En Lite y con movimiento reducido, el logro debe entenderse también con texto e iconos estáticos.

**UX-07 · Prioridad alta.** Conservar entre entrenamientos puntos acumulados, nivel global, insignias de constancia y récords personales validados. Distinguir el avance de la sesión del acumulado en Progreso. Cada recompensa debe explicar cómo se obtuvo. Al corregir el historial, recalcular todo, incluidos rangos, misiones, trofeos, evolución de mascotas y accesorios. Retirar cualquier recompensa que deje de cumplir sus condiciones.

**UX-10 · Prioridad alta.** Cada ciclo tiene 100 niveles y se pueden completar ciclos de prestigio sin límite. Al ascender se mantienen los XP históricos y los premios acreditados. Una corrección del historial recalcula también el prestigio. El primer prestigio tendrá una duración de referencia de 24 meses, equivalente a 104 semanas de cuatro sesiones completas a 2 040 XP por semana, sin bonos. Se alcanza por 212 160 XP acumulados, incluido el historial acreditado.

**UX-11 · Prioridad alta.** Cada misión desbloquea directamente un premio específico, sin monedas ni XP adicional. Mostrar el requisito, el avance y el premio. El historial válido determina qué premios se conservan.

**UX-12 · Prioridad alta.** El catálogo inicial incluye 200 insignias, 100 misiones, 60 accesorios, 20 evoluciones de mascota y 20 temas visuales. Son 400 entradas distintas. Las misiones enlazan premios del catálogo. Los recursos deben funcionar sin red y tener una presentación compatible con Lite.

**UX-13 · Prioridad alta.** Las mascotas mantienen su identidad y evolucionan en musculatura, postura, expresiones, animaciones, atuendos y accesorios. La evolución representa el progreso en Gymratik. Ambas comparten los mismos 20 hitos y avanzan al mismo ritmo. Cada hito tiene una representación individual por mascota, para un total de 40 representaciones y 20 entradas dentro del catálogo de 400. Al obtener cada prestigio, ambas mascotas vuelven a la etapa 1 con una variante exclusiva de ese ciclo. Conservan la XP histórica y los premios aún válidos. Una corrección que revierta el prestigio restaura la etapa y la variante correspondientes al total corregido.

**Propuesta de diseño.** Ofrecer retos opcionales del plan, colecciones y accesorios para mascotas. Reconocer sesiones parciales y descansos previstos. Evitar premios por exceder series, subir peso sin criterio o acortar descansos.

**Propuesta de integridad.** Calcular recompensas desde sesiones confirmadas. Reabrir o restaurar dos veces el mismo respaldo debe producir los mismos totales. Corregir una serie debe actualizar los logros afectados. Revisar el Día 1, cuya fórmula permite 515 XP frente a 460 declarados como máximo.

**UX-08 · Prioridad alta.** Reconocer retroactivamente toda la trayectoria disponible en el dispositivo o restaurada desde un respaldo, incluidas sesiones anteriores a las 50 más recientes. Calcular XP, niveles, récords e insignias solo cuando los registros los acrediten. Una serie confirmada sin peso puede contar como actividad, pero no acredita un récord de carga.

**UX-09 · Prioridad alta.** El modo Completo, activo por defecto, prioriza la máxima calidad visual en las animaciones, mascotas, gráficas y celebraciones. Lite se activa manualmente y concentra las restricciones de consumo. Ambos mantienen fondos negros OLED, accesibilidad de movimiento reducido, temporizadores, registro y recompensas.

**Verificación propuesta.** Comparar con la versión 0.33.0 el tiempo para retomar y registrar una serie, la fluidez y el consumo en una sesión equivalente con brillo fijo. Separar las pruebas de navegador de la medición física en Realme GT 6.

# Reconstrucción completa de la PWA

**ARQ-01 · Prioridad alta.** Reconstruir la aplicación desde sus fundamentos. Conservar los flujos acordados, los datos locales y los recursos offline. Evaluar tecnologías antes de elegir dependencias y documentar la decisión en un ADR.

**ARQ-02 · Prioridad crítica.** Desarrollar en paralelo con datos sintéticos y mantener operativa la versión estable hasta superar las pruebas obligatorias. Entregar la reconstrucción como actualización integral de la instalación existente, con respaldo previo y migración automática reversible. Conservar el origen y la identidad de instalación. La base de partida es IndexedDB entrenamiento-progress v8.

**ARQ-03 · Prioridad crítica.** Tras la descarga autorizada y verificada, activar la actualización automáticamente en cuanto sea seguro, sin esperar otra apertura. Si alguna ventana mantiene un entrenamiento activo o cambios sin guardar, aplazar y reevaluar al terminar. Probar con dos ventanas que la actualización espera al último guardado y se activa sin perder datos.

# Criterios de publicación

**QA-01 · Prioridad crítica.** Antes de publicar, la candidata exacta debe superar la validación del repositorio y todas las comprobaciones automatizadas obligatorias en local y en integración continua. Cubrir flujos de entrenamiento, regresión visual, accesibilidad, rendimiento, seguridad, persistencia, restauración, reversión y uso sin red. Un módulo obligatorio omitido, vencido o fallido impide declarar estable la versión. Registrar versión, SHA, navegador y resultados.

**QA-02 · Prioridad alta.** La validación física en Realme GT 6 podrá realizarse después de publicar. Hasta entonces figurarán pendientes la actualización instalada, la fluidez y el consumo reales. Comparar Completo y Lite con el mismo recorrido, duración y brillo.

**Metas propuestas para medir.** Abrir o reanudar en un toque, respuesta visual en 100 ms o menos, 60 FPS sostenidos en Completo y reducción del consumo del 30 % en Lite respecto a Completo. Los valores de rendimiento son objetivos por contrastar, sin carácter bloqueante hasta acordar presupuesto y método.
