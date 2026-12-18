# ADR-026 — Verificación automática del lanzamiento servido por GitHub Pages

**Estado:** Accepted
**Fecha:** 2026-12-18

## Contexto

Que una ejecución de publicación termine correctamente solo confirma el resultado
del proceso de despliegue. El CDN puede tardar en propagar archivos o entregar un
conjunto parcial. La app ya verifica hashes en el dispositivo al instalar, pero
eso no acredita que la URL pública corresponda al commit que acaba de publicarse.

## Decisión

1. Tras finalizar con éxito el flujo de publicación de Pages en `main`, una
   verificación separada consulta el sitio público usando exclusivamente el
   contenido del `head_sha` que publicó.
2. `scripts/verify_published_pwa.py` compara `app-version.json` y el manifiesto
   completo con el commit; comprueba versión/build ID en `sw.js`, versión visible
   en `index.html` y HTTP 200 para cada ruta única del manifiesto.
3. El verificador reintenta durante un límite fijo para absorber propagación
   eventual. Si no converge, el flujo falla y conserva un diagnóstico breve.
4. Solo se otorga `contents: read`; el flujo no usa secretos, escribe el
   repositorio ni modifica datos de usuario. Las rutas deben permanecer dentro
   del origen HTTPS configurado.

## Consecuencias y riesgos

- Una respuesta obsoleta o una ruta rota queda visible como fallo de Actions,
  enlazado a la publicación y al commit que se verificó.
- Las comprobaciones HEAD demuestran disponibilidad HTTP, no igualdad de bytes
  para cada recurso. La igualdad de bytes sigue siendo verificada por hashes en
  el Service Worker del cliente; el verificador compara exactamente los bytes
  de los metadatos que identifican el inventario esperado.
- La verificación agrega solicitudes de cabecera a cada ruta precargada y tarda
  más si el host propaga la publicación lentamente.
- El evento `workflow_run` consulta información del flujo que terminó, pero el
  checkout está fijado a su `head_sha`; no se ejecuta contenido de una rama
  aportada por terceros.

## Alternativas

- Marcar el deploy exitoso como prueba de disponibilidad: descartada porque no
  comprueba lo que el usuario recibe desde la URL pública.
- Descargar y hashear cada recurso en cada deploy: descartada porque el worker
  ya comprueba la integridad de todo el inventario en cada cliente y la descarga
  completa duplicaría tráfico de forma significativa.
- Comprobación programada periódica: descartada porque no asocia con precisión
  un error a la publicación que lo causó.

## Verificación

- `TST-PWA-036` cubre coincidencia de metadatos, errores de manifiesto, rutas
  inaccesibles y rechazo de rutas externas/absolutas.
- El flujo `verify-published-pwa` valida en Pages cada publicación exitosa de
  `main`; `python scripts/validate_repository.py` valida contratos documentales.
