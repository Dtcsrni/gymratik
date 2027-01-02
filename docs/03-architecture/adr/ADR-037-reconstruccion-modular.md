# ADR-037 · Reconstrucción modular de Gymratik
Estado propuesto en rama aislada. ARQ-01, UX-01 a UX-14 y QA-01.

La primera integración usa módulos ES nativos, adaptadores de navegador y dominio puro. No se añade una dependencia de producción. La vista común se distribuye con el paquete estático y consume la misma fachada v8. Mantener las rutas y el origen evita crear un segundo almacén de usuario.

## Evidencia F01

reconstruction/tools/compare.py usa esbuild 0.28.2 y Chromium 149.0.7827.55. Cinco documentos nuevos por opción en escritorio, misma tarjeta con contador y texto de reloj, una pulsación sintética. Medidas en ms de inserción hasta detectar botón y de interacción hasta mutación. Gzip del JS mínimo.

| Variante | Bytes | Mediana apertura (mín–máx) | Interacción (mín–máx) |
|---|---:|---:|---:|
| ES nativo | 151 | 10,7 (9,9–35,8) | 0,3 (0,2–2,5) |
| Preact 11.3.0 | 5641 | 12,9 (12,4–18,3) | 0,8 (0,5–0,9) |
| React DOM 19.3.1 | 69262 | 56,7 (50,6–75) | 2,7 (1,6–2,9) |

Este microbenchmark incluye el coste de automatización y orden fijo. No mide red, aplicación completa, render final, batería ni licencia de nuevos componentes. El reloj del ejemplo es estático. React y Preact aportan composición declarativa, pero requieren integrar un compilador y resolver dependencia y licencia. Se conserva la decisión ADR-036 sobre React Bits. Revisar al medir el coste de mantener los componentes y el presupuesto final. Reversión mediante la versión previa compatible con v8 antes de cualquier cambio de esquema.

## Persistencia de apariencia y recompensas

El catálogo y el estado de desbloqueos se derivan del historial IndexedDB; no se duplican como recompensas confirmadas. El equipamiento cosmético activo se guarda en `profiles.cosmeticLoadout` dentro de IndexedDB y viaja en el respaldo. Se amplía el contrato del perfil de 3 a 4 y el respaldo de 4 a 5; se siguen aceptando respaldos v3 y v4, y perfiles v3 y v4. La normalización limita tema T001–T020, accesorio A001–A060 y mascota E001–E020. Esto no altera el esquema IndexedDB v8 ni la tabla de sesiones. Un cliente anterior puede preservar sesiones e historial, pero su normalizador no entiende el loadout; la interoperabilidad cosmética con versiones anteriores queda pendiente de un ensayo de rollback y no se declara compatible.

La UI solo permite equipar elementos desbloqueados en la proyección actual del historial. Si una corrección del historial revoca un desbloqueo, la preferencia guardada no concede el premio ni vuelve a habilitar el botón. El acceso restaurado se deriva de nuevo al recalcular la colección.

\n