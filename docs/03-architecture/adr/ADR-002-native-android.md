# ADR-002 — Android nativo

- **Estado:** Accepted
- **Fecha:** 2026-12-26

## Decisión

Crear un cliente Android nativo en Kotlin y Jetpack Compose. El piloto comienza
con un módulo `:app`, paquetes separados por capas/features, `minSdk 34`, sin
WebView en flujos primarios. Se fijan AGP 9.4.1, Gradle 9.6.0, Kotlin 2.5.0,
Compose BOM 2026.12.00, Activity 1.13.0, `compileSdk/targetSdk 37` y JDK 17.
`android.builtInKotlin=false` conserva KGP 2.5.0 explícito mientras se alinea
con Kotlin incorporado por AGP; retirar ese puente exige gate de build. Las
versiones se actualizan solo mediante un cambio reproducible con sus gates.

El primer incremento porta la sesión de entrenamiento completa; la interfaz
adopta controles Android y conserva reglas y jerarquía de información PWA.
Android ejecuta offline y usa notificaciones/alarma del sistema solo en el
alcance definido por los requisitos. La referencia PWA se congela en
`docs/05-quality/android-pwa-baseline.json`.

## Justificación

El objetivo es eliminar límites de PWA y aprovechar ciclo de vida, temporización,
notificaciones y pruebas UI del sistema Android. Compose da UI nativa declarativa;
mantener un único módulo evita complejidad de módulos Gradle antes de tener
fronteras estables. La compatibilidad de versiones se prioriza sobre elegir la
versión numéricamente más alta de cada herramienta por separado.

## Consecuencia

No se prioriza portabilidad iOS. Health Connect, Zepp/Amazfit, social remoto,
nutrición, suplementos e IA continúan fuera del piloto. Requisitos, evidencia
emulada y validación en GT 6 se mantienen separados.

## Fuentes de compatibilidad

- [Compatibilidad KGP, Gradle y AGP](https://kotlinlang.org/docs/gradle-configure-project.html)
- [Versiones AGP y Gradle requeridas](https://developer.android.com/build/releases/about-agp)
- [BOM estable de Compose](https://developer.android.com/develop/ui/compose/bom)
- [AndroidX Activity](https://developer.android.com/jetpack/androidx/releases/activity)
- [Android 17/API 37](https://developer.android.com/about/versions/17)
- [Migrar a Kotlin incorporado en AGP](https://developer.android.com/build/migrate-to-built-in-kotlin)
