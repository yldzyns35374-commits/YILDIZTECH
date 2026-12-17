pluginManagement {
    repositories {
        google()
        // Maven Central aynaları (repo.maven.apache.org istek sınırına takılırsa)
        maven("https://maven-central.storage-download.googleapis.com/maven2/")
        maven("https://repo1.maven.org/maven2/")
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        // Maven Central aynaları (repo.maven.apache.org istek sınırına takılırsa)
        maven("https://maven-central.storage-download.googleapis.com/maven2/")
        maven("https://repo1.maven.org/maven2/")
        mavenCentral()
    }
}
rootProject.name = "BoruAndroid"
include(":app")
include(":video")
