#!/data/data/com.termux/files/usr/bin/bash
# BÖRÜ Video — internetsiz altyazı motoru (whisper.cpp) kurulumu
# Bir kez çalışır: derleme ~5-15 dk, model indirme ~150 MB.
set -e
KLASOR="${BORU_WHISPER_KLASOR:-$HOME/.boru_whisper}"
MODEL="${BORU_WHISPER_BOYUT:-base}"   # tiny | base | small (small daha iyi ama yavaş, ~480 MB)

echo "🗣️ Altyazı motoru kuruluyor (bu bir kez yapılır, biraz sürer)..."
if command -v pkg >/dev/null 2>&1; then
  for p in git cmake clang make curl; do
    command -v "$p" >/dev/null 2>&1 || pkg install -y -o Dpkg::Options::=--force-confold "$p"
  done
fi

if [ -d "$KLASOR/.git" ]; then
  git -C "$KLASOR" pull -q --ff-only || true
else
  rm -rf "$KLASOR"
  git clone -q --depth 1 https://github.com/ggml-org/whisper.cpp "$KLASOR"
fi

cd "$KLASOR"
if [ ! -x build/bin/whisper-cli ]; then
  echo "🔧 Derleniyor..."
  cmake -B build -DCMAKE_BUILD_TYPE=Release -DWHISPER_BUILD_TESTS=OFF -DWHISPER_SDL2=OFF >/dev/null
  cmake --build build -j"$(nproc 2>/dev/null || echo 4)" --config Release --target whisper-cli >/dev/null
fi

if [ ! -f "models/ggml-$MODEL.bin" ]; then
  echo "⬇️ Türkçe destekli '$MODEL' modeli indiriliyor..."
  bash models/download-ggml-model.sh "$MODEL" >/dev/null
fi

if [ -x build/bin/whisper-cli ] && [ -f "models/ggml-$MODEL.bin" ]; then
  echo "✅ Altyazı motoru hazır. Dene: boruvideo altyazı ekle"
else
  echo "⚠️ Altyazı motoru kurulamadı. Çıktıyı BÖRÜ geliştiricisine gönder."
  exit 1
fi
