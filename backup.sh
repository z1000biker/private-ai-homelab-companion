#!/usr/bin/env bash
# Snapshot the Open WebUI volume with writes stopped (Chapter 23).
# The volume name is explicit in docker-compose.yml (name: open-webui-data),
# so it does not acquire a Compose project prefix. This script still
# verifies the volume exists and is non-empty before archiving: mounting
# a non-existent volume name would silently create an empty one.
set -euo pipefail
cd "$(dirname "$0")/../ch12-compose" 2>/dev/null || cd ~/ai-homelab
VOLUME=${VOLUME:-open-webui-data}
STAMP=$(date +%F-%H%M)
ARCHIVE="open-webui-${STAMP}.tar.gz"

if ! docker volume inspect "$VOLUME" >/dev/null 2>&1; then
  echo "Refusing: volume $VOLUME does not exist." >&2
  echo "Check 'docker volume ls'. If your volume has a project prefix" >&2
  echo "(for example ch12-compose_open-webui-data), add explicit volume" >&2
  echo "names to docker-compose.yml as Chapter 12 shows, or set" >&2
  echo "VOLUME=<actual-name> for this run." >&2
  exit 1
fi
if ! docker run --rm -v "$VOLUME:/data:ro" alpine \
      sh -c 'test -n "$(ls -A /data)"'; then
  echo "Refusing: volume $VOLUME exists but is empty." >&2
  echo "Archiving it would produce a valid-looking empty backup." >&2
  exit 1
fi

STOPPED=0
PARTIAL="${ARCHIVE}.partial"
cleanup() {
  # A failed run must never destroy the last good archive: tar writes
  # only to .partial, renamed to the final name on success alone.
  rm -f "$PARTIAL"
  if [ "$STOPPED" = 1 ]; then
    docker compose start open-webui || \
      echo "WARNING: could not restart open-webui; start it manually." >&2
    STOPPED=0
  fi
}
trap cleanup EXIT INT TERM

docker compose stop open-webui
STOPPED=1
docker run --rm -v "$VOLUME:/data:ro" -v "$PWD":/backup \
  alpine tar czf "/backup/${PARTIAL}" -C /data .
test -s "$PARTIAL"
mv "$PARTIAL" "$ARCHIVE"
sha256sum "$ARCHIVE" > "open-webui-${STAMP}.sha256"
cleanup
trap - EXIT INT TERM
ls -lh "$ARCHIVE"
echo "Backup written: $ARCHIVE (volume $VOLUME)"
