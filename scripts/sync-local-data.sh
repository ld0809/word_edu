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

VOCAB_DB="$ROOT_DIR/db/pep_senior_high_english.sqlite"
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

# "先备份，再同步" — snapshot the current production vocab DB before rsync
# overwrites it.  Keep the most recent 6 backups and prune anything older than
# 30 days.  Skip the backup when the DB file does not exist yet (first sync) or
# when running a dry run.
if [[ "$DRY_RUN" != true ]]; then
  echo "[sync] backing up current production vocab DB"
  ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "
    if [[ -f '$APP_ROOT/db/pep_senior_high_english.sqlite' ]]; then
      BACKUP_NAME=\"pep_senior_high_english.sqlite.bak.\$(date +%Y%m%d%H%M%S)\"
      cp '$APP_ROOT/db/pep_senior_high_english.sqlite' \"$APP_ROOT/db/\$BACKUP_NAME\"
      echo \"  created \$BACKUP_NAME\"
    fi
    ls -1t '$APP_ROOT/db/'pep_senior_high_english.sqlite.bak.* 2>/dev/null | tail -n +7 | xargs -r rm -f
    find '$APP_ROOT/db' -name 'pep_senior_high_english.sqlite.bak.*' -mtime +30 -delete
  "
fi

echo "[sync] vocab DB"
rsync "${RSYNC_OPTS[@]}" "$VOCAB_DB" "$SSH_TARGET:$APP_ROOT/db/"

# Post-sync integrity check: confirm the remote vocab DB is byte-identical to
# the local one (the API reads it read-only; a partial transfer would corrupt
# learning sessions).  macOS ships `shasum`, Ubuntu ships `sha256sum`.
if [[ "$DRY_RUN" != true ]]; then
  echo "[sync] verifying remote vocab DB sha256"
  LOCAL_HASH=$(shasum -a 256 "$VOCAB_DB" | awk '{print $1}')
  REMOTE_HASH=$(ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "sha256sum '$APP_ROOT/db/pep_senior_high_english.sqlite' | awk '{print \$1}'")
  if [[ "$LOCAL_HASH" != "$REMOTE_HASH" ]]; then
    echo "[sync] FATAL: remote vocab DB sha256 mismatch (local $LOCAL_HASH, remote $REMOTE_HASH)" >&2
    exit 1
  fi
  echo "[sync] DB sha256 verified ($LOCAL_HASH)"
fi

echo "[sync] audio"
rsync "${RSYNC_OPTS[@]}" "$AUDIO_DIR/" "$SSH_TARGET:$APP_ROOT/data/audio/"

echo "[sync] image manifest"
rsync "${RSYNC_OPTS[@]}" "$MANIFEST" "$SSH_TARGET:$APP_ROOT/data/"

echo "[sync] done"