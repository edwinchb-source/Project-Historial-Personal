#!/usr/bin/env bash
set -Eeuo pipefail

project_root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$project_root"

version="4.1.6"
app_name="Workforce Planner"
data_folder="MAININ Workforce Planner"
build_venv="$project_root/.venv-build"
diagnostic_dir=""
dmg_root=""

cleanup() {
  if [[ -n "${diagnostic_dir:-}" && -d "$diagnostic_dir" ]]; then
    rm -rf "$diagnostic_dir"
  fi
  if [[ -n "${dmg_root:-}" && -d "$dmg_root" ]]; then
    rm -rf "$dmg_root"
  fi
}
trap cleanup EXIT

clean_extended_attributes() {
  local target
  if ! command -v xattr >/dev/null 2>&1; then
    echo "ERROR: macOS no tiene disponible el comando xattr."
    exit 1
  fi
  for target in "$@"; do
    if [[ -e "$target" ]]; then
      xattr -cr "$target"
    fi
  done
}

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "ERROR: este constructor debe ejecutarse en macOS."
  exit 1
fi

python_seed="${PYTHON_BIN:-python3}"
if ! command -v "$python_seed" >/dev/null 2>&1; then
  echo "ERROR: no se encontró Python 3."
  exit 1
fi

"$python_seed" - <<'PY'
import sys
if sys.version_info < (3, 10):
    raise SystemExit("ERROR: se requiere Python 3.10 o posterior.")
print("Python:", sys.version.split()[0])
PY

if [[ ! -x "$build_venv/bin/python" ]]; then
  "$python_seed" -m venv "$build_venv"
fi
python_bin="$build_venv/bin/python"

"$python_bin" -m pip install --upgrade pip
"$python_bin" -m pip install \
  -r requirements.txt \
  -r requirements-build.txt \
  -r requirements-distribution.txt

"$python_bin" - <<'PY'
import importlib.metadata
import truststore

print(
    "Dependencia truststore:",
    importlib.metadata.version("truststore"),
    "- importación verificada",
)
PY

"$python_bin" -m compileall -q \
  app_desktop.py assets config controllers models reports services views
"$python_bin" -m unittest \
  tests.test_desktop_4_0 \
  tests.test_desktop_4_1_6_identidad \
  tests.test_portabilidad_2_7 \
  -v

# Finder, navegadores y servicios de sincronización pueden agregar atributos
# extendidos. Se retiran solo de las fuentes que entrarán al paquete; los datos
# externos del usuario no se tocan.
clean_extended_attributes \
  "$build_venv" \
  "$project_root/app_desktop.py" \
  "$project_root/assets" \
  "$project_root/config" \
  "$project_root/controllers" \
  "$project_root/database" \
  "$project_root/models" \
  "$project_root/packaging" \
  "$project_root/reports" \
  "$project_root/services" \
  "$project_root/templates" \
  "$project_root/views"

rm -rf "$project_root/build" "$project_root/dist"
"$python_bin" -m PyInstaller \
  --noconfirm \
  --clean \
  packaging/mainin_workforce_planner.spec

app_path="$project_root/dist/$app_name.app"
binary_path="$app_path/Contents/MacOS/$app_name"
if [[ ! -x "$binary_path" ]]; then
  echo "ERROR: PyInstaller no generó una aplicación ejecutable."
  exit 1
fi

diagnostic_dir="$(mktemp -d "${TMPDIR:-/tmp}/workforce_planner_diagnostic.XXXXXX")"
diagnostic_file="$diagnostic_dir/report.json"
"$binary_path" \
  --diagnostico-instalacion \
  --salida-diagnostico "$diagnostic_file"
if [[ ! -s "$diagnostic_file" ]]; then
  echo "ERROR: la aplicación empaquetada no generó el diagnóstico."
  exit 1
fi
"$python_bin" - "$diagnostic_file" <<'PY'
import json
import sys
from pathlib import Path
report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
if report.get("status") == "ERROR":
    raise SystemExit(f"ERROR: diagnóstico empaquetado inválido: {report}")
print("Diagnóstico empaquetado:", report["status"])
PY
rm -rf "$diagnostic_dir"
diagnostic_dir=""

clean_extended_attributes "$app_path"
codesign --force --deep --sign - --timestamp=none "$app_path"
codesign --verify --deep --strict --verbose=2 "$app_path"
echo "Firma ad hoc verificada: OK"

architecture="$(uname -m)"
release_dir="$project_root/release/$version/macos-$architecture"
dmg_root="$project_root/build/dmg_root"
dmg_path="$release_dir/Workforce_Planner_${version}_macOS_${architecture}.dmg"
mkdir -p "$release_dir"
rm -rf "$dmg_root"
mkdir -p "$dmg_root"
cp -R "$app_path" "$dmg_root/"
ln -s /Applications "$dmg_root/Applications"
hdiutil create \
  -volname "$app_name" \
  -srcfolder "$dmg_root" \
  -ov \
  -format UDZO \
  "$dmg_path"
hdiutil verify "$dmg_path"
rm -rf "$dmg_root"
dmg_root=""

"$python_bin" scripts/generar_manifiesto_release.py \
  --platform "macOS" \
  --architecture "$architecture" \
  --output "$release_dir/MANIFIESTO_DESKTOP_4_1_6.json" \
  "$dmg_path"
shasum -a 256 "$dmg_path" > "$dmg_path.sha256"

echo
echo "BUILD MACOS COMPLETADO"
echo "DESKTOP 4.1.6: EMPAQUETADA"
echo "DIAGNOSTICO EMPAQUETADO: OK"
echo "FIRMA AD HOC: OK"
echo "Aplicación: $app_path"
echo "Instalador DMG: $dmg_path"
echo "Datos preservados: ~/Library/Application Support/$data_folder"
echo "Nombre anterior: conservar hasta validar Workforce Planner.app"
echo "Firma: ad hoc para piloto interno"
