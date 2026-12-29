# ADR-003 — Local-first y Room

- **Estado:** Accepted
- **Fecha:** 2026-11-17

## Decisión

Room será la fuente local operativa de rutinas, sesiones e historial. DataStore
se reserva para preferencias pequeñas. No hay servidor, cuenta o sincronización
remota en el piloto. La app no habilita Android Auto Backup para la base de
entrenamiento. Se importa con vista previa el esquema Gymratik-Web v3; se
fusionan registros nuevos y se muestran conflictos sin sobrescribir cambios
Android. Exportaciones Android usan archivo cifrado con frase de paso conservada
por la persona.

## Consecuencias

- La aplicación funciona con conectividad inestable.
- Actualizaciones Room y formato de respaldo requieren pruebas de migración y restauración.
- La confirmación de una serie es local, durable e idempotente antes de mostrar éxito.
- Los datos importados y archivos se validan antes de cualquier mutación.
- La PWA no se modifica ni se elimina al importar/exportar Android.
- Tezkatli/IA no escribe registros confirmados directamente; no forma parte del piloto.
