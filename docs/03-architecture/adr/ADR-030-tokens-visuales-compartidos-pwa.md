# ADR-030 — Tokens visuales compartidos para la PWA

- **Estado:** Accepted
- **Fecha:** 2026-12-30
- **Requisitos:** NFR-USA-002, NFR-USA-003, NFR-PRF-001
- **Pruebas:** TST-PWA-026, TST-PWA-040

## Contexto

La portada, el historial y las cuatro rutinas acumulaban paletas raíz
independientes. Eso permitía diferencias en acentos, estados, foco y superficies
OLED, y hacía que un ajuste visual requiriera editar varias hojas de estilo.
`display-mode.css` ya controla las superficies base y la preferencia Lite.

## Decisión

1. `ui-system.css` es la fuente canónica de tokens para lienzo, superficies,
   texto, líneas, acentos, estados, grupos musculares, radios, duración de
   movimiento y sombras. Los nombres históricos (`--bg`, `--panel`, `--mint`,
   `--liquid-*`) quedan como aliases por compatibilidad con reglas existentes.
2. Portada, historial y rutinas importan la hoja compartida una vez, después de
   `display-mode.css` y de sus estilos locales. Las variables de superficie
   apuntan a los tokens OLED de `display-mode.css`, por lo que Lite los oscurece
   sin duplicar la paleta ni modificar datos de entrenamiento.
3. Estados y grupos conservan indicadores textuales/semánticos y no dependen
   solo del tono. Los tokens de texto, estado y foco se validan con contraste
   WCAG AA de al menos 4.5:1 sobre las dos superficies OLED.
4. Los alias existentes se migran gradualmente; una hoja local no introduce
   otra definición cromática para esos alias.

## Consecuencias

- Un cambio de identidad visual se propaga con menos divergencia entre las seis
  vistas, y las hojas actuales mantienen compatibilidad mientras migran.
- La fuente compartida agrega un punto de dependencia estática para la PWA; el
  generador de recursos offline y la prueba de rutas deben incluirla.
- `color-mix()` se usa para estados derivados; los colores base siguen siendo
  explícitos y comprobables.
- Los colores negro y de superficie reducen la emisión de píxeles iluminados
  en OLED, pero no prueban una reducción de energía total del dispositivo.

## Alternativas

- Mantener paletas duplicadas por página: descartado por la deriva ya observada.
- Reescribir todas las reglas consumidoras en esta entrega: descartado porque
  ampliaría innecesariamente la superficie de regresión; los aliases permiten
  una migración gradual.
- Persistir temas de color en IndexedDB: descartado; son preferencias de
  presentación y no pertenecen a la base de datos de entrenamiento.

## Criterios de aceptación

- Las seis vistas cargan una única `ui-system.css` después de las hojas de
  presentación locales y de `display-mode.css`.
- Todos los aliases de color/superficie apuntan a tokens `--gk-*` y la prueba
  estática confirma sus valores y contraste.
- Chromium computa el mismo lienzo/superficies/acento en cada vista; al activar
  Lite, la superficie cambia a sus tonos Lite y el lienzo sigue negro.
- El estado inicial de la preferencia continúa siendo `full`; las rutinas,
  persistencia y restauración de progreso no cambian.

## Evidencia y pendientes

- La validación automatizada y E2E sintética se ejecutan con TST-PWA-040.
- El contraste percibido, brillo del panel y consumo real requieren revisión en
  Realme GT 6 u OLED equivalente; no se infieren del navegador de escritorio.
