#!/usr/bin/env bash
# TÜRKOS ürün tanımlarının AOSP ağacı OLMADAN yapılabilen durağan denetimi:
#  - PRODUCT_MAKEFILES içindeki her dosya var mı, adı PRODUCT_NAME ile aynı mı,
#  - her ürün device/turkos/common/turkos.mk'yi miras alıyor mu,
#  - her lunch seçeneği listelenmiş bir ürünü mü gösteriyor, biçimi doğru mu.
# Bu, AOSP derlemesinin yerini TUTMAZ; yalnızca yazım/bağ hatalarını erken yakalar.
set -euo pipefail

KOK="${1:-$(cd "$(dirname "$0")/../device/turkos" && pwd)}"
URUNLER="$KOK/AndroidProducts.mk"
hata=0
bildir() { echo "HATA: $*" >&2; hata=1; }

[[ -f "$URUNLER" ]] || { echo "HATA: $URUNLER yok" >&2; exit 1; }

# "\" ile süren satırları birleştir, ardından değişkenin değerini al
deger() { sed -e ':a' -e '/\\$/N; s/\\\n//; ta' "$URUNLER" | sed -n "s/^$1[[:space:]]*:=[[:space:]]*//p" | tr -s ' \t' '\n' | sed '/^$/d'; }

urunler=()
while read -r yol; do
  dosya="$KOK/${yol#\$(LOCAL_DIR)/}"
  ad="$(basename "$dosya" .mk)"
  if [[ ! -f "$dosya" ]]; then bildir "ürün dosyası yok: $yol"; continue; fi
  pn="$(sed -n 's/^PRODUCT_NAME[[:space:]]*:=[[:space:]]*//p' "$dosya" | tr -d '[:space:]')"
  [[ "$pn" == "$ad" ]] || bildir "$yol: PRODUCT_NAME '$pn', dosya adı '$ad' ile aynı değil"
  # shellcheck disable=SC2016  # $(call ...) make sözdizimidir, kabukta genişletilmez
  grep -q '^\$(call inherit-product, device/turkos/common/turkos.mk)' "$dosya" \
    || bildir "$yol: device/turkos/common/turkos.mk miras alınmıyor"
  grep -q '^PRODUCT_DEVICE[[:space:]]*:=' "$dosya" || bildir "$yol: PRODUCT_DEVICE yok"
  urunler+=("$ad")
done < <(deger PRODUCT_MAKEFILES)

[[ ${#urunler[@]} -gt 0 ]] || bildir "PRODUCT_MAKEFILES boş"

while read -r secim; do
  if [[ ! "$secim" =~ ^([a-z0-9_]+)-([a-z0-9_]+)-(user|userdebug|eng)$ ]]; then
    bildir "lunch seçeneği biçimsiz: $secim (beklenen <ürün>-<yayın>-<varyant>)"; continue
  fi
  urun="${BASH_REMATCH[1]}"
  grep -qx "$urun" < <(printf '%s\n' "${urunler[@]}") || bildir "lunch seçeneği listelenmemiş ürünü gösteriyor: $secim"
done < <(deger COMMON_LUNCH_CHOICES)

if [[ $hata -eq 0 ]]; then echo "ürün tanımları tutarlı: ${urunler[*]}"; fi
exit $hata
