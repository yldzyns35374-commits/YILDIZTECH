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
}

dependencies {
    implementation(project(":boru-core"))
}
