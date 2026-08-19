#!/usr/bin/env bash
# Roll back the production deployment to a previous release.
#
# Switches the /opt/word_edu/current symlink to an earlier release (the most
# recent one before the current, or a specific --target), restarts the pm2 app
# with that release's own .env, and probes health; if the probe fails the
# previous current is restored. Mirrors scripts/deploy-release.sh's conventions.
#
# Persistent data is NOT touched: the vocab DB at /opt/word_edu/db and the
# learning DB are outside the release, and older releases tolerate the newer
# vocabulary tables (the service guards missing memory-aid tables). Use
# scripts/sync-local-data.sh (with its built-in backups) if you ever need to
# revert the vocabulary DB itself.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

DEPLOY_HOST="${DEPLOY_HOST:-118.89.115.242}"
DEPLOY_USER="${DEPLOY_USER:-ubuntu}"
DEPLOY_SSH_KEY="${DEPLOY_SSH_KEY:-$HOME/.ssh/aitodo.pem}"
APP_ROOT="${APP_ROOT:-/opt/word_edu}"
PM2_APP="${PM2_APP:-word-edu-backend}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:3001/api/auth/me}"
HEALTH_RETRIES="${HEALTH_RETRIES:-20}"
HEALTH_INTERVAL="${HEALTH_INTERVAL:-1}"
TARGET_RELEASE=""
DRY_RUN=false

usage() {
  cat <<EOF
Usage:
  scripts/rollback-release.sh [options]

Options:
  --host <host>             Default: $DEPLOY_HOST
  --user <user>             Default: $DEPLOY_USER
  --ssh-key <path>          Default: $DEPLOY_SSH_KEY
  --app-root <path>         Default: $APP_ROOT
  --pm2-app <name>          Default: $PM2_APP
  --health-url <url>        Default: $HEALTH_URL
  --target <release>        Release directory name or absolute path to roll
                            back to (default: the release before the current)
  --dry-run                 Resolve and print the target without switching
  -h, --help                Show help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --host) DEPLOY_HOST="${2:-}"; shift 2 ;;
    --user) DEPLOY_USER="${2:-}"; shift 2 ;;
    --ssh-key) DEPLOY_SSH_KEY="${2:-}"; shift 2 ;;
    --app-root) APP_ROOT="${2:-}"; shift 2 ;;
    --pm2-app) PM2_APP="${2:-}"; shift 2 ;;
    --health-url) HEALTH_URL="${2:-}"; shift 2 ;;
    --target) TARGET_RELEASE="${2:-}"; shift 2 ;;
    --dry-run) DRY_RUN=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "[rollback] unknown option: $1" >&2; usage; exit 1 ;;
  esac
done

if [[ ! -f "$DEPLOY_SSH_KEY" ]]; then
  echo "[rollback] ssh key not found: $DEPLOY_SSH_KEY" >&2
  exit 1
fi

if [[ "$DRY_RUN" == true ]]; then
  echo "[rollback] dry-run"
fi

SSH_TARGET="${DEPLOY_USER}@${DEPLOY_HOST}"
SSH_OPTS=(-i "$DEPLOY_SSH_KEY" -o StrictHostKeyChecking=accept-new)

ssh "${SSH_OPTS[@]}" "$SSH_TARGET" \
  "sudo -n env APP_ROOT='$APP_ROOT' PM2_APP='$PM2_APP' HEALTH_URL='$HEALTH_URL' HEALTH_RETRIES='$HEALTH_RETRIES' HEALTH_INTERVAL='$HEALTH_INTERVAL' TARGET_RELEASE='$TARGET_RELEASE' DRY_RUN='$DRY_RUN' bash -s" <<'REMOTE'
set -euo pipefail

RELEASES_DIR="$APP_ROOT/releases"
CURRENT_LINK="$APP_ROOT/current"

if [[ ! -L "$CURRENT_LINK" ]]; then
  echo "[rollback] no current symlink at $CURRENT_LINK" >&2
  exit 1
fi
CURRENT="$(readlink -f "$CURRENT_LINK")"

# Resolve the target: explicit --target (name or absolute path), otherwise the
# most recent release that is not the current one (release dirs are named with
# UTC timestamps, so lexicographic order equals chronological order).
TARGET="$TARGET_RELEASE"
if [[ -z "$TARGET" ]]; then
  TARGET="$(ls -1d "$RELEASES_DIR"/*/ 2>/dev/null | sort -r | while read -r d; do
    r="${d%/}"
    [[ "$r" != "$CURRENT" ]] && { echo "$r"; break; }
  done)"
fi
if [[ -n "$TARGET" && "$TARGET" != /* ]]; then
  TARGET="$RELEASES_DIR/$TARGET"
fi

if [[ -z "$TARGET" || ! -d "$TARGET" ]]; then
  echo "[rollback] target release not found: ${TARGET:-<auto>} (releases under $RELEASES_DIR)" >&2
  exit 1
fi
if [[ "$TARGET" == "$CURRENT" ]]; then
  echo "[rollback] target is already the current release: $CURRENT" >&2
  exit 1
fi

echo "[rollback] current=$CURRENT"
echo "[rollback] target =$TARGET"

if [[ "$DRY_RUN" == true ]]; then
  echo "[rollback] dry-run: not switching or restarting"
  exit 0
fi

ln -sfn "$TARGET" "$CURRENT_LINK"
echo "[rollback] current symlink switched"

if pm2 describe "$PM2_APP" >/dev/null 2>&1; then
  pm2 restart "$PM2_APP" --update-env
else
  echo "[rollback] pm2 app not found: $PM2_APP" >&2
  ln -sfn "$CURRENT" "$CURRENT_LINK"
  exit 1
fi
pm2 save

echo "[rollback] health check: $HEALTH_URL"
HEALTH_OK=0
for _ in $(seq 1 "$HEALTH_RETRIES"); do
  CODE="$(curl -s -o /dev/null -w '%{http_code}' "$HEALTH_URL" 2>/dev/null || true)"
  if [[ "$CODE" != "000" && -n "$CODE" ]]; then
    HEALTH_OK=1
    echo "[rollback] health responded with HTTP $CODE"
    break
  fi
  sleep "$HEALTH_INTERVAL"
done

if [[ "$HEALTH_OK" -ne 1 ]]; then
  echo "[rollback] health check failed, restoring $CURRENT" >&2
  ln -sfn "$CURRENT" "$CURRENT_LINK"
  pm2 restart "$PM2_APP" --update-env || true
  pm2 save || true
  exit 1
fi

echo "[rollback] success"
echo "[rollback] current=$(readlink -f "$CURRENT_LINK")"
REMOTE
