plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "tech.yildiz.turkos.boru.servis"
    compileSdk = 35

    defaultConfig {
        applicationId = "tech.yildiz.turkos.boru"
        minSdk = 29
        targetSdk = 35
        versionCode = 1
        versionName = "0.2.0"
    }

    buildFeatures { aidl = true }
    sourceSets["main"].aidl.srcDir("../../boru/protocol/aidl")

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
    lint { abortOnError = true }
    // Robolectric: Android bileşenlerini emülatörsüz, JVM'de çalıştırır.
    testOptions.unitTests.isIncludeAndroidResources = true
    testOptions.unitTests.all { test ->
        // İsteğe bağlı Maven aynası (ör. -Drobolectric.dependency.repo.url=...); yoksa varsayılan
        System.getProperty("robolectric.dependency.repo.url")?.let {
            test.systemProperty("robolectric.dependency.repo.url", it)
        }
    }
}

dependencies {
    implementation(project(":boru-core"))
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.robolectric:robolectric:4.14.1")
    testImplementation("com.google.zxing:core:3.5.3") // testte gerçek karekod üretmek için
}
