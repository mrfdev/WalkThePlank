rootProject.name = "WalkThePlank"

val oracleToolchain = System.getProperty("os.name").startsWith("Mac") ||
    !System.getenv("ONE_MB_BUILD_JAVA_HOME").isNullOrBlank() ||
    !System.getenv("ONE_MB_TEST_JAVA_HOME").isNullOrBlank()
if (oracleToolchain) {
    check(System.getenv("ONE_MB_ORACLE_TOOLCHAIN") == "1") {
        "Use ./gradlew so installed Oracle JDK 25/27 are resolved and validated before Gradle starts."
    }
    check(!file("gradle/gradle-daemon-jvm.properties").exists()) {
        "Daemon JVM criteria override the validated JDK; remove gradle/gradle-daemon-jvm.properties."
    }
    val buildHome = file(checkNotNull(System.getenv("ONE_MB_BUILD_JAVA_HOME"))).canonicalFile
    check(Runtime.version().feature() == 25 && System.getProperty("java.vendor") == "Oracle Corporation" &&
        file(System.getProperty("java.home")).canonicalFile == buildHome) {
        "Gradle must run on the validated Oracle JDK 25 at $buildHome; use ./gradlew."
    }
    val requiredProperties = mapOf(
        "org.gradle.java.installations.fromEnv" to "ONE_MB_BUILD_JAVA_HOME,ONE_MB_TEST_JAVA_HOME",
        "org.gradle.java.installations.paths" to "",
        "org.gradle.java.installations.auto-detect" to "false",
        "org.gradle.java.installations.auto-download" to "false",
    )
    for ((key, expected) in requiredProperties) {
        check(System.getProperty(key) == expected) {
            "Conflicting $key; use ./gradlew without toolchain property overrides."
        }
    }
}
