# Architecture & design notes

## The "thin client, fat server" pattern

The whole point of this lab is to practise the workflow you actually meet in
professional data work: you rarely run the heavy job on your laptop. You
connect to a server — an EC2 instance, a Databricks cluster, an on-prem box —
and the laptop becomes the interface. "Thin client, fat server."

Here the server happens to be the weakest machine on the network (a Raspberry
Pi, next to a much stronger laptop). That's fine — the goal isn't raw speed,
it's rehearsing the *shape* of the work:

- **SSH** into the server and live in the remote terminal.
- **VS Code Remote-SSH / JupyterLab**: edit on the laptop, execute on the server.
- **PostgreSQL over the network**: a real client–server database, reached from
  a notebook or from DBeaver on the laptop.
- **Docker**: declare the environment as code, rebuild it anywhere.

## Why containers talk by service name

In `docker-compose.yml` the two services share Docker's internal network, so
Jupyter reaches the database at `postgres:5432` — the **service name**, not an
IP. Tomorrow, against a cloud database, only the hostname changes; the shape of
the connection string is identical. That portability is the lesson.

## Why a custom Jupyter image

The stock `scipy-notebook` image doesn't ship the Postgres driver. Installing
it with `pip install` inside a running container works once, then vanishes the
next time the container is recreated. Baking it into a `Dockerfile` instead
makes the environment **reproducible** — infrastructure as code. Adding a
library later is one line in the Dockerfile plus `docker compose up -d --build`.

## Why read the data disk read-only

The source CSVs are mounted into the Jupyter container as `:ro`. Analysis code
can read them but can never alter or delete the originals — the raw data stays
pristine no matter what a notebook does.

## Storage tiers

| Where | What | Notes |
|---|---|---|
| NVMe SSD (HAT) | OS, Docker, notebooks | fast, low-latency |
| Disco1 (USB3 HDD) | Samba files, datasets, DB dumps | bulk data |
| Disco2 (USB3 HDD) | rsync snapshots of Disco1 | 30-day history |

Gigabit Ethernet caps network transfers around ~110 MB/s, which is the real
ceiling for serving files on a home network — comfortably within what the Pi
handles.

## Lessons learned the hard way

- **Postgres only reads `POSTGRES_PASSWORD` on first initialization** of its
  data volume. Change it later in the environment and the running database
  keeps the old one — you have to `ALTER USER ... PASSWORD` or recreate the
  volume. Chasing a mismatch between the password the app sends and the one the
  volume stored is a classic "authentication failed" rabbit hole.
- **Folders created by Docker are owned by root.** A bind-mounted folder the
  container needs to write to must be `chown`ed to the container's UID.
- **Keep secrets in `.env`, out of both the compose file and the notebooks** —
  reference them as `${VAR}` / `os.getenv(...)` so nothing sensitive is ever
  committed.
