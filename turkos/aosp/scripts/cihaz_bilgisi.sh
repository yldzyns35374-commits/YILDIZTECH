#!/usr/bin/env bash
# Bağlı Android cihazdan TÜRKOS için gereken bilgileri YALNIZCA OKUR (hiçbir şey yazmaz,
# kurmaz, kilit açmaz). Çıktı docs/07-referans-cihaz.md "Ölçülen değerler" tablosuna işlenir.
# Kullanım: USB hata ayıklamayı aç, sonra: aosp/scripts/cihaz_bilgisi.sh > cihaz.txt
set -euo pipefail

command -v adb >/dev/null || { echo "adb bulunamadı (Android SDK platform-tools)" >&2; exit 1; }
adb get-state >/dev/null 2>&1 || { echo "Cihaz yok: USB hata ayıklama açık mı, bilgisayara izin verildi mi?" >&2; exit 1; }

oz() { printf '%-34s %s\n' "$1" "$(adb shell getprop "$1" | tr -d '\r')"; }

echo "# Kimlik"
for p in ro.product.model ro.product.device ro.product.manufacturer ro.board.platform ro.hardware \
         ro.build.version.release ro.build.version.sdk ro.build.version.incremental ro.build.display.id \
         ro.product.first_api_level ro.product.cpu.abi; do oz "$p"; done
echo
echo "# GSI uygunluğu (Project Treble, bölümler)"
for p in ro.treble.enabled ro.vndk.version ro.boot.dynamic_partitions ro.build.ab_update \
         ro.boot.slot_suffix ro.virtual_ab.enabled ro.product.vendor.device; do oz "$p"; done
echo
echo "# Güvenlik / önyükleyici (kilit DURUMU okunur, değiştirilmez)"
for p in ro.boot.verifiedbootstate ro.boot.flash.locked ro.boot.vbmeta.device_state \
         ro.crypto.state ro.build.selinux; do oz "$p"; done
printf '%-34s %s\n' "selinux" "$(adb shell getenforce | tr -d '\r')"
echo
echo "# BÖRÜ için"
printf '%-34s %s\n' "varsayılan konuşma tanıma" "$(adb shell settings get secure voice_recognition_service | tr -d '\r')"
printf '%-34s %s\n' "varsayılan asistan" "$(adb shell settings get secure assistant | tr -d '\r')"
printf '%-34s %s\n' "TTS motoru" "$(adb shell settings get secure tts_default_synth | tr -d '\r')"
printf '%-34s %s\n' "toplam bellek" "$(adb shell grep MemTotal /proc/meminfo | tr -d '\r')"
printf '%-34s %s\n' "çekirdek" "$(adb shell uname -r | tr -d '\r')"
echo
echo "# TÜRKOS arm64 GSI ön kararı"
adb shell getprop | tr -d '\r' | "$(dirname "$0")/gsi_uygunlugu.sh" || true
