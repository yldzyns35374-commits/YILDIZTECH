#!/usr/bin/env bash
# `adb shell getprop` çıktısından (standart girdi ya da dosya) TÜRKOS arm64 GSI'sinin
# DENENEBİLİR olup olmadığına dair ön karar verir. Cihaza bağlanmaz, hiçbir şey yazmaz.
# Çıkış kodu: 0 = engel yok (yine de denenmeden "çalışır" denmez), 1 = engel var, 2 = girdi yok.
# Kullanım: adb shell getprop | aosp/scripts/gsi_uygunlugu.sh
set -euo pipefail

girdi="$(cat "${1:-/dev/stdin}")"
[[ -n "$girdi" ]] || { echo "Girdi boş: 'adb shell getprop' çıktısı bekleniyor." >&2; exit 2; }

# getprop satırı: [ad]: [değer]
oz() { printf '%s\n' "$girdi" | sed -n "s/^\[$1\]: \[\(.*\)\]\r\{0,1\}$/\1/p" | head -n1; }

engel=0
satir() { printf '%-6s %s\n' "$1" "$2"; }
gerekli() {  # gerekli <bulunan> <beklenen> <açıklama>
  if [[ "$1" == "$2" ]]; then satir "TAMAM" "$3 (bulunan: $1)"; else satir "ENGEL" "$3 (bulunan: ${1:-yok})"; engel=1; fi
}

abi="$(oz ro.product.cpu.abi)"
treble="$(oz ro.treble.enabled)"
dinamik="$(oz ro.boot.dynamic_partitions)"
vndk="$(oz ro.vndk.version)"
ilk_api="$(oz ro.product.first_api_level)"
kilit="$(oz ro.boot.flash.locked)"
durum="$(oz ro.boot.verifiedbootstate)"

gerekli "$abi" arm64-v8a "işlemci mimarisi arm64"
gerekli "$treble" true "Project Treble açık"
gerekli "$dinamik" true "dinamik bölümler (fastbootd ile system yazılır)"

if [[ -z "$vndk" ]]; then
  satir "UYARI" "ro.vndk.version okunamadı; vendor arayüz sürümü elle kontrol edilmeli"
else
  satir "BİLGİ" "vendor VNDK sürümü: $vndk (GSI'nin Android sürümü bununla uyumlu seçilmeli)"
fi
if [[ -n "$ilk_api" ]]; then satir "BİLGİ" "cihazın çıkış API düzeyi: $ilk_api"; fi

if [[ "$kilit" == 1 || "$durum" == green ]]; then
  satir "BİLGİ" "önyükleyici KİLİTLİ: GSI yüklemek için resmî kilit açma gerekir ve VERİLER SİLİNİR"
elif [[ "$kilit" == 0 || "$durum" == orange ]]; then
  satir "BİLGİ" "önyükleyici kilidi açık"
fi

echo
if [[ $engel -eq 0 ]]; then
  echo "SONUÇ: bilinen bir engel yok; TÜRKOS arm64 GSI denenebilir. Bu, donanımın çalışacağı anlamına GELMEZ."
else
  echo "SONUÇ: engel var; bu cihazda TÜRKOS arm64 GSI denenmemeli."
fi
exit $engel
