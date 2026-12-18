#!/usr/bin/env bash
# TÜRKOS dosyalarını AOSP ağacına sembolik bağ olarak ekler.
# Böylece kaynak tek yerde (bu Git deposunda) kalır; AOSP ağacı yalnızca okur.
set -euo pipefail

AOSP_DIR="${AOSP_DIR:-$HOME/aosp}"
TURKOS="$(cd "$(dirname "$0")/../.." && pwd)"

link() {  # link <kaynak> <aosp-içi-hedef>
  local src="$1" dst="$AOSP_DIR/$2"
  mkdir -p "$(dirname "$dst")"
  if [[ -e "$dst" && ! -L "$dst" ]]; then
    echo "HATA: $dst zaten var ve bağ değil; dokunulmadı." >&2; return 1
  fi
  ln -sfn "$src" "$dst"
  echo "bağlandı: $2 -> $src"
}

link "$TURKOS/aosp/device/turkos"      "device/turkos"
link "$TURKOS/apps/TurkosLauncher"     "packages/apps/TurkosLauncher"
link "$TURKOS/services/BoruService"    "packages/services/BoruService"
link "$TURKOS/services/BoruBulut"      "packages/services/BoruBulut"
link "$TURKOS/boru"                    "vendor/turkos/boru"
