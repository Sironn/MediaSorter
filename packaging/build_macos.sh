#!/usr/bin/env bash
set -euo pipefail

ARCH="${1:?usage: build_macos.sh <intel|arm64>}"
case "$ARCH" in
  intel|arm64) ;;
  *) echo "unsupported arch: $ARCH (expected intel or arm64)" >&2; exit 1 ;;
esac

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

PY="${PYTHON:-python}"
VERSION="$("$PY" packaging/version.py get)"
"$PY" packaging/prepare_icons.py

"$PY" -m PyInstaller --noconfirm --clean --distpath dist --workpath build/pyinstaller packaging/MediaSorter.spec

APP="dist/MediaSorter.app"
if [ ! -d "$APP" ]; then
  echo "missing built app: $APP" >&2
  exit 1
fi

"$PY" packaging/check_min_os.py "$APP" 12.0

# Ad-hoc signature so the bundle is internally consistent; not notarized.
codesign --force --deep --sign - "$APP"

rm -rf build/dmg
mkdir -p build/dmg
cp -R "$APP" build/dmg/MediaSorter.app
ln -s /Applications build/dmg/Applications

OUT="dist/MediaSorter-${VERSION}-macos-${ARCH}.dmg"
rm -f "$OUT"
hdiutil create -volname "MediaSorter" -srcfolder build/dmg -ov -format UDZO "$OUT"
echo "Built $OUT"
