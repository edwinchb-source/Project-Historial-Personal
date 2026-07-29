# Respaldos históricos (rama sin relación con `main`)

Esta rama conserva las copias manuales que se guardaban en `backups/` antes de
que el proyecto usara Git. No comparte historia con `main`: es una rama huérfana
cuyo único fin es que ese material siga siendo consultable después de eliminar
la carpeta del árbol de trabajo.

## Qué contiene

61 carpetas, una por cada punto en el que se hizo una copia antes de un cambio
importante. El nombre indica el momento: `antes_<cambio>_<fecha>_<hora>`.

**No son instantáneas completas del proyecto.** Cada carpeta guarda solo los
archivos que iban a modificarse, entre 30 y 51, así que no sirven para
reconstruir el estado del sistema en esa fecha. Sirven para responder preguntas
del tipo "cómo estaba este archivo antes de la etapa 8".

## Qué se excluyó y por qué

- **Bases de datos** (`*.db`): cuatro de esas carpetas contenían copias de
  `dbhistorial.db` con datos reales de personal. No pueden versionarse. Se
  conservan fuera del repositorio, en `respaldos-datos-personal/`, junto a la
  carpeta del proyecto.
- **`__pycache__/` y `*.pyc`**: 513 archivos compilados, sin valor.
- **Archivos `Icon` de Finder**: residuos de la sincronización con iCloud.

Con esas exclusiones el material pasó de 79 MB a 6,8 MB.

## Cómo consultarla

```bash
git show respaldos-historicos:backups/<carpeta>/<archivo>
git log --all --oneline -- backups
```

A partir de aquí, el historial de versiones lo lleva Git sobre `main`. No hace
falta seguir creando carpetas de respaldo manuales.
