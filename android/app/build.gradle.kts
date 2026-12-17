import java.util.Properties

plugins {
    id("com.android.application")
    id("com.chaquo.python")
}

// Proje kökü (YILDIZTECH/) ve sürüm: pyproject.toml tek doğruluk kaynağı
val projectRoot: File = rootDir.parentFile
val boruVersion: String = Regex("""(?m)^version\s*=\s*"([^"]+)"""")
    .find(File(projectRoot, "pyproject.toml").readText())!!.groupValues[1]
val boruVersionCode: Int = boruVersion.split(".").map { it.toInt() }
    .let { (a, b, c) -> a * 10000 + b * 100 + c }
// Aynı BÖRÜ sürümünün kaçıncı APK'sı (pyproject sürümü artınca 1'e döndür)
val androidBuild = 40

// Kalıcı imza anahtarı (varsa). Yoksa debug anahtarıyla imzalanır.
val keystoreProps = Properties().apply {
    val f = rootProject.file("keystore.properties")
    if (f.exists()) f.inputStream().use { load(it) }
}

android {
    namespace = "tech.yildiz.boru"
    compileSdk = 36

    defaultConfig {
        applicationId = "tech.yildiz.boru"
        minSdk = 26  // Android 8.0+ (uyarlanabilir simge)
        targetSdk = 36  // Google Play: yeni uygulama ve güncellemeler için API 36 (Ağustos 2026)
        // Python sürümü aynı kalsa da Android düzeltmeleri güncelleme olarak kurulabilsin
        versionCode = boruVersionCode * 100 + androidBuild
        versionName = "$boruVersion ($androidBuild)"
        ndk {
            // Python 3.13: yalnızca 64 bit (telefonlar arm64, emülatör x86_64)
            abiFilters += listOf("arm64-v8a", "x86_64")
        }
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

    buildFeatures {
        buildConfig = true
    }

    // tam: dışarıdan kurulan APK (sunucu modu, kendini geliştirme). play: Google Play
    // sürümü; Play kuralları gereği kod değiştirme, ön plan servisi ve açılışta başlama yok.
    flavorDimensions += "dagitim"
    productFlavors {
        create("tam") {
            dimension = "dagitim"
            buildConfigField("String", "DAGITIM", "\"tam\"")
            buildConfigField("String", "BILDIRIM_FORMU", "\"\"")
        }
        create("play") {
            dimension = "dagitim"
            buildConfigField("String", "DAGITIM", "\"play\"")
            // Bildirim formu (Google Formlar) gradle.properties ya da -P ile verilir
            val form = (project.findProperty("boruBildirimFormu") as String?) ?: ""
            buildConfigField("String", "BILDIRIM_FORMU", "\"${form.replace("\"", "")}\"")
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            signingConfig = signingConfigs.findByName("release")
                ?: signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    sourceSets["main"].assets.srcDir(layout.buildDirectory.dir("boru-assets"))
}

chaquopy {
    defaultConfig {
        version = "3.13"
        pip {
            install("flask>=3.0.0")
            install("flask-httpauth")
            install("python-dotenv>=1.0.0")
            install("pypdf>=5.0")  // saf Python: PDF okuma
        }
    }
}

// BÖRÜ kodunu ve başlangıç verisini APK'ya koyar. Uygulama ilk açılışta
// bunları yazılabilir klasöre kopyalar; hafıza orada kalıcı olur.
// Kişisel veri (hafıza, profil, sensör günlüğü) APK'ya konmaz.
val copyBoruAssets by tasks.registering(Sync::class) {
    into(layout.buildDirectory.dir("boru-assets/boru"))
    from(projectRoot) {
        include("pyproject.toml")
        include("server/**")
        include("database/model/intent_model.json")
        include("database/eval/golden.json")
        include("docs/GIZLILIK.md")
        exclude("**/__pycache__/**", "**/*.pyc", "**/*.bak", "**/*.bak_*")
        exclude("server/ai/tests/**")
    }
    doLast {
        // Varlık listesi: Android'de klasör gezmek yavaş, listeyi önceden yaz
        val root = destinationDir
        val files = root.walkTopDown().filter { it.isFile }
            .map { it.relativeTo(root).invariantSeparatorsPath }
            .filter { it != "files.txt" }.sorted().toList()
        File(root, "files.txt").writeText(files.joinToString("\n"))
    }
}
tasks.named("preBuild") { dependsOn(copyBoruAssets) }
