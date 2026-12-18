#!/usr/bin/env bash
# aosp/scripts altındaki, cihaz ve AOSP ağacı gerektirmeyen betiklerin testleri.
# Not: örnek getprop dosyaları UYDURMA test girdisidir, ölçülmüş cihaz değeri DEĞİLDİR.
set -uo pipefail
B="$(cd "$(dirname "$0")/.." && pwd)"
T="$B/test"
gecen=0; kalan=0
dogrula() {  # dogrula <ad> <beklenen-çıkış> <çıktıda-aranan> -- komut...
  local ad="$1" bek="$2" ara="$3"; shift 4
  local cikti kod
  cikti="$("$@" 2>&1)"; kod=$?
  if [[ $kod -eq $bek && "$cikti" == *"$ara"* ]]; then gecen=$((gecen + 1)); else
    kalan=$((kalan + 1)); echo "BAŞARISIZ: $ad (çıkış $kod, beklenen $bek)"; echo "$cikti"; fi
}

dogrula "uygun arm64 cihaz" 0 "SONUÇ: bilinen bir engel yok" -- "$B/gsi_uygunlugu.sh" "$T/redmi_ornek.getprop"
dogrula "kilitli uyarısı" 0 "VERİLER SİLİNİR" -- "$B/gsi_uygunlugu.sh" "$T/redmi_ornek.getprop"
dogrula "32 bit, Treble yok" 1 "ENGEL  işlemci mimarisi arm64" -- "$B/gsi_uygunlugu.sh" "$T/eski_32bit.getprop"
dogrula "CRLF satır sonu" 0 "TAMAM  Project Treble" -- bash -c "sed 's/\$/\r/' '$T/redmi_ornek.getprop' | '$B/gsi_uygunlugu.sh'"
dogrula "boş girdi" 2 "Girdi boş" -- bash -c "'$B/gsi_uygunlugu.sh' < /dev/null"
dogrula "ürün tanımları" 0 "turkos_cf_x86_64 turkos_gsi_arm64" -- "$B/urun_denetimi.sh"

# Bozuk ürün tanımı yakalanmalı
gecici="$(mktemp -d)"; trap 'rm -rf "$gecici"' EXIT
cp -R "$B/../device/turkos/." "$gecici/"
sed -i 's/^PRODUCT_NAME := turkos_gsi_arm64/PRODUCT_NAME := turkos_gsi/' "$gecici/gsi_arm64/turkos_gsi_arm64.mk"
printf '%s\n' '    turkos_yok-trunk_staging-userdebug' >> "$gecici/AndroidProducts.mk"
sed -i 's/turkos_gsi_arm64-trunk_staging-userdebug$/turkos_gsi_arm64-trunk_staging-userdebug \\/' "$gecici/AndroidProducts.mk"
dogrula "yanlış PRODUCT_NAME" 1 "PRODUCT_NAME 'turkos_gsi'" -- "$B/urun_denetimi.sh" "$gecici"
dogrula "olmayan lunch ürünü" 1 "listelenmemiş ürünü gösteriyor: turkos_yok" -- "$B/urun_denetimi.sh" "$gecici"

echo "betik testleri: $gecen geçti, $kalan başarısız"
[[ $kalan -eq 0 ]]
