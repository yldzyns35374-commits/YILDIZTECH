import java.util.Properties

plugins {
    id("com.android.application")
}

// BÖRÜ Video: BÖRÜ'den ayrı kurulan, telefonda (internetsiz) video düzenleyen uygulama.
val videoSurum = "0.1.0"
val videoDerleme = 1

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
