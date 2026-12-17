[app]
title = BÖRÜ Video
package.name = boruvideo
package.domain = com.yildiztech
source.dir = .
source.include_exts = py
source.exclude_patterns = pip-constraints.txt
source.exclude_dirs = bin, libs, .buildozer
version = 0.2.0
requirements = python3,kivy,pyjnius,android
orientation = portrait
fullscreen = 0

# Telefonun videolarını okumak ve sonucu galeriye yazmak için
android.permissions = READ_MEDIA_VIDEO, READ_MEDIA_AUDIO, (name=android.permission.READ_EXTERNAL_STORAGE;maxSdkVersion=32), (name=android.permission.WRITE_EXTERNAL_STORAGE;maxSdkVersion=28)

android.api = 35
android.minapi = 24
android.archs = arm64-v8a
android.accept_sdk_license = True

# FFmpeg: APK içinde çalıştırılabilir dosya olarak (iş akışı indirir)
android.add_libs_arm64_v8a = libs/arm64-v8a/*.so

[buildozer]
log_level = 2
warn_on_root = 0
