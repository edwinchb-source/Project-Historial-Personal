#!/bin/bash
# Elimina los archivos "Icon" de cero bytes que Finder e iCloud Drive generan
# dentro del repositorio.
#
# Por qué hace falta: el proyecto vive bajo ~/Desktop, que está sincronizado con
# iCloud Drive. La sincronización deposita estos archivos también dentro de
# .git/objects y .git/refs, donde Git no los espera. El síntoma son avisos
# "warning: garbage found" y errores intermitentes del tipo
# "fatal: bad object refs/remotes/Icon?" que hacen fallar comandos normales.
#
# La solución definitiva es mover el repositorio fuera del Escritorio. Este
# script es la mitigación mientras tanto.
#
# Uso:  bash scripts/limpiar_iconos_finder.sh

set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"

if [ ! -d "$repo_root/.git" ]; then
    echo "ERROR: no se encontró .git en $repo_root" >&2
    exit 1
fi

# Solo se borran archivos llamados Icon* Y de tamaño cero. Un objeto de Git
# nunca mide cero bytes, así que la condición de tamaño impide tocar datos
# reales aunque un nombre coincidiera por accidente.
encontrados=$(find "$repo_root" -name 'Icon*' -size 0c -type f | wc -l | tr -d ' ')

if [ "$encontrados" -eq 0 ]; then
    echo "Sin archivos Icon residuales. Nada que hacer."
else
    find "$repo_root" -name 'Icon*' -size 0c -type f -delete
    echo "Eliminados $encontrados archivos Icon de cero bytes."
fi

echo "Verificando integridad del repositorio..."
if git -C "$repo_root" fsck --no-progress 2>&1 | grep -q .; then
    echo "AVISO: git fsck reportó incidencias. Revíselas antes de continuar." >&2
    git -C "$repo_root" fsck --no-progress
    exit 1
fi

echo "Repositorio íntegro."
