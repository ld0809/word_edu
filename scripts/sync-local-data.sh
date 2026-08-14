#!/usr/bin/env bash
# Sync local vocabulary data to the production persistent paths.
#
# The production app reads the vocab DB and audio from /opt/word_edu/{db,data}
# (outside the release directory, so redeploying code never clobbers them).
# This script refreshes those paths from the local machine — run it whenever the
# local vocabulary DB / audio / image manifest is re-enriched.
#
# Only read-only seed data is synced. The learning DB (runtime user data) is
# never touched.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

DEPLOY_HOST="${DEPLOY_HOST:-118.89.115.242}"
DEPLOY_USER="${DEPLOY_USER:-ubuntu}"
DEPLOY_SSH_KEY="${DEPLOY_SSH_KEY:-$HOME/.ssh/aitodo.pem}"
APP_ROOT="${APP_ROOT:-/opt/word_edu}"

VOCAB_DB="$ROOT_DIR/db/pep_senior_high_english_book1.sqlite"
AUDIO_DIR="$ROOT_DIR/data/audio"
MANIFEST="$ROOT_DIR/data/word-image-manifest.json"

DRY_RUN=false

usage() {
  cat <<EOF
Usage:
  scripts/sync-local-data.sh [options]

Options:
  --host <host>       Default: $DEPLOY_HOST
  --user <user>       Default: $DEPLOY_USER
  --ssh-key <path>    Default: $DEPLOY_SSH_KEY
  --app-root <path>   Default: $APP_ROOT
  --dry-run           Show what would be transferred
  -h, --help          Show help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --host) DEPLOY_HOST="${2:-}"; shift 2 ;;
    --user) DEPLOY_USER="${2:-}"; shift 2 ;;
    --ssh-key) DEPLOY_SSH_KEY="${2:-}"; shift 2 ;;
    --app-root) APP_ROOT="${2:-}"; shift 2 ;;
    --dry-run) DRY_RUN=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "[sync] unknown option: $1" >&2; usage; exit 1 ;;
  esac
done

if [[ ! -f "$DEPLOY_SSH_KEY" ]]; then
  echo "[sync] ssh key not found: $DEPLOY_SSH_KEY" >&2
  exit 1
fi

for path in "$VOCAB_DB" "$AUDIO_DIR" "$MANIFEST"; do
  if [[ ! -e "$path" ]]; then
    echo "[sync] missing local data: $path" >&2
    exit 1
  fi
done

SSH_OPTS=(-i "$DEPLOY_SSH_KEY" -o StrictHostKeyChecking=accept-new)
RSYNC_OPTS=(-avz --progress -e "ssh ${SSH_OPTS[*]}")
if [[ "$DRY_RUN" == true ]]; then
  RSYNC_OPTS+=(--dry-run)
fi

SSH_TARGET="${DEPLOY_USER}@${DEPLOY_HOST}"

echo "[sync] ensuring remote dirs exist under $APP_ROOT"
ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "mkdir -p '$APP_ROOT/db' '$APP_ROOT/data/audio' '$APP_ROOT/data'"

echo "[sync] vocab DB"
rsync "${RSYNC_OPTS[@]}" "$VOCAB_DB" "$SSH_TARGET:$APP_ROOT/db/"

echo "[sync] audio"
rsync "${RSYNC_OPTS[@]}" "$AUDIO_DIR/" "$SSH_TARGET:$APP_ROOT/data/audio/"

echo "[sync] image manifest"
rsync "${RSYNC_OPTS[@]}" "$MANIFEST" "$SSH_TARGET:$APP_ROOT/data/"

echo "[sync] done"