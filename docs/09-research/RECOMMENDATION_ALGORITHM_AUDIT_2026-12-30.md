# Auditoría del recomendador de rutina

**Requisito:** recomendación de rutina por volumen muscular reciente
**Implementación revisada:** `index.html` · `recommendedRoutineForWeek()`
**Estado:** heurística local; no es una recomendación clínica ni una medida de recuperación.

## Flujo actual verificado

1. Une historial de sesiones y snapshots vigentes; deduplica por `sessionId` y
   considera solo las cuatro rutinas canónicas.
2. Define ciclo semanal con calendario local de lunes a domingo. Una rutina
   queda completa cuando el registro no es activo/parcial y alcanza el total
   de series previsto. Una sesión parcial aporta sus series guardadas, pero no
   marca completa la rutina.
3. En una ventana móvil de siete días suma las series confirmadas por grupo
   muscular: 1 para músculos principales y 0.5 para secundarios. Contrasta el
   volumen observado con el volumen previsto de todo el ciclo y ordena las
   rutinas pendientes por cobertura de déficits.
4. En empate, prefiere menor solapamiento del mismo cálculo en 48 horas; luego
   conserva el orden de rotación. Las 48 horas son una cautela de orden, no un
   umbral fisiológico ni una barrera de entrenamiento.
5. Si faltan detalles fiables por ejercicio, no fabrica volumen: usa la
   rotación pendiente y comunica la calidad/falta de datos. Tras completar el
   ciclo de cuatro días, indica recuperación y el inicio del siguiente ciclo.
6. Una sesión activa de la fecha local tiene prioridad para continuar.

## Evidencia y límites

Pelland et al. clasificaron sets directos e indirectos y compararon métodos de
conteo fraccional semanal; su análisis de 67 estudios y 2 058 participantes
encontró mayor soporte relativo para el método fraccional, con rendimientos
decrecientes y límites de generalización ([PubMed, PMID 41343037](https://pubmed.ncbi.nlm.nih.gov/41343037/)).
Un análisis posterior por sesión también usó 0.5 para el método fraccional,
pero sus autores indican que ese peso no se derivó empíricamente y que otro
valor cambiaría los resultados ([PubMed, PMID 43155272](https://pubmed.ncbi.nlm.nih.gov/43155272/)).

Por eso el 0.5 de Gymratik es una convención orientativa aplicada al perfil de
grupos musculares de las rutinas; no es una medición de estímulo de cada
persona. La evidencia citada no valida este algoritmo para decidir qué rutina
debe realizar una persona en una fecha, no estima sueño, fatiga, dolor, RIR,
lesiones ni recuperación individual, y no justifica declarar que alguien está
recuperado. La alternativa de descansar sigue disponible.

El informe de auditoría de la rutina del 5 de diciembre cuenta series directas
prescritas para describir el plan. Ese conteo responde a una pregunta distinta
del motor de recomendación, que usa el método fraccional documentado arriba.

## QA asociado

- `tests.test_homepage` valida ventana/rotación, entradas parciales, deduplicación,
  consistencia de perfiles por ejercicio, fallback por datos incompletos y
  calidad visible.
- `scripts/e2e_ui_design_system.py` verifica la portada en seis vistas, la síntesis
  compacta a 320 px y la apertura del disclosure con clic real, incluyendo el
  motivo dinámico y el método completo.
- La recomendación sigue parcialmente validada: los datos son sintéticos; aún falta
  revisión visual/usabilidad en dispositivo y no hay validación personalizada
  de la recomendación.
