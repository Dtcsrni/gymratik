# Evidencia de gate UX/UI — Gymratik PWA 0.31.0

- **Candidato evaluado:** `a08230058940040e49cd718fcc255e879e54533a`.
- **Candidato limpio:** sí; todas las entradas del suite y los recursos del manifiesto estaban versionados.
- **Resultado local:** `UX_UI_RELEASE_SUITE_OK`, 13/13 módulos, 1,277.41 s de 1,800 s disponibles.
- **Entorno:** Chromium 149.0.7827.55, Playwright 1.61.0 (versión fijada), Python 3.14 en Windows.
- **Reporte y logs completos:** `E:\Mantenimiento-Tezkatli\scratch\Gymratik\ux-ui-release-77670efe87ba4794a07627853b89761b\report.json`.
- **CI:** run [ux-ui-release-gate #25](https://github.com/Dtcsrni/gymratik/actions/runs/53001648098) estaba ejecutando la suite al redactarse esta ficha. `docs-validation #265` y `verify-published-pwa #123` ya finalizaron correctamente.

## Módulos obligatorios

| Módulo | Resultado | Tiempo |
|---|---:|---:|
| Contratos portada, historial, contraste y zoom bloqueado | OK | 2.38 s |
| Sistema visual de seis vistas | OK | 12.85 s |
| Historial, estados, acciones, teclado y táctil | OK | 2.41 s |
| Actualización de service worker y progreso | OK | 2.30 s |
| Primera visita, perfil y diálogos | OK | 4.73 s |
| Persistencia de ajustes del perfil | OK | 7.47 s |
| Navegación móvil y orientación horizontal | OK | 2.75 s |
| Diseño responsivo de rutinas | OK | 100.52 s |
| Foco, tacto, feedback y movimiento reducido | OK | 7.70 s |
| Lite y recursos multimedia | OK | 79.69 s |
| Flujos funcionales de los cuatro días | OK | 1,032.25 s |
| Upgrade, importación y rollback de IndexedDB | OK | 3.56 s |
| Paquete offline y rutas profundas | OK | 18.31 s |

## Alcance y límites

La suite comprobó el candidato con navegador automatizado, incluyendo zoom,
cuatro rutinas, estados Full/Lite, persistencia e importación. No equivale a
instalar/actualizar la PWA en un Realme GT 6 físico ni a medir consumo de
batería. El job remoto sigue siendo una comprobación separada y no se marca
aprobado hasta que GitHub Actions publique su conclusión.
