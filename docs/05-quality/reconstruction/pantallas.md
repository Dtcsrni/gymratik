# Gymratik · pantallas

Propuesta de interfaz para revisión. Cada Vnn es una tarea de prioridad alta y su última instrucción define una comprobación obligatoria. Un fallo de guardado o reanudación es crítico. Indicaciones en orden visual y de lectura.

# Base común · F03

V00. Negro OLED #000000, superficies #0D141A y #15232C, texto #F4FAFC, secundario #B8C8D2, acción #62EAD4 con tinta #071510, éxito #86EFA7, aviso #FFD27A y error #FF9494. Propuesta de espaciado de 4, 8, 12, 16, 24 y 32 px. Texto principal de 16 px, etiquetas de 14, títulos móviles de 24–32 y números tabulares para el reloj. Usar fuentes locales. Verificar contraste real en cada tema y foco visible sin depender del color.

V01. Barra inferior con Hoy, Plan, Entrenar, Progreso y Perfil. Etiquetas visibles, destino activo marcado y centro destacado. Reservar margen inferior y área segura. En sesión sustituir por un único panel que indica fase y siguiente acción. En horizontal aprovechar dos columnas cuando quepan, manteniendo el orden lógico. Comprobar foco, Atrás, controles de 44 px, texto ampliado, teclado virtual y ausencia de recortes a 320 px.

V02. Botones con estados normal, pulsado, enfocado, deshabilitado con motivo, pendiente y error recuperable. Diálogos con título, cancelación, foco contenido y retorno al origen. Mensajes de guardado anunciados una vez. No anunciar cada segundo del reloj. Probar doble toque, Escape, pérdida de foco y reintento.

V03. Proponer 100 ms para respuesta táctil, 180 ms para transiciones, 300 ms para progreso y máximo 650 ms para confirmación de fase. Celebración ampliada omitible sin retrasar la acción. Animar opacidad y desplazamiento, reservar geometría y detener efectos ocultos. En Lite usar póster y reproducción solicitada. Movimiento reducido prevalece sobre efectos decorativos. Probar que la interfaz sigue operativa con animación deshabilitada.

# Entrada y navegación · F04 y F05

V04. Portada pública. Marca y mascotas, beneficio principal, Instalar, muestra de entrenamiento y explicación de datos locales. Instrucciones si no hay instalación nativa y salida tras cancelar. Probar las seis rutas históricas sin instalar y comprobar que ninguna abre el registro personal.

V05. Primera apertura instalada. Mostrar Hoy y ofrecer preparar uso offline con tamaño calculado, autorizar o posponer. El aviso no bloquea la sesión. Progreso del paquete en pantalla y en Ajustes. Probar que no hay segunda petición en paralelo ni porcentaje inventado.

V06. Hoy. Encabezado compacto, día y músculos, series realizadas y objetivo, acción Empezar o Continuar, estado semanal, motivo desplegable y resumen del plan. Relegar mascota y frase si desplazan la acción. Comprobar que el botón principal es visible a 360 × 800 y que explica el destino incluso con el nombre de rutina más largo.

V07. Plan. Cuatro filas con miniatura, día, grupos, series y estado. Expandir para anatomía, ejercicios y duración. Permitir abrir el día elegido sin cambiar la recomendación hasta que haya actividad. Verificar que plegar y volver conserva la posición.

V08. Entrenar. Resolver sin pantalla intermedia. Si hay sesión de hoy, recuperar el paso y borrador disponible. Si no, abrir la recomendación con calentamiento manual. Comprobar un toque desde las otras cuatro pestañas y error recuperable si falla la lectura.

# Entrenamiento · F06

V09. Calentamiento. Mostrar fase, tiempo mínimo, máquina, demostración actual, reloj y acción. Explicar bloqueo de movilidad y pesas. Mantener la omisión deliberada de cardio de 10 segundos y su indicador. Probar pulsación breve, cancelación, duración completa y retorno desde segundo plano.

V10. Guía. Cabecera con ejercicio n/7 y acceso a lista. Mostrar objetivo, última carga validada, técnica visual, serie y descanso. Instrucciones ampliadas bajo demanda. Panel inferior con acción principal y Máquina ocupada secundaria. Verificar que anatomía y vídeo nunca tapan el registro.

V11. Registro. Mostrar número de serie, peso con unidad, repeticiones, última referencia y Confirmar. Aclarar aproximaciones y trabajo unilateral. Ante dato ausente o atípico ofrecer revisar o confirmar conforme al contrato. Verificar que cancelar conserva valores y un fallo nunca se muestra como guardado.

V12. Descanso. Reloj dominante, siguiente ejercicio y serie, estado de guardado y acceso a lista. Mantener restricciones actuales. Probar rotación y retorno después de vencer el reloj. El estado cambia una sola vez.

V13. Lista y pendientes. Cada fila muestra realizado, pendiente, ocupado o siguiente con texto e icono. Volver al activo mediante una acción. Si no queda equipo libre, mostrar las máquinas pendientes. Probar que liberar una no confirma series ni reinicia descanso.

V14. Cierre. Mostrar primero resultado completo o parcial y confirmación de guardado, después anillo, series, duración, logros, cita y retrato acreditado. Ofrecer volver a Hoy y abrir Progreso. Separar Reiniciar de Cerrar y confirmar el efecto. Probar sin conexión, sin premios y con varios premios simultáneos.

# Progreso y perfil · F07–F09

V15. Resumen. Periodo, sesiones, series, días activos y gráfica principal. Ver comparaciones y tendencias con sus propias fechas. Probar con 0, 1 y más de 50 sesiones. Los datos aún no leídos no se muestran como cero.

V16. Ejercicios. Selección por nombre, unidad, récord válido y tendencia textual. Separar capturas en revisión con motivo. Probar alias históricos, unidades diferentes y cargas anómalas.

V17. Historial. Filtro, lista cronológica y detalle por sesión con estado, aproximaciones y series efectivas. Tras corregir, mostrar efecto en métricas y premios. Probar que Atrás recupera filtro y posición y que no se pierde una edición pendiente.

V18. Colección dentro de Progreso. Mostrar prestigio, nivel, XP restante, próxima recompensa y filtros por categoría y disponibilidad. Ficha con condición, progreso y recompensa. Cargar miniaturas visibles y conservar accesibilidad de la lista. Probar acceso a la última de las 400 entradas sin red y sin duplicados. Separar Permanentes, Hoy, Semana y Mes. Indicar fecha de renovación y distinguir «Ya conseguido» del avance actual. En descanso evitar avisos de pérdida o de urgencia. Una misión vencida vuelve a estar disponible.

V19. Mascotas. Mostrar etapa y prestigio, vista individual o pareja, vista previa de equipo y confirmación. Dar explicación para elementos bloqueados. Probar 40 representaciones, variantes de prestigio, cambio de accesorio y reversión por corrección.

V20. Perfil. Identidad opcional y preferencia de mascota, objetivo y unidades. Presentar ajustes y respaldo como destinos independientes. Comprobar validación junto al campo, descarte de cambios y persistencia al reabrir.

V21. Apariencia y energía. Elegir tema desbloqueado, vista previa y modo Lite desactivado inicialmente. Explicar qué se reduce y qué sigue activo. Probar selección sin conexión y retorno al tema base si se pierde el requisito.

V22. Datos y respaldos. Estado de almacenamiento, proteger avance, exportar archivo, importar con vista previa y confirmar reemplazo. Distinguir protección del navegador de respaldo manual. Probar cancelación, formato inválido, fallo de espacio y recuperación.

V23. Descargas y actualizaciones. Versión, disponibilidad offline, progreso real, última comprobación y reintento. Explicar por qué espera la activación. Probar actualización con dos ventanas y una operación pendiente.

V24. Compartir y créditos. Mantener vista previa, selección explícita de destino, copia de enlace y créditos de medios. Cancelar sin envío. Verificar con servicio simulado que el enlace público no incluye información del perfil ni datos de sesión.

# Entrega por pantalla

Adjuntar estado inicial, con datos, vacío y fallo cuando apliquen. Registrar ruta, fixture, capturas deterministas y resultado de teclado y tacto. Comparar V04–V24 con T04–T10 por función. Bloquear la entrega si el usuario no puede completar o cancelar la acción, si se oculta el foco o si el contenido comunica éxito antes de persistir.
