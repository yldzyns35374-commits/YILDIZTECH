import java.util.Properties

plugins {
    id("com.android.application")
}

// BÖRÜ Video: BÖRÜ'den ayrı kurulan, telefonda (internetsiz) video düzenleyen uygulama.
val videoSurum = "0.13.0"
val videoDerleme = 15

val keystoreProps = Properties().apply {
    val f = rootProject.file("keystore.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}

android {
    namespace = "tech.yildiz.boru.video"
    compileSdk = 36

    defaultConfig {
        applicationId = "tech.yildiz.boru.video"
        minSdk = 26
        targetSdk = 36
        versionCode = videoDerleme
        versionName = "$videoSurum ($videoDerleme)"
    }

    signingConfigs {
        if (keystoreProps.isNotEmpty()) {
            create("release") {
                storeFile = rootProject.file(keystoreProps.getProperty("storeFile"))
                storePassword = keystoreProps.getProperty("storePassword")
                keyAlias = keystoreProps.getProperty("keyAlias")
                keyPassword = keystoreProps.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.findByName("release") ?: signingConfigs.getByName("debug")
        }
    }

    lint {
        // Media3 sınıfları @UnstableApi işaretli; bilinçli kullanıyoruz
        disable += "UnsafeOptInUsageError"
        checkReleaseBuilds = false
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

dependencies {
    val media3 = "1.11.1"
    implementation("androidx.media3:media3-transformer:$media3")
    implementation("androidx.media3:media3-effect:$media3")
    implementation("androidx.media3:media3-common:$media3")
}

// Yalnızca ekran görüntüsü testleri (Robolectric) için; uygulamaya girmez.
android.testOptions.unitTests.isIncludeAndroidResources = true
dependencies {
    testImplementation("junit:junit:4.13.2")
    testImplementation("org.robolectric:robolectric:4.16")
}

val robolectricSdk: Configuration by configurations.creating
dependencies { robolectricSdk("org.robolectric:android-all-instrumented:15-robolectric-13954326-i7") }
tasks.withType<Test>().configureEach {
    val jarlar = robolectricSdk
    doFirst {
        val dizin = jarlar.singleFile.parentFile
        systemProperty("robolectric.offline", "true")
        systemProperty("robolectric.dependency.dir", dizin.absolutePath)
    }
    systemProperty("ekranDizini", layout.buildDirectory.dir("ekran").get().asFile.absolutePath)
}
