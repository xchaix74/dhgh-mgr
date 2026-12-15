#!/bin/bash
# gh-dh-issues - dev.sh install
# Code in English, chat in BM.
# Usage: ./scripts/dev.sh install
# CG support: optional. If CG is healthy, use CG cache for wheels.
# If CG is down, fall back to internet. Build must PASS in both cases.

# CONFIG - EDIT ONLY THIS BLOCK
IMAGE_NAME="gh-dh-issues"
IMAGE_TAG="1.0.0"
CONTAINER_NAME="gh-dh-issues"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CG_URL="${CG_URL:-http://127.0.0.1:8440}"
CG_HEALTH_PATH="${CG_HEALTH_PATH:-/health}"
# END CONFIG - DO NOT EDIT BELOW

set -e
cd "$ROOT"

if [ "$1" != "install" ]; then
  echo "Usage: ./scripts/dev.sh install"
  exit 1
fi

echo "=== gh-dh-issues install ==="
echo "ROOT: $ROOT"
echo "IMAGE: $IMAGE_NAME:$IMAGE_TAG"

# STEP 0 - Decide CG once, lock until finish. No second decision.
CG_AVAILABLE=0
if curl -s --max-time 3 "$CG_URL$CG_HEALTH_PATH" > /dev/null 2>&1; then
  CG_AVAILABLE=1
  echo "CG: AVAILABLE at $CG_URL - using CG cache when possible"
else
  echo "CG: NOT AVAILABLE at $CG_URL - falling back to internet"
fi
echo "CG_AVAILABLE=$CG_AVAILABLE (locked)"

# STEP 1 - Backup config before build. Never overwrite directly.
cp config.yaml "config.yaml.bak.$(date +%Y%m%d_%H%M%S)"

# STEP 2 - Capture old image ID before build
OLD_IMAGE_ID="$(docker images -q "$IMAGE_NAME:$IMAGE_TAG" 2>/dev/null || true)"
echo "OLD_IMAGE_ID: ${OLD_IMAGE_ID:-none}"

# STEP 3 - CG pre-fetch (best effort only, never fail build if CG fails)
if [ "$CG_AVAILABLE" = "1" ]; then
  if [ -f "$ROOT/tools/cg-fetch.py" ]; then
    echo "CG: pre-fetch wheels via tools/cg-fetch.py (best effort)"
    python3 "$ROOT/tools/cg-fetch.py" --requirements "$ROOT/requirements.txt" || echo "CG: pre-fetch failed, continuing with internet fallback"
  else
    echo "CG: tools/cg-fetch.py not found, continuing with internet fallback"
  fi
fi

# STEP 4 - Build
docker build -t "$IMAGE_NAME:$IMAGE_TAG" -t "$IMAGE_NAME:latest" .

echo "=== BUILD DONE ==="

# STEP 5 - Prune dangling + builder cache (same as other projects)
echo "=== PRUNE DANGLING ==="
docker image prune -f --filter "dangling=true" || true
docker builder prune -f || true
if [ -n "$OLD_IMAGE_ID" ]; then
  docker rmi "$OLD_IMAGE_ID" 2>/dev/null || true
fi
echo "=== PRUNE DONE ==="

# STEP 6 - Test CLI: list + account list + health
echo "Test CLI:"
docker run --rm -v "$ROOT/config.yaml:/app/config.yaml:ro" "$IMAGE_NAME:$IMAGE_TAG" list --source all
docker run --rm -v "$ROOT/config.yaml:/app/config.yaml:ro" "$IMAGE_NAME:$IMAGE_TAG" account list
docker run --rm -v "$ROOT/config.yaml:/app/config.yaml:ro" -v "$ROOT/output:/app/output" "$IMAGE_NAME:$IMAGE_TAG" health
echo "=== INSTALL DONE ==="
echo "CG_AVAILABLE was: $CG_AVAILABLE"
