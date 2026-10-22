#!/usr/bin/env bash
set -euo pipefail

PACK_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPLY=0
INSTALL_GLOBAL=0
PROJECT_DIR=""

usage() {
  cat <<'EOF'
Uso: bash install.sh [--global] [--project RUTA] [--apply]

Sin --apply: muestra cambios y conflictos. Nunca sobrescribe archivos distintos.
--global instala solo los cuatro agentes genéricos en ~/.codex/agents y ~/.claude/agents.
--project RUTA añade los cuatro agentes del proyecto y las instrucciones al repositorio.
EOF
}

while (($#)); do
  case "$1" in
    --global) INSTALL_GLOBAL=1; shift ;;
    --project)
      if (($# < 2)); then usage >&2; exit 2; fi
      PROJECT_DIR="$2"; shift 2 ;;
    --apply) APPLY=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) printf 'Argumento desconocido: %s\n' "$1" >&2; usage >&2; exit 2 ;;
  esac
done

if ((INSTALL_GLOBAL == 0)) && [[ -z "$PROJECT_DIR" ]]; then
  usage >&2; exit 2
fi
if [[ -n "$PROJECT_DIR" ]]; then
  if [[ ! -d "$PROJECT_DIR" ]]; then
    printf 'No existe el proyecto: %s\n' "$PROJECT_DIR" >&2; exit 2
  fi
  PROJECT_DIR="$(cd "$PROJECT_DIR" && pwd)"
fi

# Realizar toda la comprobación antes de copiar el primer archivo.
MANIFEST="$(mktemp)"
trap 'rm -f "$MANIFEST"' EXIT
if ((INSTALL_GLOBAL)); then
  while IFS= read -r -d '' file; do
    rel="${file#"$PACK_DIR/global/codex/"}"
    printf '%s\0%s\0' "$file" "$HOME/.codex/$rel" >> "$MANIFEST"
  done < <(find "$PACK_DIR/global/codex" -type f -print0)
  while IFS= read -r -d '' file; do
    rel="${file#"$PACK_DIR/global/claude/"}"
    printf '%s\0%s\0' "$file" "$HOME/.claude/$rel" >> "$MANIFEST"
  done < <(find "$PACK_DIR/global/claude" -type f -print0)
fi
if [[ -n "$PROJECT_DIR" ]]; then
  while IFS= read -r -d '' file; do
    rel="${file#"$PACK_DIR/project/"}"
    printf '%s\0%s\0' "$file" "$PROJECT_DIR/$rel" >> "$MANIFEST"
  done < <(find "$PACK_DIR/project" -type f -print0)
fi

conflicts=0
while IFS= read -r -d '' source && IFS= read -r -d '' target; do
  if [[ -e "$target" || -L "$target" ]]; then
    if [[ -f "$target" && ! -L "$target" ]] && cmp -s "$source" "$target"; then
      printf 'IGUAL    %s\n' "$target"
    else
      printf 'CONFLICTO %s\n' "$target" >&2
      conflicts=$((conflicts + 1))
    fi
  else
    printf 'NUEVO    %s\n' "$target"
  fi
done < "$MANIFEST"
if ((conflicts)); then
  printf 'Abortado: %d conflicto(s). Fusiona los archivos existentes manualmente.\n' "$conflicts" >&2
  exit 3
fi
if ((APPLY == 0)); then
  printf 'Vista previa. Para copiar, repite con --apply.\n'
  exit 0
fi

while IFS= read -r -d '' source && IFS= read -r -d '' target; do
  if [[ ! -e "$target" ]]; then
    mkdir -p "$(dirname "$target")"
    cp -p "$source" "$target"
  fi
done < "$MANIFEST"
printf 'Instalación terminada. Revisa las instrucciones y trabaja primero en D0.\n'
