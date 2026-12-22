#!/usr/bin/env bash
# Restore a snapshot to a NEW volume for a drill (Chapter 23).
# Usage: ./restore.sh open-webui-YYYY-MM-DD.tar.gz [volume-name]
# Verifies the .sha256 checksum written by backup.sh before restoring,
# refuses an existing target volume, and resets ownership inside the
# restored volume to the container user (root by default; set
# OPEN_WEBUI_UID / OPEN_WEBUI_GID if you run Open WebUI non-root).
set -euo pipefail
ARCHIVE=${1:?usage: restore.sh ARCHIVE [VOLUME]}
VOLUME=${2:-open-webui-drill}
UID_=${OPEN_WEBUI_UID:-0}
GID_=${OPEN_WEBUI_GID:-0}

test -s "$ARCHIVE" || { echo "Refusing: archive $ARCHIVE missing or empty." >&2; exit 1; }
CHECKSUM="${ARCHIVE%.tar.gz}.sha256"
if [ -f "$CHECKSUM" ]; then
  (cd "$(dirname "$ARCHIVE")" && sha256sum -c "$(basename "$CHECKSUM")") || {
    echo "Refusing: checksum mismatch for $ARCHIVE." >&2
    echo "The archive is corrupt or was modified. Do not restore it." >&2
    exit 1
  }
elif [ "${ALLOW_NO_CHECKSUM:-0}" = 1 ]; then
  echo "WARNING: no $CHECKSUM; restoring unverified (ALLOW_NO_CHECKSUM=1)." >&2
else
  echo "Refusing: no checksum file $CHECKSUM." >&2
  echo "backup.sh writes one beside every archive. If this archive" >&2
  echo "predates that, verify it another way, then re-run with" >&2
  echo "ALLOW_NO_CHECKSUM=1." >&2
  exit 1
fi

if docker volume inspect "$VOLUME" >/dev/null 2>&1; then
  echo "Refusing: volume $VOLUME already exists. Pick a new name." >&2
  exit 1
fi
docker volume create "$VOLUME"
CREATED=1
cleanup_failed_restore() {
  # Remove only the half-filled volume this run created, so a retry
  # is not blocked by its own wreckage. Never touches other volumes.
  if [ "${CREATED:-0}" = 1 ]; then
    echo "Restore failed: removing half-filled volume $VOLUME." >&2
    echo "Fix the cause and re-run; no other volume was touched." >&2
    docker volume rm "$VOLUME" >/dev/null 2>&1 || \
      echo "WARNING: could not remove $VOLUME; remove it manually." >&2
    CREATED=0
  fi
}
trap cleanup_failed_restore EXIT INT TERM
docker run --rm -v "$VOLUME":/data \
  -v "$(cd "$(dirname "$ARCHIVE")" && pwd)":/backup:ro \
  alpine tar xzf "/backup/$(basename "$ARCHIVE")" -C /data
# Restore ownership for the container user, then prove data arrived.
docker run --rm -v "$VOLUME":/data alpine \
  sh -c "chown -R ${UID_}:${GID_} /data && test -n \"\$(ls -A /data)\""
CREATED=0
trap - EXIT INT TERM
echo "Restored to volume $VOLUME (ownership ${UID_}:${GID_})."
echo "Next: start docker-compose.drill.yml (see its header), log in on"
echo "http://127.0.0.1:3001, open an old chat, ask one known question."
