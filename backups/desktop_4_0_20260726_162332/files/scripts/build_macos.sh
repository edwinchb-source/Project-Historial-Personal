#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "ERROR: este script debe ejecutarse en macOS."
  exit 1
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"
"$PYTHON_BIN" -m pip install --upgrade pip
"$PYTHON_BIN" -m pip install -r requirements.txt -r requirements-build.txt
"$PYTHON_BIN" -m compileall .
"$PYTHON_BIN" -m unittest discover -s tests -p 'test_*.py'

rm -rf build dist release
mkdir -p release
"$PYTHON_BIN" -m PyInstaller --noconfirm --clean packaging/mainin_workforce_planner.spec

APP="dist/MAININ Workforce Planner.app"
if [[ ! -d "$APP" ]]; then
  echo "ERROR: PyInstaller no generó $APP"
  exit 1
fi

codesign --force --deep --sign - "$APP" >/dev/null 2>&1 || true
ARCH="$(uname -m)"
VERSION="2.7.0"
DMG="release/MAININ_Workforce_Planner_${VERSION}_macOS_${ARCH}.dmg"
TMP="release/dmg_root"
rm -rf "$TMP"
mkdir -p "$TMP"
cp -R "$APP" "$TMP/"
ln -s /Applications "$TMP/Applications"
hdiutil create -volname "MAININ Workforce Planner" -srcfolder "$TMP" -ov -format UDZO "$DMG"
rm -rf "$TMP"

echo
echo "BUILD MACOS COMPLETADO"
echo "Aplicación: $APP"
echo "Instalador DMG: $DMG"
echo "Datos de usuario: ~/Library/Application Support/MAININ Workforce Planner"
