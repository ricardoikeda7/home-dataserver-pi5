# Backup strategy

A simple, verifiable **3-2-1-minded** setup, built on the two dock disks.

## The idea

| Layer | What | How |
|---|---|---|
| **Data** | Everything on Disco1 (Samba files + database dumps) | lives on Disco1 |
| **Copy** | Full snapshot of Disco1 | `backup-disco1.sh` → Disco2, daily 03:00, 30-day history |
| **Database** | Logical dump of PostgreSQL | `backup-postgres.sh` → Disco1, daily 02:30 |

The database doesn't live on Disco1 — it sits inside a Docker volume. So `backup-postgres.sh` runs `pg_dump` **without stopping the service**, writes a dated `.sql` onto Disco1, and the 03:00 rsync then carries that dump to Disco2 along with everything else. Two scripts, one disk, two physical copies.

## Why rsync `--link-dest`

Each daily snapshot is a full, browsable directory tree — but unchanged files are hard-linked to the previous day, so 30 snapshots cost roughly one copy plus the daily changes, not 30× the space.

## Scheduling (root crontab)

```cron
30 2 * * * /usr/bin/flock -n /var/lock/backup-postgres.lock /opt/backup-postgres.sh
 0 3 * * * /usr/bin/flock -n /var/lock/backup-disco1.lock   /opt/backup-disco1.sh
```

`flock` prevents two runs of the same job from overlapping.

## Test your restore

A backup you've never restored is a hope, not a backup. Restore the dump into a throwaway database and count the tables — if the count is right, the backup works:

```bash
docker compose exec -T -u postgres postgres psql -U datauser -c "CREATE DATABASE restore_test;"
docker compose exec -T -u postgres postgres psql -U datauser -d restore_test < datascience_YYYY-MM-DD.sql
docker compose exec -T -u postgres postgres psql -U datauser -d restore_test \
  -c "SELECT count(*) FROM information_schema.tables WHERE table_schema='public';"
docker compose exec -T -u postgres postgres psql -U datauser -c "DROP DATABASE restore_test;"
```

## What's still worth adding

- An **off-site copy** (cloud or another building) closes the real 3-2-1 — the two disks share one box, so a single fire/theft/power event could take both. The dumps are tiny (a few MB), so any cloud works; `rclone` to Google Drive keeps the server autonomous.
