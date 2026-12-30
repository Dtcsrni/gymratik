# Diseño de experiencia y flujos

## Principios

- Priorizar registro rápido bajo esfuerzo físico.
- Evitar depender de red o esperar IA.
- Mostrar el estado real: pendiente, sincronizado, estimado o confirmado.
- Permitir corrección en contexto.
- No usar color como única señal.
- Mantener objetivos y valores previos visibles.

## Navegación principal

```text
Hoy
Entrenamiento
Alimentación
Progreso
Más
```

Suplementos aparece en `Hoy` y en `Más`; no requiere una pestaña permanente inicialmente.

### Navegación móvil disponible en la PWA

La portada y el historial conservan en pantallas estrechas una barra inferior con
accesos a Hoy, Plan, Avance, Historial y Perfil. Los destinos internos usan
anclas de la portada; el historial usa su ruta local. La barra respeta las áreas
seguras del dispositivo, deja margen al final del contenido y se oculta en
horizontal cuando la altura disponible es baja. En escritorio se mantienen los
enlaces de la barra superior y las acciones contextuales de cada vista.

El destino Perfil reúne el editor personal opcional, los ajustes de pantalla y
la preferencia de descargas en bloques separados. Los ajustes de la app se
pueden usar con el editor personal cerrado y sin guardar un perfil.

## Flujo de sesión

En cada rutina, la cabecera presenta «Empezar por el calentamiento» como acceso
visible al primer control de la sesión. El enlace desplaza al seguimiento del
calentamiento y conserva el botón de inicio como confirmación de la acción.

```text
Sugerencia de llegada
 → confirmar inicio
 → cardio inicial opcional
 → rutina
 → revisión rápida
 → cardio final opcional
 → resumen
```

La pantalla de fuerza mantiene siempre accesibles:

- Ejercicio y máquina.
- Serie actual/total.
- Resultado anterior.
- Objetivo.
- Carga y repeticiones.
- RIR/RPE.
- Finalizar serie.
- Descanso.
- Sustituir/omitir.

## Flujo alimentario

El botón agregar abre métodos contextuales:

```text
Foto | Texto/voz | Código | Buscar | Repetir
```

La fotografía conduce a una bandeja de borrador:

```text
Componente | Cantidad | Método | Fuente | Incertidumbre | Editar
```

Solo `Confirmar comida` escribe la entrada definitiva.

## Captura rápida y precisa

- **Rápida:** una foto, texto opcional y revisión.
- **Precisa:** guía de ángulo, segunda vista, referencia/peso y preguntas sobre ingredientes ocultos.

## Accesibilidad

- Áreas táctiles amplias.
- Contraste verificable.
- Etiquetas para lectores de pantalla.
- Respuesta háptica configurable.
- Números editables con teclado apropiado.
- Operaciones críticas confirmables sin gestos complejos.
