# Política de desarrollo guiado por especificaciones (SDD)

**Estado:** Activa
**Alcance:** Gymratik PWA y rutinas canónicas
**Fuente de requisitos:** [SRS](../01-requirements/SRS.md)
**Estrategia de pruebas:** [TEST_STRATEGY](TEST_STRATEGY.md)

## Objetivo

Mantener una relación comprobable entre lo que se especifica, lo que se
implementa y lo que se valida. `SDD` significa *Spec-Driven Development*:
desarrollo guiado por especificaciones.

## Requisitos de la política

| ID | Prioridad | Requisito | Criterio verificable |
|---|---|---|---|
| SDD-POL-001 | P0 | Todo cambio de comportamiento debe partir de un requisito identificado en el SRS o en una especificación aprobada. | Antes de editar implementación existe ID, prioridad y criterio de aceptación reproducible; si el comportamiento no está definido, se aclara antes de elegirlo. |
| SDD-POL-002 | P0 | Cada requisito implementado debe enlazar su diseño, prueba y evidencia. | La trazabilidad permite seguir `requisito → componente/contrato → prueba → resultado`; IDs nuevos no se duplican y la matriz se actualiza con el cambio. |
| SDD-POL-003 | P0 | Las pruebas usan datos sintéticos y contextos aislados. | No se copian perfiles, sesiones, fotografías personales, credenciales ni bases de usuario a fixtures, logs o evidencias del repositorio. |
| SDD-POL-004 | P0 | No se acepta como aprobado un requisito cuya prueba falló, no corrió o quedó bloqueada por el entorno. | El reporte separa `PASS`, `FAIL`, `BLOCKED` y `NOT RUN`; una reejecución no oculta el primer fallo ni convierte un fallo intermitente en pase. |
| SDD-POL-005 | P1 | Los cambios con interfaz o comportamiento de usuario incluyen E2E según el riesgo y los contratos afectados. | El E2E navega las rutas y estados reales del navegador, verifica resultados observables y limpia su contexto; una prueba estática no se rotula E2E. |
| SDD-POL-006 | P1 | La evidencia identifica plataforma y nivel de validación. | Se distingue prueba automatizada, navegador local/sintético, despliegue público y dispositivo físico; no se infiere una capa desde otra. |
| SDD-POL-007 | P1 | Antes de integrar se ejecutan las puertas aplicables al cambio y las validaciones del repositorio. | Se registran comandos y salidas; `python scripts/validate_repository.py` debe pasar antes de proponer integración. |

## Flujo de trabajo

1. **Especificar:** asociar el cambio con IDs existentes o crear IDs nuevos;
   definir prioridad, usuario/estado, precondiciones, resultado observable,
   límites, fallos esperados, privacidad y criterios de aceptación.
2. **Trazar y diseñar:** identificar componentes, contratos y datos afectados;
   mantener compatibilidad o versionar explícitamente. Un cambio arquitectónico
   significativo requiere ADR.
3. **Probar el contrato:** añadir o ajustar primero pruebas de unidad/contrato;
   usar fixtures sintéticos. Incluir E2E cuando el comportamiento depende de
   navegación, interacción, temporizadores, recursos, persistencia o estado del
   navegador.
4. **Implementar:** hacer el cambio mínimo que satisface los criterios. La IA
   no escribe directamente progreso o perfil confirmados.
5. **Verificar:** ejecutar pruebas focalizadas, la suite aplicable, E2E y
   validadores. Revisar salida, logs y diffs; clasificar defectos del producto,
   del harness y del entorno por separado.
6. **Cerrar:** actualizar trazabilidad y evidencia con fecha, versión/commit,
   plataforma, resultados, pendientes y limitaciones. No marcar `Verified` un
   alcance mayor que el ejecutado.

## Política para E2E de la PWA

Un E2E completo de alcance activo debe cubrir, según los criterios afectados:

- Portada, navegación y rutas profundas de las cuatro rutinas.
- Los 28 ejercicios, sus controles, prescripciones, estados, imágenes y GIF;
  selector de discos kg/lb, exactitud del traspaso y datos confirmados.
- Perfil local (datos opcionales, objetivo, unidades y avisos), preferencias de
  red `ask`/`always`/`wifi`, permisos, sonido y vibración con persistencia;
  citas atribuidas, fallback, estados de mascota y movimiento reducido.
- Temporizadores, guardar/recargar/reanudar/cerrar sesión, progreso e historial;
  no duplicar ni inventar registros.
- Recursos locales, posters, inventario precache, actualización y modo offline
  cuando el harness pueda demostrar el estado `controlled` del Service Worker.
- Layout móvil en tamaños representativos, sin overflow ni controles ocultos.

La matriz concreta vive en [TEST_STRATEGY](TEST_STRATEGY.md) y [TDD-005](TDD-005-pwa-perfil-e2e.md).
Una corrida que omita offline, instalación, publicación o dispositivo debe
declararlo expresamente; no equivale a la validación completa de esas capas.

## Criterio de integración

- Ningún P0 abierto puede integrarse.
- Los P1 afectados por el cambio deben pasar en su capa requerida; una capa
  física/pública pendiente queda como limitación explícita, no como pase.
- Un P2 fallido requiere decisión y aceptación registrada antes de integrarse.
- Una prueba que no arranca por permisos, navegador o runtime es `BLOCKED`; se
  intentará un entorno autorizado y reproducible antes de cerrar la validación.
- Cambios de datos requieren prueba de actualización y restauración. Cambios en
  medios requieren decodificación, referencias locales, correspondencia visual
  y revisión de todos los estados de fallback afectados.
