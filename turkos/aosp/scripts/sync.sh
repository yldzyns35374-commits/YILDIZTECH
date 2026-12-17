#!/usr/bin/env bash
# AOSP kaynaklarını indirir ve TÜRKOS dosyalarını ağaca bağlar.
#   AOSP_DIR    : AOSP ağacının konumu (varsayılan ~/aosp)
#   AOSP_BRANCH : manifest dalı (varsayılan android-latest-release).
#                 Üretim için sabit bir etiket kullanın; source.android.com'dan doğrulayın.
set -euo pipefail

AOSP_DIR="${AOSP_DIR:-$HOME/aosp}"
AOSP_BRANCH="${AOSP_BRANCH:-android-latest-release}"
HERE="$(cd "$(dirname "$0")" && pwd)"

mkdir -p "$AOSP_DIR" && cd "$AOSP_DIR"
if [[ ! -d .repo ]]; then
  repo init --partial-clone --no-use-superproject \
    -u https://android.googlesource.com/platform/manifest -b "$AOSP_BRANCH"
fi
repo sync -c -j"$(nproc)" --no-tags --optimized-fetch

"$HERE/link_turkos.sh"
