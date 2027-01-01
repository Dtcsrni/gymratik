# Instrucciones del repositorio

- Mantener documentación y comunicación técnica en español neutro; conservar identificadores y comandos en inglés.
- Separar hechos verificados, inferencias, propuestas y resultados medidos.
- No afirmar compatibilidad de Amazfit Active ni precisión de IA sin evidencia reproducible.
- Todo requisito debe tener identificador, prioridad y criterio verificable.
- Todo cambio de arquitectura significativo requiere ADR.
- Toda migración de datos requiere prueba de actualización y restauración.
- La IA nunca escribe directamente datos confirmados.
- No incorporar secretos, fotografías personales, bases reales ni pesos de modelos.
- Ejecutar `python scripts/validate_repository.py` antes de proponer integración.
- Conservar compatibilidad de contratos o aumentar su versión explícitamente.
- Antes de integrar o publicar una candidata PWA estable, ejecutar `python scripts/ux_ui_release_suite.py`; no declarar el gate aprobado si se omite o vence cualquier módulo obligatorio. La suite usa Playwright fijado y Chromium emparejado, y debe incluir el módulo runtime `indexeddb-session-projection-atomicity` junto con el E2E de actualización/importación/rollback. Realme GT 6 físico se reporta como evidencia separada.
