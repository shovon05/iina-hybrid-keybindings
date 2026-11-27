#!/usr/bin/env bash
# Safe installer for IINA Hybrid Keybindings (VLCPref.conf).
# Validates the config before installing into IINA's Application Support directory.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONF_NAME="VLCPref"
SOURCE_CONF="${SCRIPT_DIR}/${CONF_NAME}.conf"
VALIDATOR="${SCRIPT_DIR}/scripts/validate_conf.py"
IINA_CONF_DIR="${HOME}/Library/Application Support/com.colliderli.iina/input_conf"
TARGET_CONF="${IINA_CONF_DIR}/${CONF_NAME}.conf"
IINA_DOMAIN="com.colliderli.iina"

DRY_RUN=false
ACTIVATE=false
USE_SYMLINK=false
ACTION="install"

usage() {
  cat <<EOF
Usage: $(basename "$0") [OPTIONS]

Install ${CONF_NAME}.conf into IINA's user input_conf directory:
  ${IINA_CONF_DIR}

Options:
  --activate    Set ${CONF_NAME} as IINA's active key-binding preset
  --link        Symlink ${CONF_NAME}.conf instead of copying it
  --dry-run     Print planned actions without modifying files or defaults
  --status      Show current installation and active preset status
  --uninstall   Remove ${CONF_NAME}.conf from IINA's input_conf directory
  -h, --help    Show this help message
EOF
}

log() {
  printf '%s\n' "$*"
}

run_cmd() {
  if [[ "$DRY_RUN" == true ]]; then
    printf '[dry-run] %s\n' "$*"
  else
    "$@"
  fi
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --activate)
      ACTIVATE=true
      shift
      ;;
    --link)
      USE_SYMLINK=true
      shift
      ;;
    --dry-run)
      DRY_RUN=true
      shift
      ;;
    --status)
      ACTION="status"
      shift
      ;;
    --uninstall)
      ACTION="uninstall"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      printf 'Unknown option: %s\n\n' "$1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

show_status() {
  local active_conf="(unset)"
  if command -v defaults >/dev/null 2>&1; then
    active_conf="$(defaults read "$IINA_DOMAIN" currentInputConfigName 2>/dev/null || printf '(unset)')"
  fi
  log "Source config : ${SOURCE_CONF}"
  log "Target path   : ${TARGET_CONF}"
  log "Active preset : ${active_conf}"

  if [[ -L "$TARGET_CONF" ]]; then
    log "Install state : symlink -> $(readlink "$TARGET_CONF")"
  elif [[ -f "$TARGET_CONF" ]]; then
    if cmp -s "$SOURCE_CONF" "$TARGET_CONF"; then
      log "Install state : installed (up to date)"
    else
      log "Install state : installed (differs from repo)"
    fi
  else
    log "Install state : not installed"
  fi
}

if [[ "$ACTION" == "status" ]]; then
  show_status
  exit 0
fi

if [[ "$ACTION" == "uninstall" ]]; then
  if [[ -e "$TARGET_CONF" || -L "$TARGET_CONF" ]]; then
    run_cmd rm -f "$TARGET_CONF"
    log "Removed ${TARGET_CONF}"
  else
    log "Nothing to uninstall at ${TARGET_CONF}"
  fi
  exit 0
fi

# Preflight validation
if [[ ! -f "$SOURCE_CONF" ]]; then
  printf 'ERROR: Missing config file: %s\n' "$SOURCE_CONF" >&2
  exit 1
fi

if command -v python3 >/dev/null 2>&1 && [[ -f "$VALIDATOR" ]]; then
  python3 "$VALIDATOR" "$SOURCE_CONF"
fi

run_cmd mkdir -p "$IINA_CONF_DIR"

# Back up any existing regular file whose contents differ from the repo copy
if [[ -f "$TARGET_CONF" && ! -L "$TARGET_CONF" ]] && ! cmp -s "$SOURCE_CONF" "$TARGET_CONF"; then
  backup_dir="${IINA_CONF_DIR}/.backups"
  backup_path="${backup_dir}/${CONF_NAME}.conf.bak.$(date +%Y%m%d%H%M%S)"
  log "Backing up existing config to ${backup_path}"
  run_cmd mkdir -p "$backup_dir"
  run_cmd cp "$TARGET_CONF" "$backup_path"
fi

if [[ "$USE_SYMLINK" == true ]]; then
  run_cmd ln -sfn "$SOURCE_CONF" "$TARGET_CONF"
  log "Symlinked ${TARGET_CONF} -> ${SOURCE_CONF}"
else
  run_cmd cp "$SOURCE_CONF" "$TARGET_CONF"
  log "Installed ${TARGET_CONF}"
fi

if [[ "$ACTIVATE" == true ]]; then
  if command -v defaults >/dev/null 2>&1; then
    run_cmd defaults write "$IINA_DOMAIN" currentInputConfigName -string "$CONF_NAME"
    log "Activated '${CONF_NAME}' in IINA preferences (restart IINA if running)."
  else
    printf 'WARNING: macOS `defaults` command not found; select %s manually in IINA Settings.\n' "$CONF_NAME" >&2
  fi
fi
