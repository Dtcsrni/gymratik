# ADR-027 — Preferencia de pantalla OLED y modo Lite de la PWA

- **Estado:** Accepted
- **Fecha:** 2026-12-29
- **Requisitos:** FUN-PRO-023, NFR-PRF-001, NFR-PRF-003
- **Pruebas:** TST-PRO-023, TST-PERF-001, TST-PERF-003

## Contexto

La interfaz debe reducir áreas luminosas en paneles OLED sin quitar la presentación
completa. Además, se solicita una alternativa manual que reduzca el trabajo de
animación y composición gráfica, conservando el registro de una sesión activa.
La PWA no debe acoplar una preferencia de presentación al perfil ni al esquema de
respaldo de entrenamiento.

## Decisión

1. Todas las vistas activas usan fondo negro y superficies oscuras en modo
   completo. La capa CSS `display-mode.css` centraliza tokens y superficies.
2. `display-preferences.js` centraliza la lectura/escritura de
   `gymratik-display-mode-v1`, aplica `data-power-mode` en `<html>` y emite
   `gymratik:display-mode-change` para sincronizar observadores de medios y UI.
3. `full` es el valor predeterminado. `lite` requiere activación manual desde
   ajustes; deshabilita CSS decorativo (animación, transición, sombra y blur) y
   hace que la lógica de movimiento use póster estático en medios animados.
4. Los temporizadores y la persistencia de entrenamiento mantienen su contrato.
   La preferencia queda fuera de `progress-store.js`, IndexedDB, snapshots y
   `gymratik-backup`.
5. El generador compartido de rutinas conserva el script en `<head>`, el color
   de tema negro y las hojas compartidas después de los estilos en línea.
6. En modo completo, los pulsos de HUD, foco, descanso, progreso y máquina
   ocupada se ejecutan una vez por cambio de estado y duran como máximo 650 ms.
   El texto, color y estado permanecen visibles. Los ciclos decorativos de las
   vistas principales terminan tras un máximo de dos iteraciones; se conservan
   señales repetidas solo durante una cuenta regresiva final o un gesto
   sostenido. Lite y `prefers-reduced-motion` apagan toda animación decorativa.

## Consecuencias

- El cambio visual de Lite se aplica sin migración ni cambio del esquema de
  progreso; navegadores que deniegan `localStorage` aplican el modo solo en la
  pestaña actual y anuncian esa limitación.
- El modo Lite no puede fijar brillo, frecuencia de refresco, ahorro del SO o
  estado térmico. El impacto de batería se debe medir en dispositivos físicos.
- Las preferencias y estilos compartidos agregan dos recursos al inventario
  offline; su tamaño y presupuesto se verifican con el generador.

## Alternativas

- Guardar el modo en el perfil: descartado porque mezclaría presentación con
  datos personales y lo incluiría en el respaldo de entrenamiento.
- Detectar batería y activar Lite automáticamente: descartado porque la persona
  pidió una opción explícita desactivada por defecto y la detección puede no
  estar disponible en todos los navegadores.
- Reemplazar las rutinas por una app nativa para controlar refresco o brillo:
  fuera del alcance de esta mejora y no necesario para quitar trabajo gráfico
  dentro de la PWA.

## Verificación

- `TST-PRO-023` cubre modo inicial, persistencia local, sincronización entre
  pestañas, alcance visual y preservación de controles/datos.
- `TST-PERF-001` mantiene medición física separada de la validación estática;
  ninguna cifra de ahorro se infiere del tema oscuro o de CSS.
- `TST-PERF-003` verifica en las cuatro rutinas el límite de una iteración para
  los indicadores de estado; `scripts/e2e_ui_design_system.py` verifica seis
  vistas y limita el movimiento ambiental a dos ciclos, preservando el feedback
  repetido de cuenta regresiva y gesto sostenido. Chromium comprueba
  Lite/movimiento reducido. Esto no demuestra una reducción cuantificada de
  batería física.
