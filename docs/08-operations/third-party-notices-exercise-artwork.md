# Atribuciones de ilustraciones de ejercicios

## Peso muerto rumano en máquina Smith

- Ilustración: Bryl Lim, [Workout Guide — Smith Machine Romanian Deadlift](https://bryllim.github.io/workout-guide/exercises/smith-machine-romanian-deadlift/).
- Licencia de los tres fotogramas y la secuencia derivada: [Creative Commons Atribución-CompartirIgual 4.0 Internacional (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/).
- Las imágenes estáticas de inicio, fin y referencia usan las poses publicadas por Bryl Lim.
- La animación activa `smith-rdl-3d-v1.gif` es un render local de un modelo articulado MS-Human-700, una malla exterior de Innerscene/MakeHuman y superficies musculares Écorché retargeteadas. La animación reproduce estados `qpos` guardados de MuJoCo; no extrae movimiento del video citado ni estima fuerzas musculares.
- MS-Human-700: Apache-2.0, [repositorio original](https://github.com/LNSGroup/MS-Human-700). Malla exterior Innerscene adaptada de MakeHuman: CC0 según el manifiesto local, [ficha de la malla](https://www.innerscene.com/tools/library/3d-parts/male-base-mesh-3d-person-rigged-a-pose-380e6d89). La licencia del rig de origen no valida la anatomía retargeteada.
- Écorché: [repositorio](https://github.com/Charleeh/ecorche), CC BY-SA 4.0. Atribución indicada por el proyecto fuente: “Écorché (github.com/Charleeh/ecorche), CC BY-SA 4.0. Based on BodyParts3D, © The Database Center for Life Science, CC BY 4.0, and Z-Anatomy by Gauthier Kervyn, CC BY-SA 4.0.” Los vientres musculares se agrupan en regiones directas e indirectas para uso didáctico; las mallas no son anatomía validada ni miden activación.
- La Smith dibujada es genérica. La geometría de referencia se basa en un perfil Precor DPL0802, no en una medición de la máquina instalada ni en el modelo Life Fitness visto en las fotos.
- El SVG anterior `smith-rdl-v2.svg` se conserva como histórico. El GIF nuevo integra componentes de distintas licencias; sus atribuciones y hashes quedan registrados en `data/rutinas_autocontenidas/evidencia/dia4_media_manifest.json`. La referencia Bryl Lim no cubre el nuevo render 3D ni implica respaldo del autor.
