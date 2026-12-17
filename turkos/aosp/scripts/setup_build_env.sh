#!/usr/bin/env bash
# TÜRKOS / AOSP derleme makinesi hazırlığı (Ubuntu 22.04/24.04 LTS, x86_64).
# Gereken donanım (AOSP resmi önerisi): >= 64 GB RAM (32 GB ile yavaş), >= 400 GB SSD boş alan.
set -euo pipefail

if [[ "$(uname -m)" != "x86_64" ]]; then
  echo "AOSP yalnızca x86_64 Linux üzerinde derlenir." >&2; exit 1
fi

sudo apt-get update
sudo apt-get install -y \
  git-core gnupg flex bison build-essential zip curl zlib1g-dev \
  libc6-dev-i386 x11proto-core-dev libx11-dev lib32z1-dev libgl1-mesa-dev \
  libxml2-utils xsltproc unzip fontconfig python3 rsync repo

git config --global user.name  >/dev/null || echo "Uyarı: git user.name ayarlı değil"
git config --global user.email >/dev/null || echo "Uyarı: git user.email ayarlı değil"

free_gb=$(df --output=avail -BG "${AOSP_DIR:-$HOME}" | tail -1 | tr -dc 0-9)
ram_gb=$(awk '/MemTotal/ {print int($2/1024/1024)}' /proc/meminfo)
echo "Boş disk: ${free_gb} GB (önerilen >= 400) | RAM: ${ram_gb} GB (önerilen >= 64)"
echo "Hazır. Sonraki adım: turkos/aosp/scripts/sync.sh"
