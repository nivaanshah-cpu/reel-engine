#!/usr/bin/env bash
# Download models + fonts the renderer needs into vendor/ (gitignored). Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p vendor/fonts
get() { [ -s "$2" ] || curl -sSfL --retry 3 -o "$2" "$1"; }
get https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx vendor/kokoro-v1.0.onnx
get https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin vendor/voices-v1.0.bin
G=https://raw.githubusercontent.com/google/fonts/main/ofl
for f in poppins/Poppins-Black.ttf poppins/Poppins-ExtraBold.ttf poppins/Poppins-Bold.ttf poppins/Poppins-SemiBold.ttf \
         mukta/Mukta-ExtraBold.ttf mukta/Mukta-Bold.ttf anton/Anton-Regular.ttf; do
  get "$G/$f" "vendor/fonts/$(basename "$f")"
done
get "$G/barlowcondensed/BarlowCondensed-Bold.ttf" vendor/fonts/BarlowCondensed-Bold.ttf
get "$G/baloo2/Baloo2%5Bwght%5D.ttf" vendor/fonts/Baloo2.ttf
python3 -c "import skia" 2>/dev/null || echo "NOTE: 2D scenes need: pip install skia-python && sudo apt install -y libegl1 libgl1"
command -v ffmpeg >/dev/null || echo "WARNING: install ffmpeg (apt install ffmpeg / winget install ffmpeg)"
python3 -c "import PIL.features as f; assert f.check('raqm'), 'Pillow without libraqm: Hindi text will render wrong'" && echo "vendor ready"
