# Gate UX/UI de Gymratik PWA 0.30.28

- **SHA candidato:** `8781434d7bdf5fcae679950a23d0bc7c254707ff`.
- **Resultado:** `UX_UI_RELEASE_SUITE_OK`, 13/13 módulos requeridos.
- **Duración:** 1 263.25 s; presupuesto configurado: 1 800 s.
- **Navegador:** Chromium 149.0.7827.55.
- **Playwright:** 1.61.0; coincide con la versión fijada.
- **Integridad:** candidato comprometido, inputs y recursos de manifiesto
  rastreados, árbol rastreado limpio durante la corrida.
- **CI:** GitHub Actions `ux-ui-release-gate`, run 23, terminó en `success` para
  `45574b071df058464d373ab510f6dfcbb73f06e0`; el paso obligatorio y la carga del
  artefacto también pasaron. [Ver run](https://github.com/Dtcsrni/gymratik/actions/runs/52979805882).

Pasaron contratos de portada/historial/contraste/zoom, sistema visual de seis
vistas, estados/acciones del historial, actualización del Service Worker,
primera visita y perfil, persistencia de ajustes, navegación móvil/paisaje,
responsive de rutinas, teclado/foco/táctil/movimiento, Lite/medios, flujos de
los cuatro días, upgrades/importación/rollback de IndexedDB y offline/rutas
profundas.

El E2E de diseño verificó `animationIterationCount=2` para splash y aviso de
actualización detectada en modo Full. El temporizador final y el gesto sostenido
siguen infinitos mientras son funcionalmente necesarios; Lite elimina todas las
animaciones. La validación cubre el navegador automatizado en este host, no una
medición física de batería ni una instalación en el Realme GT 6.

El runner escribió el JSON completo y los logs en el scratch local de la
corrida; este documento conserva el resultado mínimo para auditoría. La corrida
informó cero errores de página, solicitudes requeridas fallidas o respuestas
requeridas inválidas en el módulo offline.
