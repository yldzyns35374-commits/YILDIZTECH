pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "turkos"

// BÖRÜ çekirdeği: saf Kotlin (Android'e bağımlı değil), JVM'de test edilir.
include(":boru-core")
project(":boru-core").projectDir = file("boru/core")

// BÖRÜ sistem servisi (V2): AIDL servisi, izin onayı, sesli komut.
include(":BoruService")
project(":BoruService").projectDir = file("services/BoruService")

// Bulut köprüsü (V3): internet izni olan tek BÖRÜ bileşeni; varsayılan kapalı, önizlemeli.
include(":BoruBulut")
project(":BoruBulut").projectDir = file("services/BoruBulut")

// Ana ekran: BoruService istemcisi.
include(":TurkosLauncher")
project(":TurkosLauncher").projectDir = file("apps/TurkosLauncher")
