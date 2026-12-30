# Auditoría de batería y optimización visual de Gymratik PWA

- **Fecha de revisión:** 2026-12-29
- **Alcance:** portada, rutinas canónicas, historial, recursos offline y modo de pantalla.
- **Estado:** auditoría estática; no se midió consumo en un teléfono físico.

## Hallazgos verificados

| Área | Estado del código | Implicación |
|---|---|---|
| Paleta OLED | Fondo negro y superficies de baja luminancia se aplican en modo completo; la preferencia Lite no controla la paleta. En rutinas, `display-mode.css` se carga después de los estilos embebidos para conservar la cascada final. No se instrumentó el primer pintado antes de esa hoja. | Reduce áreas claras en pantallas OLED una vez aplicada la hoja compartida; queda por verificar una posible diferencia transitoria durante la carga. El efecto depende del panel y del brillo configurado. |
| Movimiento de rutinas | El código pausa GIF fuera de pantalla, con pestaña oculta o con `prefers-reduced-motion`; cambia al póster cuando corresponde. Lite añade una condición explícita y permite restaurar la animación al salir. | Reduce decodificación y dibujo mientras la animación se omite. El GIF todavía puede estar dentro de la caché offline. |
| Temporizadores | Hay un único intervalo de un segundo por rutina y solo mientras existe trabajo temporal activo y la página está visible; no se hace escritura al DOM si el valor no cambió. | Preserva la actualización que requiere una sesión y evita refresco periódico ocioso. |
| Espera de paquete offline | Durante el arranque incompleto, la portada intenta de nuevo cada 30 s mientras vuelve la red y también escucha `online`. | En espera prolongada, el intervalo produce despertares periódicos; podría migrar a reintento escalonado y eventos con cierre explícito. |
| Paquete offline | El manifiesto generado contiene 220 recursos y suma 57 948 702 bytes. El presupuesto del SRS es 42 000 000 bytes: excede el límite por 15 948 702 bytes. | Principal oportunidad de transferencia/almacenamiento inicial; el tamaño del paquete no demuestra consumo sostenido de batería. |
| Medios pesados | Los 39 GIF suman 23 755 000 bytes y los 56 WebP 21 010 874 bytes. Dos GIF del Día 2 pesan 7 123 900 y 4 339 552 bytes. | Conviene priorizar inventario, formatos y política de medios sin perder el entrenamiento offline. La caché completa descarga recursos aunque Lite no los reproduzca. |
| Preferencia de energía | `gymratik-display-mode-v1` se guarda localmente, separado de perfil e historial; Lite está apagado por defecto. | No añade migración, exportación ni escritura a datos de entrenamiento. |

## Evaluación para Realme GT 6 y equipos similares

Las fichas oficiales regionales no son idénticas. La ficha de realme MEA declara
panel de 6,78 pulgadas, hasta 120 Hz y batería típica de 5500 mAh; la página
oficial china identifica panel AMOLED, hasta 120 Hz y batería típica de 5800
mAh. Registrar la región/SKU del teléfono evita mezclar configuraciones en una
comparación. La ficha MEA no etiqueta explícitamente la tecnología de panel.

Android documenta que el tema oscuro puede reducir el uso de energía según la
tecnología de pantalla. Esto justifica la paleta OLED oscura como base, pero no
permite asignar un porcentaje de ahorro a Gymratik sin medir el teléfono y el
escenario concretos.

Fuentes oficiales: [especificaciones realme GT 6 MEA](https://www.realme.com/mea-en/realme-gt-6/specs),
[especificaciones realme GT 6 China](https://www.realme.com/cn/realme-gt-6/specs),
[tema oscuro y consumo en Android](https://developer.android.com/develop/ui/views/theming/darktheme).

## Opciones priorizadas

1. **Medir Full frente a Lite en el teléfono objetivo.** Mantener iguales brillo,
   frecuencia configurada, red, temperatura inicial, estado de carga, tiempo en
   primer plano y acciones. Comparar una vista ociosa y una rutina con
   temporizador activo. Registrar versión Android, Chrome, región/SKU y
   repeticiones. Recoger CPU/cuadros cuando la herramienta del dispositivo lo
   permita y delta de batería del dispositivo; informar la atribución limitada
   del consumo del proceso del navegador.
2. **Reducir los medios que no sean necesarios para la primera carga.** Separar
   recursos esenciales de medios opcionales, medir los archivos mayores y
   conservar una ruta de entrenamiento completa sin red. Antes de cambiar la
   política de caché offline, definir qué debe estar disponible desde una
   instalación nueva y repetir prueba de actualización/restauración offline.
3. **Optimizar los GIF de mayor tamaño y su fallback.** Evaluar WebP animado o
   una secuencia de pósteres para candidatos concretos, comparando peso, fluidez,
   nitidez y reproducción del ejercicio. No reemplazar los originales de forma
   masiva ni inferir equivalencia visual sin revisión.
4. **Revisar el reintento de descarga del arranque.** Un backoff (espera que
   aumenta tras cada fallo) limitado y cancelado al ocultarse o al completarse
   podría reducir despertares. Mantener el evento `online`, evitar tareas
   duplicadas y conservar la recuperación del paquete offline; medir antes de
   cambiar.
5. **Mantener el refresco por demanda.** Las rutinas ya evitan intervalos ociosos;
   preservar esa regla y comprobar CPU con sesión activa y después de cerrar o
   abandonar. El historial ya vuelve a leer al mostrarse/activarse, sin bucle de
   refresco propio.
6. **Dejar brillo, frecuencia y ahorro del sistema en manos de Android.** La
   PWA no cambia esos ajustes. Para comparar, fijarlos desde el sistema y probar
   el mismo perfil de refresco en ambos modos; repetir por separado a 60 y 120 Hz
   si el dispositivo permite seleccionarlos.

## Procedimiento físico pendiente

1. Instalar una versión idéntica del paquete completo y esperar a que termine la
   caché offline antes de cada prueba. Desconectar la red durante las corridas
   de interfaz para excluir descargas variables.
2. Desactivar brillo adaptativo y fijar el mismo nivel de brillo y refresco. No
   cargar el teléfono durante la medición; empezar con temperatura y carga
   similares. Dejar igualados sonido, vibración y ahorro del sistema.
3. Ejecutar cinco corridas de 20 minutos por modo en orden alternado: portada
   visible sin interacción y rutina con temporizador activo. Usar el mismo día,
   la misma ruta y la misma secuencia de acciones.
4. Registrar consumo/porcentaje, temperatura, uso de CPU, cuadros perdidos,
   tiempo con animación visible y cualquier actividad de red. Incluir la
   incertidumbre del indicador de batería y no atribuir automáticamente todo el
   consumo al contenido web.
5. Aceptar solo una conclusión reproducible. Hasta ejecutar este protocolo, el
   ahorro físico de Full OLED o Lite permanece **sin medir**.
6. En rutinas, inspeccionar la primera pintura con red limitada. La hoja OLED/Lite
   se coloca al final para prevalecer sobre estilos embebidos; moverla al `<head>`
   sin probar la cascada podría restaurar fondos y efectos anteriores.

## Próximos cambios sujetos a evidencia

- El presupuesto actual de recursos requiere un plan específico de medios y
  offline antes de comprimir o quitar recursos. Mantener ese trabajo separado
  de esta preferencia visual.
- Si la medición muestra costo de animación, priorizar póster estático en vistas
  que no requieren mostrar movimiento; conservar la reproducción a demanda en
  el modo completo.
- Si el arranque en espera aporta costo medible, cambiar el intervalo por una
  política de reintento con límites, registrar el comportamiento y ampliar las
  pruebas de offline.
- La pantalla Lite conserva funciones, temporizadores y escritura local; no
  reduce el tamaño de descarga/cache ni fija los ajustes del sistema.
