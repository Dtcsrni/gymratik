# Evidencia de gate UX/UI — Gymratik PWA 0.31.1

- **Candidato evaluado:** `089fbb2e41cc45990da0ab46dbaeec2a82ae0c08`.
- **Candidato limpio:** sí; entradas de suite y recursos del manifiesto versionados.
- **Resultado local:** `UX_UI_RELEASE_SUITE_OK`, 13/13 módulos, 1,276.57 s de 1,800 s disponibles.
- **Entorno:** Chromium 149.0.7827.55, Playwright 1.61.0 fijado, Python 3.14 en Windows.
- **Reporte completo:** `E:\Mantenimiento-Tezkatli\scratch\Gymratik\ux-ui-release-0.31.1-140e65789aed4db191106b4119a05ecc\report.json`.
- **GitHub:** el gate anterior 0.31.0 terminó con éxito en [run #25](https://github.com/Dtcsrni/gymratik/actions/runs/53001648098); `docs-validation` #265 y `verify-published-pwa` #123 también pasaron. La versión 0.31.1 aún no se había subido al momento de esta ejecución local.

| Módulo | Resultado | Tiempo |
|---|---:|---:|
| Contratos portada, historial, contraste y zoom | OK | 2.40 s |
| Sistema visual de seis vistas | OK | 12.72 s |
| Estados y acciones de historial | OK | 2.35 s |
| Actualización y progreso del service worker | OK | 2.30 s |
| Primera visita, perfil y diálogos | OK | 4.76 s |
| Persistencia de configuración | OK | 7.51 s |
| Navegación móvil y orientación horizontal | OK | 2.79 s |
| Responsividad de rutinas | OK | 100.48 s |
| Teclado, foco, tacto y movimiento | OK | 6.93 s |
| Lite, medios y selector de discos | OK | 78.51 s |
| Funcionalidad de los cuatro días | OK | 1,033.39 s |
| IndexedDB: upgrade, importación y rollback | OK | 3.47 s |
| Offline y rutas profundas | OK | 18.48 s |

La comprobación confirma los contratos de navegador automatizado de esta
candidata. No instala la PWA en un Realme GT 6 físico ni mide consumo de batería.

Además, `python scripts/e2e_routine_activity_check.py --plate-picker-only`
emitió `E2E_PLATE_PICKER_OK` en ocho contextos (320×568 y 412×915 para cada
rutina). Confirmó objetivos táctiles de 48 px, scroll interno del catálogo,
cierre por Escape/botón y una suma mixta `45.41 kg` aplicada como `100.12 lb`.
