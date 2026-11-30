#!/usr/bin/env bash
#
# Logical backup of the PostgreSQL database, WITHOUT stopping the service.
# Writes a dated .sql dump onto Disco1, where the daily rsync snapshot
# (backup-disco1.sh) then carries it to Disco2 with 30-day history.
#
# Scheduled a little before the rsync run, e.g. in the root crontab:
#   30 2 * * * /usr/bin/flock -n /var/lock/backup-postgres.lock /opt/backup-postgres.sh
#    0 3 * * * /usr/bin/flock -n /var/lock/backup-disco1.lock   /opt/backup-disco1.sh
#
set -euo pipefail

DESTINO="/srv/nas/disco1/backups/postgres"
COMPOSE_DIR="/home/$(logname)/datascience"   # folder holding docker-compose.yml
DB="datascience"
LOG="/var/log/backup-postgres.log"
MANTER=7                                      # keep the 7 most recent dumps here

log() { echo "$(date -Is) $*" >> "$LOG"; }

mountpoint -q /srv/nas/disco1 || { log "ERROR: Disco1 not mounted. Aborting."; exit 1; }
mkdir -p "$DESTINO"
HOJE="$(date +%F)"
DUMP="$DESTINO/${DB}_${HOJE}.sql"

log "--- start ---"
cd "$COMPOSE_DIR"

# pg_dump runs inside the container, as the postgres user, with the service live.
# `postgres` is the compose SERVICE name in docker-compose.yml.
if docker compose exec -T -u postgres postgres pg_dump -U datauser -d "$DB" > "$DUMP.parcial" 2>> "$LOG"; then
    mv "$DUMP.parcial" "$DUMP"
    log "dump complete ($(du -h "$DUMP" | cut -f1))"
else
    rm -f "$DUMP.parcial"
    log "ERROR: pg_dump failed. Aborting."
    exit 1
fi

# prune old dumps (the 30-day history lives on Disco2 via rsync)
mapfile -t ARQS < <(find "$DESTINO" -maxdepth 1 -name "${DB}_*.sql" | sort)
TOTAL=${#ARQS[@]}
if (( TOTAL > MANTER )); then
    for (( i = 0; i < TOTAL - MANTER; i++ )); do
        log "removing old dump: ${ARQS[i]}"
        rm -f "${ARQS[i]}"
    done
fi

log "--- done: backup $HOJE complete ---"
