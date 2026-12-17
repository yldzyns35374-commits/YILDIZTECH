#!/usr/bin/env bash
# TÜRKOS sistem imajını derler ve (isteğe bağlı) Cuttlefish'te başlatır.
#   TURKOS_TARGET : lunch hedefi (varsayılan turkos_cf_x86_64-trunk_staging-userdebug)
#   ./build.sh            -> derle
#   ./build.sh --calistir -> derle ve Cuttlefish'i başlat (cuttlefish paketleri kurulu olmalı)
set -euo pipefail

AOSP_DIR="${AOSP_DIR:-$HOME/aosp}"
TARGET="${TURKOS_TARGET:-turkos_cf_x86_64-trunk_staging-userdebug}"

cd "$AOSP_DIR"
# shellcheck disable=SC1091
source build/envsetup.sh
lunch "$TARGET"
m -j"$(nproc)"

if [[ "${1:-}" == "--calistir" ]]; then
  launch_cvd --daemon
  echo "Cuttlefish başladı. Web arayüzü: https://localhost:8443"
fi
