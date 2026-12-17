// TÜRKOS Launcher — bağımsız Gradle derlemesi (geliştirme ve test için).
// Aynı kaynaklar AOSP içinde Android.bp ile de derlenir; bu yüzden androidx gibi
// platform dışı bağımlılık KULLANILMAZ.
plugins {
    id("com.android.application") version "8.9.1"
    id("org.jetbrains.kotlin.android") version "2.1.20"
}

android {
    namespace = "tech.yildiz.turkos.launcher"
    compileSdk = 35

    defaultConfig {
        applicationId = "tech.yildiz.turkos.launcher"
        minSdk = 29
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
    }

    sourceSets["main"].apply {
        manifest.srcFile("src/main/AndroidManifest.xml")
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    lint { abortOnError = true }
}

dependencies {
    testImplementation("junit:junit:4.13.2")
}
