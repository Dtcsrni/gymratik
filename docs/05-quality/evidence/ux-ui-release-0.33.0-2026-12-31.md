# Gate UX/UI de release — Gymratik PWA 0.33.0

- **Candidato comprobado:** SHA `0093c144b14d4bebd672ee7a9f726bacf424cca5`.
- **Resultado local:** `UX_UI_RELEASE_SUITE_OK`; 14/14 módulos obligatorios en 1 302.15 s de 1 800 s.
- **Entorno:** Chromium 149.0.7827.55; Playwright 1.61.0 fijado; árbol rastreado limpio; recursos del manifiesto rastreados.
- **Cobertura:** contratos de portada/historial/contraste/zoom; seis vistas; historial; avisos de actualización; primera visita, perfil y ajustes; navegación móvil; cuatro rutinas, teclado, foco, táctil, Lite, medios y movimiento; proyecciones atómicas IndexedDB; upgrade, importación, rollback y recuperación entre pestañas; rutas profundas offline.
- **Flujo funcional:** `E2E_ROUTINES_OK` en 4 días, 28 ejercicios y 90 series efectivas (23+23+22+22); validó feedback, cierre, historial y persistencia. El módulo de persistencia ejecutó 37 pruebas.
- **Reproducibilidad:** `& 'D:\Mantenimiento-Tezkatli\Invoke-ProjectScratch.ps1' -Project Gymratik -Executable python -Arguments @('scripts/ux_ui_release_suite.py','--output-dir','E:\Mantenimiento-Tezkatli\scratch\Gymratik\ux-ui-release-0.33.0-14mod-0093c14','--budget-seconds','1800') -Workload HighIO -ExpectedGiB 2`.
- **Corrección QA:** el E2E funcional avanza horas simuladas para saltar descansos. Iniciar el reloj falso a las 12:00 local evita que una sesión sintética larga cruce medianoche y sea expirada correctamente por la regla diaria; la suite espera persistencia estable antes de verificar cada serie.
- **Reporte por módulo:** `E:\Mantenimiento-Tezkatli\scratch\Gymratik\ux-ui-release-0.33.0-14mod-0093c14\report.json`.
- **CI:** gate del push en ejecución en el [run #32](https://github.com/Dtcsrni/gymratik/actions/runs/53088989632) al archivar esta evidencia. `docs-validation` y `verify-published-pwa` terminaron correctamente.
- **Límites:** Chromium automatizado no equivale a instalar la PWA en un Realme GT 6. El zoom y el consumo físico de batería siguen sin validar en ese teléfono.
