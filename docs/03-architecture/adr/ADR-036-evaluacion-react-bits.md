# ADR-036 — Evaluación de React Bits para la PWA

- **Estado:** Accepted
- **Fecha:** 2026-12-31
- **Requisitos:** NFR-USA-002, NFR-USA-003, NFR-PRF-001
- **Alcance:** revisión de biblioteca; no añade runtime ni modifica interfaz.

## Contexto

Gymratik es una PWA de HTML, CSS y JavaScript, sin React como runtime. La
interfaz debe conservar el bloqueo de zoom solicitado, la compatibilidad con
modo Lite y movimiento reducido, el uso offline y la política de animaciones
acotadas por consumo. Las páginas de React Bits describen una biblioteca de
componentes React animados que se copian al proyecto y ofrecen variantes JS o
TS con CSS o Tailwind. El repositorio publica una licencia MIT + Commons Clause.

Fuentes consultadas el 2026-12-31:

- [Introducción oficial de React Bits](https://reactbits.dev/get-started/introduction)
- [Repositorio oficial](https://github.com/DavidHDev/react-bits)
- [Licencia publicada en el repositorio](https://github.com/DavidHDev/react-bits/blob/main/LICENSE.md)

## Decisión

No integrar React, Tailwind, el CLI de React Bits ni su código copiado al bundle
de la PWA en esta revisión. Considerar sus patrones como referencia de diseño
para futuras mejoras implementadas idiomáticamente en la arquitectura actual.
Antes de copiar código de un componente, revisar su licencia y avisos
individuales: Commons Clause restringe vender, sublicenciar o redistribuir los
componentes como tales, y la interacción con el empaquetado comercial debe
resolverse para el caso concreto.

Una adaptación futura debe demostrar valor de uso, mantener semántica y teclado,
respetar `prefers-reduced-motion` y Lite, no depender de canvas/WebGL ni de
animación infinita en controles cotidianos, cargar offline y pasar el gate UX/UI.
Solo se permite agregar dependencia o cambiar de framework con una ADR que
compare el costo de paquete, compatibilidad PWA, rendimiento y mantenibilidad.

## Alternativas

- **Integrar React Bits directamente:** descartada en esta etapa porque exigiría
  introducir React en una PWA que no lo usa y agregaría instalación/mantenimiento
  al paquete offline; la utilidad de sus componentes no se ha medido en los
  flujos Gymratik.
- **Copiar componentes sin revisión de licencia:** descartada porque el repo
  declara MIT + Commons Clause y la redistribución de componentes está
  restringida.
- **Usar solo CSS/JS propio inspirado en un patrón:** aceptada para un cambio
  futuro si mejora una tarea concreta y supera accesibilidad, Lite, movimiento
  reducido y regresión visual.

## Criterios para reabrir

1. Identificar un flujo Gymratik concreto y una métrica UX antes/después.
2. Verificar la licencia del archivo/componente y sus avisos de terceros.
3. Probar teclado, foco, zoom bloqueado, Lite, movimiento reducido y offline.
4. Medir el tamaño de paquete y evitar animación continua o trabajo por frame
   cuando el estado ya se comunica con texto/color.
