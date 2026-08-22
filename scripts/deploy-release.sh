#!/usr/bin/env bash
# Deploy gaozhong_english to the production server.
#
# Pattern (mirrors the aitodo project's release-symlink + pm2 flow, adapted to
# rsync the working tree from the local machine instead of pulling a GitHub
# codeload tarball, which is unreliable from CN networks): push to origin, then
# rsync the local tree into /opt/word_edu/releases/<ts>, reuse node_modules when
# package.json version is unchanged, build server + frontend, point the
# `current` symlink at the new release, restart the pm2 app, and probe health.
#
# Persistent data (databases, audio, the production .env) lives OUTSIDE the
# release directory under /opt/word_edu/{db,data,configs_backup} and is never
# touched by this script. Use scripts/sync-local-data.sh to refresh vocab DB /
# audio from the local machine.
#
# /data/ is excluded from the rsync below, so the server would resolve the
# image manifest (data/word-image-manifest.json) to a missing path inside the
# release. Each release therefore gets a `data` symlink -> $APP_ROOT/data so
# workspaceRoot-relative reads keep working; AUDIO_ROOT in the production .env
# already points audio outside the release.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

DEPLOY_HOST="${DEPLOY_HOST:-118.89.115.242}"
DEPLOY_USER="${DEPLOY_USER:-ubuntu}"
DEPLOY_SSH_KEY="${DEPLOY_SSH_KEY:-$HOME/.ssh/aitodo.pem}"
DEPLOY_REPO_URL="${DEPLOY_REPO_URL:-https://github.com/ld0809/word_edu.git}"
DEPLOY_BRANCH="${DEPLOY_BRANCH:-main}"
APP_ROOT="${APP_ROOT:-/opt/word_edu}"
PM2_APP="${PM2_APP:-word-edu-backend}"
HEALTH_URL="${HEALTH_URL:-http://127.0.0.1:3001/api/auth/me}"
HEALTH_RETRIES="${HEALTH_RETRIES:-20}"
HEALTH_INTERVAL="${HEALTH_INTERVAL:-1}"
CONFIG_BACKUP_DIR="${CONFIG_BACKUP_DIR:-$APP_ROOT/configs_backup}"
ENV_BACKUP_PATH="${ENV_BACKUP_PATH:-$CONFIG_BACKUP_DIR/.env}"

SKIP_PUSH=false
DRY_RUN=false

usage() {
  cat <<EOF
Usage:
  scripts/deploy-release.sh [options]

Options:
  --host <host>             Default: $DEPLOY_HOST
  --user <user>             Default: $DEPLOY_USER
  --ssh-key <path>          Default: $DEPLOY_SSH_KEY
  --repo <git_url>          Default: $DEPLOY_REPO_URL
  --branch <branch>         Default: $DEPLOY_BRANCH
  --app-root <path>         Default: $APP_ROOT
  --pm2-app <name>          Default: $PM2_APP
  --health-url <url>        Default: $HEALTH_URL
  --env-backup <path>       Default: $ENV_BACKUP_PATH
  --skip-push               Do not run local git push
  --dry-run                 Print resolved parameters only
  -h, --help                Show help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --host) DEPLOY_HOST="${2:-}"; shift 2 ;;
    --user) DEPLOY_USER="${2:-}"; shift 2 ;;
    --ssh-key) DEPLOY_SSH_KEY="${2:-}"; shift 2 ;;
    --repo) DEPLOY_REPO_URL="${2:-}"; shift 2 ;;
    --branch) DEPLOY_BRANCH="${2:-}"; shift 2 ;;
    --app-root) APP_ROOT="${2:-}"; shift 2 ;;
    --pm2-app) PM2_APP="${2:-}"; shift 2 ;;
    --health-url) HEALTH_URL="${2:-}"; shift 2 ;;
    --env-backup) ENV_BACKUP_PATH="${2:-}"; shift 2 ;;
    --skip-push) SKIP_PUSH=true; shift ;;
    --dry-run) DRY_RUN=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "[deploy] unknown option: $1" >&2; usage; exit 1 ;;
  esac
done

if [[ ! -f "$DEPLOY_SSH_KEY" ]]; then
  echo "[deploy] ssh key not found: $DEPLOY_SSH_KEY" >&2
  exit 1
fi

if [[ "$DRY_RUN" == true ]]; then
  echo "[deploy] dry-run"
  echo "  host:        $DEPLOY_HOST"
  echo "  user:        $DEPLOY_USER"
  echo "  ssh_key:     $DEPLOY_SSH_KEY"
  echo "  repo_url:    $DEPLOY_REPO_URL"
  echo "  branch:      $DEPLOY_BRANCH"
  echo "  app_root:    $APP_ROOT"
  echo "  pm2_app:     $PM2_APP"
  echo "  health_url:  $HEALTH_URL"
  echo "  env_backup:  $ENV_BACKUP_PATH"
  echo "  skip_push:   $SKIP_PUSH"
  exit 0
fi

cd "$ROOT_DIR"

LOCAL_SHA="$(git rev-parse --short HEAD)"
echo "[deploy] local_sha=$LOCAL_SHA"

if [[ "$SKIP_PUSH" != true ]]; then
  echo "[deploy] pushing branch: $DEPLOY_BRANCH"
  git push origin "HEAD:$DEPLOY_BRANCH"
fi

SSH_TARGET="${DEPLOY_USER}@${DEPLOY_HOST}"
SSH_OPTS=(-i "$DEPLOY_SSH_KEY" -o StrictHostKeyChecking=accept-new)
echo "[deploy] target=$SSH_TARGET"

TS="$(date -u +%Y%m%dT%H%M%SZ)"
NEW_RELEASE="$APP_ROOT/releases/$TS"
echo "[deploy] new_release=$NEW_RELEASE"

# Transfer the working tree from the local machine to the server via rsync.
# The local tree is the source of truth that was just pushed; rsync avoids
# depending on GitHub codeload (unreliable from CN networks). Deps, build
# output, secrets, operational state and the persistent db/data dirs are
# excluded - the server builds its own node_modules/dist, and runtime data
# lives under /opt/word_edu/{db,data} outside the release.
#
# Incremental transfer: when a previous release exists, pass it as rsync
# --link-dest so unchanged files (the ~640M of word images etc.) are
# hard-linked on the server instead of re-transferred; only changed files
# go over the wire. Releases are treated as read-only after build, so
# sharing inodes across releases is safe.
echo "[deploy] rsync local tree -> $SSH_TARGET:$NEW_RELEASE"
ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "mkdir -p '$NEW_RELEASE'"
LINK_DEST_ARGS=()
PREV_RELEASE_FOR_LINK="$(ssh "${SSH_OPTS[@]}" "$SSH_TARGET" "readlink -f '$APP_ROOT/current' 2>/dev/null || true")"
if [[ -n "$PREV_RELEASE_FOR_LINK" && "$PREV_RELEASE_FOR_LINK" != "$NEW_RELEASE" ]]; then
  echo "[deploy] link-dest=$PREV_RELEASE_FOR_LINK (unchanged files hard-linked server-side)"
  LINK_DEST_ARGS=(--link-dest="$PREV_RELEASE_FOR_LINK")
else
  echo "[deploy] no previous release; full transfer"
fi
rsync -az --delete \
  ${LINK_DEST_ARGS[@]+"${LINK_DEST_ARGS[@]}"} \
  --include '.env.example' \
  --exclude '.env' \
  --exclude '.env.*' \
  --exclude '.git/' \
  --exclude 'node_modules/' \
  --exclude '/dist/' \
  --exclude '/dist-server/' \
  --exclude '.omc/' \
  --exclude 'artifacts/' \
  --exclude '/db/' \
  --exclude '/data/' \
  --exclude '*.tsbuildinfo' \
  --exclude '.DS_Store' \
  -e "ssh ${SSH_OPTS[*]}" \
  "$ROOT_DIR/" "$SSH_TARGET:$NEW_RELEASE/"

ssh "${SSH_OPTS[@]}" "$SSH_TARGET" \
  "sudo -n env APP_ROOT='$APP_ROOT' TS='$TS' PM2_APP='$PM2_APP' HEALTH_URL='$HEALTH_URL' HEALTH_RETRIES='$HEALTH_RETRIES' HEALTH_INTERVAL='$HEALTH_INTERVAL' ENV_BACKUP_PATH='$ENV_BACKUP_PATH' bash -s" <<'REMOTE'
set -euo pipefail

command -v node >/dev/null 2>&1
command -v npm >/dev/null 2>&1
command -v pm2 >/dev/null 2>&1
command -v curl >/dev/null 2>&1

RELEASES_DIR="$APP_ROOT/releases"
CURRENT_LINK="$APP_ROOT/current"
NEW_RELEASE="$RELEASES_DIR/$TS"
PREV_RELEASE=""

if [[ -L "$CURRENT_LINK" ]]; then
  PREV_RELEASE="$(readlink -f "$CURRENT_LINK" || true)"
fi

mkdir -p "$RELEASES_DIR"

# Place the production .env (single root-level env for this project).
if [[ -f "$ENV_BACKUP_PATH" ]]; then
  echo "[deploy] use env backup: $ENV_BACKUP_PATH"
  cp "$ENV_BACKUP_PATH" "$NEW_RELEASE/.env"
elif [[ -n "$PREV_RELEASE" && -f "$PREV_RELEASE/.env" ]]; then
  echo "[deploy] reuse env from previous release"
  cp "$PREV_RELEASE/.env" "$NEW_RELEASE/.env"
else
  echo "[deploy] no production .env found at $ENV_BACKUP_PATH; configure it first" >&2
  exit 1
fi

read_package_version() {
  local package_json="$1"
  [[ -f "$package_json" ]] || { echo ""; return; }
  node -e 'const fs=require("fs");try{process.stdout.write(String(JSON.parse(fs.readFileSync(process.argv[1],"utf8")).version??""))}catch{process.stdout.write("")}' "$package_json"
}

NODE_MODULES_REUSED=0
if [[ -n "$PREV_RELEASE" && -d "$PREV_RELEASE/node_modules" ]]; then
  prev_version="$(read_package_version "$PREV_RELEASE/package.json")"
  new_version="$(read_package_version "$NEW_RELEASE/package.json")"
  if [[ -n "$prev_version" && -n "$new_version" && "$prev_version" == "$new_version" ]]; then
    echo "[deploy] reuse node_modules (version=$new_version)"
    cp -a "$PREV_RELEASE/node_modules" "$NEW_RELEASE/node_modules"
    NODE_MODULES_REUSED=1
  fi
fi

echo "[deploy] build"
cd "$NEW_RELEASE"
if [[ "$NODE_MODULES_REUSED" -eq 1 ]]; then
  echo "[deploy] skip npm ci (reused node_modules)"
else
  npm ci --no-audit --no-fund
fi
npm run build:server
npm run build

# Generate SEO static pages (dist/words/<id>/index.html, sitemap.xml, robots.txt).
# The vocabulary DB lives outside the release (per VOCABULARY_DB_PATH in .env);
# the site base URL follows FRONTEND_ORIGIN.
SEO_VOCAB_DB="$(grep -E '^VOCABULARY_DB_PATH=' .env | head -1 | cut -d= -f2- | tr -d '"' | tr -d "\r" || true)"
SEO_BASE_URL="$(grep -E '^FRONTEND_ORIGIN=' .env | head -1 | cut -d= -f2- | tr -d '"' | tr -d "\r" || true)"
if [[ -n "$SEO_VOCAB_DB" ]]; then
  export VOCABULARY_DB_PATH="$SEO_VOCAB_DB"
fi
if [[ -n "$SEO_BASE_URL" ]]; then
  export SITE_BASE_URL="$SEO_BASE_URL"
fi
echo "[deploy] build:seo (vocab_db=${SEO_VOCAB_DB:-default}, base_url=${SEO_BASE_URL:-default})"
npm run build:seo

ln -sfn "$NEW_RELEASE" "$CURRENT_LINK"

# Bind persistent data into the release so workspaceRoot-relative reads (the
# image manifest at data/word-image-manifest.json) resolve to the shared
# /opt/word_edu/data directory; /data/ is excluded from rsync above.
ln -sfn "$APP_ROOT/data" "$NEW_RELEASE/data"

if pm2 describe "$PM2_APP" >/dev/null 2>&1; then
  pm2 restart "$PM2_APP" --update-env
else
  pm2 start dist-server/main.js --name "$PM2_APP" --cwd "$APP_ROOT/current"
fi
pm2 save

echo "[deploy] health check: $HEALTH_URL"
HEALTH_OK=0
for _ in $(seq 1 "$HEALTH_RETRIES"); do
  CODE="$(curl -s -o /dev/null -w '%{http_code}' "$HEALTH_URL" 2>/dev/null || true)"
  # /api/auth/me returns 401 when unauthenticated; any HTTP response (not 000)
  # means the server is up and answering.
  if [[ "$CODE" != "000" && -n "$CODE" ]]; then
    HEALTH_OK=1
    echo "[deploy] health responded with HTTP $CODE"
    break
  fi
  sleep "$HEALTH_INTERVAL"
done

if [[ "$HEALTH_OK" -ne 1 ]]; then
  echo "[deploy] health check failed, start rollback" >&2
  if [[ -n "$PREV_RELEASE" && -d "$PREV_RELEASE" ]]; then
    ln -sfn "$PREV_RELEASE" "$CURRENT_LINK"
    pm2 restart "$PM2_APP" --update-env || true
    pm2 save || true
    echo "[deploy] rolled back to: $PREV_RELEASE" >&2
  fi
  exit 1
fi

echo "[deploy] success"
echo "[deploy] current=$(readlink -f "$CURRENT_LINK")"
REMOTE