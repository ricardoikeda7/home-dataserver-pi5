#!/usr/bin/env bash
#
# Daily snapshots of Disco1 to Disco2 using rsync --link-dest.
# Unchanged files are shared between snapshots via hard links, so each extra
# day costs only the size of what actually changed.
#
set -euo pipefail

# ---------------------------------------------------------------- configuration
ORIGEM="/srv/nas/disco1/"
DESTINO="/srv/nas/disco2/backup-disco1"
LOG="/var/log/backup-disco1.log"
MANTER=30            # how many daily snapshots to keep
MIN_LIVRE_GB=50      # abort if the destination has less free space than this
# -----------------------------------------------------------------------------

log() { echo "$(date -Is) $*" >> "$LOG"; }

# --- guards: never write into an empty mount point ---------------------------
mountpoint -q /srv/nas/disco1 || { log "ERROR: /srv/nas/disco1 not mounted. Aborting."; exit 1; }
mountpoint -q /srv/nas/disco2 || { log "ERROR: /srv/nas/disco2 not mounted. Aborting."; exit 1; }

mkdir -p "$DESTINO"

LIVRE_GB=$(df -BG --output=avail /srv/nas/disco2 | tail -1 | tr -dc '0-9')
if (( LIVRE_GB < MIN_LIVRE_GB )); then
    log "ERROR: only ${LIVRE_GB}GB free on Disco2 (minimum ${MIN_LIVRE_GB}GB). Aborting."
    exit 1
fi

# --- find the most recent snapshot to use as a hard-link reference -----------
HOJE="$(date +%F)"
PARCIAL="$DESTINO/.incompleto"
FINAL="$DESTINO/$HOJE"

mapfile -t SNAPS < <(find "$DESTINO" -mindepth 1 -maxdepth 1 -type d -name '20*' | sort)

LINK=()
if (( ${#SNAPS[@]} > 0 )); then
    LINK=(--link-dest="${SNAPS[-1]}")
    log "hard-link reference: ${SNAPS[-1]}"
else
    log "no previous snapshot found - this will be a full copy"
fi

# --- copy into a temporary directory first -----------------------------------
# Only promoted to a real snapshot if rsync finishes cleanly, so an interrupted
# run never becomes the reference for the next one.
rm -rf "$PARCIAL"
mkdir -p "$PARCIAL"

log "--- start ---"

RC=0
rsync -aAX --numeric-ids \
      --exclude='lost+found' \
      --exclude='.recycle/' \
      "${LINK[@]}" \
      "$ORIGEM" "$PARCIAL/" >> "$LOG" 2>&1 || RC=$?

# 24 = "files vanished during copy", normal and harmless
if (( RC != 0 && RC != 24 )); then
    log "ERROR: rsync exited with code $RC. Partial snapshot discarded."
    exit "$RC"
fi

rm -rf "$FINAL"
mv "$PARCIAL" "$FINAL"
log "--- done: snapshot $HOJE complete ---"

# --- prune: keep only the N most recent --------------------------------------
mapfile -t SNAPS < <(find "$DESTINO" -mindepth 1 -maxdepth 1 -type d -name '20*' | sort)
TOTAL=${#SNAPS[@]}

if (( TOTAL > MANTER )); then
    for (( i = 0; i < TOTAL - MANTER; i++ )); do
        log "removing old snapshot: ${SNAPS[i]}"
        rm -rf "${SNAPS[i]}"
    done
fi

log "snapshots kept: $(( TOTAL > MANTER ? MANTER : TOTAL ))"
