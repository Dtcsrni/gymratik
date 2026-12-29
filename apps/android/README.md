# Gymratik Android

Cliente nativo Kotlin + Jetpack Compose. La primera versión está acotada al
port de funciones actuales de Gymratik-Web/PWA 0.10.1; no integra Health
Connect/Zepp, social remoto, nutrición ni IA.

## Estado del proyecto

- Documentación activa: [`SRS`](../../docs/01-requirements/SRS.md) (`FUN-AND-*`, `NFR-AND-*`).
- Fuente congelada: [`android-pwa-baseline.json`](../../docs/05-quality/android-pwa-baseline.json).
- Paridad y evidencia: [`ANDROID_MIGRATION_MATRIX.md`](../../docs/05-quality/ANDROID_MIGRATION_MATRIX.md).
- Base UI inicial: `MainActivity` + Compose. El flujo de entrenamiento aún no
  está implementado.
- Persistencia prevista: Room para rutinas/sesiones/historial y DataStore para
  preferencias; sin cuenta o servidor. No habilitar Auto Backup de entrenamiento.
- `minSdk 34`; `compileSdk/targetSdk 37` (Android 17). El piloto real será principalmente en
  Realme GT 6; API 34 y última Android estable se prueban además en emulador.

## Versiones fijadas

AGP 9.4.1, Gradle 9.6.0, Kotlin 2.5.0, Compose BOM 2026.12.00, Activity
1.13.0 y JDK 17. La matriz Kotlin/Gradle/AGP documenta compatibilidad plena
para esta combinación. `android.builtInKotlin=false` es un puente explícito
para conservar Kotlin 2.5.0 hasta que el Kotlin incorporado por AGP pueda
alinearse; su retiro requiere actualizar la configuración Compose y ejecutar
los gates.

## Bloqueo local de build

En el entorno inspeccionado no están disponibles Java/JDK, Gradle, Android SDK
ni Android Studio; por eso no se generó `gradlew` ni se ejecutaron compilación,
emulador o pruebas instrumentadas. Tras instalar/proveer JDK 17, SDK API 37 y
Gradle 9.6.0, generar/revisar el wrapper con
`gradle wrapper --gradle-version 9.6.0`; luego ejecutar
`gradlew.bat :app:assembleDebug`, pruebas de dominio/UI y la E2E visual según la
matriz. No conectar ni instalar en el GT 6 sin autorización explícita posterior.
