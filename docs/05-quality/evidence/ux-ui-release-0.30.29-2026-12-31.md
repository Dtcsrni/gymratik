# Gate UX/UI de Gymratik PWA 0.30.29

- **SHA candidato:** `629e081765dd01bc275dc19de9854118d9201122`.
- **Resultado:** `UX_UI_RELEASE_SUITE_OK`, 13/13 módulos requeridos.
- **Duración:** 1 274.27 s; presupuesto configurado: 1 800 s.
- **Navegador:** Chromium 149.0.7827.55.
- **Playwright:** 1.61.0; coincide con la versión fijada.
- **Integridad:** candidato comprometido, inputs y recursos del manifiesto
  rastreados, árbol rastreado limpio durante la corrida.
- **CI:** GitHub Actions `ux-ui-release-gate`, run 24, terminó en `success`
  para `6af580751063ebe11ad00d5cd3b3e2d75a0fa20b`. El reporte se publicó en el
  artefacto `ux-ui-release-report-6af580751063ebe11ad00d5cd3b3e2d75a0fa20b`
  (37,072 bytes, SHA-256 `30fcaa9223e549473c180c6bbb4d4b80db5a0a28fb50ba648635c8c88b97fcb4`).
  [Ver workflow](https://github.com/Dtcsrni/gymratik/actions/runs/52987757005).
- **Publicación:** `verify-published-pwa`, run 121, confirmó la versión 0.30.29
  y 223 rutas precargadas con HTTP 200.
- **Cambio visual:** el globo decorativo de Historial está oculto hasta 560 px;
  el módulo de historial comprueba 320, 390 y 1280 px. La captura móvil de
  390 px confirma que el texto del periodo queda despejado.

Pasaron contratos de portada/historial/contraste/zoom bloqueado, seis vistas,
estados y acciones del historial, progreso de actualización del Service Worker,
primera visita/perfil/diálogos, persistencia de configuración, navegación y
orientación, responsive, teclado/foco/táctil/movimiento, Lite/medios, flujo
funcional de cuatro días, upgrade/importación/rollback de IndexedDB y offline.

El resultado es de navegador automatizado en este host. No acredita instalación
ni consumo de batería medidos físicamente en un Realme GT 6. El run 24 probó el
mismo runtime del candidato; su SHA de HEAD incluye esta evidencia documental.

El JSON completo y logs quedaron en el scratch de QA de E:. Esta nota conserva
el resumen auditable del candidato sin copiar artefactos grandes al checkout.
