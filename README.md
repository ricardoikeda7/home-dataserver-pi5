# Home Data Server on a Raspberry Pi 5

A self-hosted, client–server lab for studying Data Science — Ubuntu Server, Samba, Docker, PostgreSQL and JupyterLab running on a Raspberry Pi 5, with an automated snapshot backup to a second disk.

Built hands-on, one step at a time, as a way to practice the real "thin client, fat server" workflow you meet in professional data work: the laptop is just the interface, the heavy lifting happens on the server.

**🇧🇷 [Versão em português mais abaixo](#-servidor-de-dados-local-em-um-raspberry-pi-5)**

---

## What's inside

| Service | Role |
|---|---|
| **Ubuntu Server 24.04 LTS** | Base OS (ARM64) |
| **Samba** | File server for the external disks, reachable from macOS / Windows / Linux |
| **Docker + Compose** | Runs the data stack as containers |
| **PostgreSQL 16** | Relational database (client–server, not SQLite) |
| **JupyterLab** | Notebook environment, custom image with the Postgres driver baked in |
| **rsync snapshots** | Daily incremental backup, disk 1 → disk 2, 30-day history |

## Hardware

- Raspberry Pi 5 — 16 GB RAM
- NVMe SSD 1 TB on a HAT (flat-cable) — operating system
- USB3 dock with 2× 2 TB HDDs (`Disco1`, `Disco2`), externally powered

## Architecture

```mermaid
flowchart LR
    Mac["MacBook (client)<br/>navegador · SSH"] -->|SSH / 8888| Pi
    subgraph Pi["Raspberry Pi 5 (server)"]
        direction TB
        J["Jupyter container"] -->|hostname: postgres| P["Postgres container"]
        S["Samba"]
    end
    Pi --> D1["Disco1 · data"]
    D1 -->|rsync 03:00, 30 snapshots| D2["Disco2 · backup"]
```

The two containers talk over Docker's internal network: Jupyter reaches the database simply by the service name `postgres`, no IP needed — the same pattern you use against a cloud database later, only the address changes.

## Repository layout

```
docker/     docker-compose.yml, Dockerfile, .env.example  — the data stack
samba/      smb.conf.example                               — file-server shares
backup/     backup-disco1.sh, backup-postgres.sh, README   — the backup strategy
scripts/    load_bolsa_familia.py + chart scripts          — load & analysis
images/     chart PNGs                                      — analysis outputs
docs/       architecture.md                                — deeper notes
```

## Quick start (the data stack)

```bash
cd docker
cp .env.example .env          # then edit .env with your own password + token
docker compose up -d --build
docker compose ps             # postgres + jupyter should be "Up"
```

Open JupyterLab at `http://<pi-ip>:8888` and connect to the database from a notebook:

```python
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
import pandas as pd

load_dotenv("/home/jovyan/work/.env")
senha = os.getenv("POSTGRES_PASSWORD")
engine = create_engine(f"postgresql+psycopg2://datauser:{senha}@postgres:5432/datascience")

pd.read_sql("SELECT version();", engine)
```

## A real workload

The `scripts/load_bolsa_familia.py` script loads a **1.34 GB public dataset (≈14 million rows)** into PostgreSQL using chunked reads, so memory never blows up on the Pi's 16 GB — the technique that separates "tutorial CSV" from data that doesn't fit comfortably in RAM.

## Analysis — benefits by state

Two quick questions answered from the 14M rows, with the scripts in `scripts/`:

**Where are there most benefits?** (volume by state)

![Benefits by state](images/grafico_bolsa_familia_uf.png)

**Where is the average payment highest?** (regional gradient)

![Average benefit by state](images/grafico_bolsa_familia_media.png)

> Bahia leads in volume (~1.8M benefits in the analysed month), followed by São Paulo and Pernambuco. But the highest *average* payment is in the North (Acre at the top) — most benefits and highest value are two different maps.

## Performance — the effect of an index

A friend asked on LinkedIn: would an index help query these 14M rows? Measured with `EXPLAIN ANALYZE`, a selective lookup (all payments of one município):

| | Strategy | Time |
|---|---|---|
| **Without index** | `Seq Scan` — reads all 14M rows, discards 99.8% | **~836 ms** |
| **With index** | `Bitmap Index Scan` — jumps straight to the rows | **~11 ms** |

<details>
<summary>EXPLAIN ANALYZE — before / after</summary>

```
-- Without index:
Parallel Seq Scan on bolsa_familia_pagamentos
  Filter: (nome_municipio_siafi = 'ARAPIRACA')
  Rows Removed by Filter: 4667455
Execution Time: 835.765 ms

-- With index:
Bitmap Heap Scan on bolsa_familia_pagamentos
  ->  Bitmap Index Scan on idx_municipio
        Index Cond: (nome_municipio_siafi = 'ARAPIRACA')
Execution Time: 11.152 ms
```

</details>


One `CREATE INDEX` on the filtered column — about **75× faster**.

![Query time before vs after the index](images/grafico_indice_antes_depois.png)

**The trade-off:** the index isn't free. It took **95 MB** (~6% of the table's 1.6 GB) and makes every write a little slower, since the index must be updated too. An index also only helps queries that *filter* by that column — indexing the wrong column is just wasted disk. Optimization is a balance, not a silver bullet.

## Security notes

- **No secrets in this repo.** Passwords and tokens live only in a local `.env`, which is listed in `.gitignore`. The committed file is `.env.example` with placeholders.
- Everything here runs on a **local network** only.

## License

MIT — see `LICENSE`.

---
---

# 🇧🇷 Servidor de dados local em um Raspberry Pi 5

Um laboratório cliente–servidor auto-hospedado para estudar Data Science — Ubuntu Server, Samba, Docker, PostgreSQL e JupyterLab rodando em um Raspberry Pi 5, com backup automático em snapshots para um segundo disco.

Montado na prática, um passo de cada vez, para treinar o fluxo real de "cliente leve, servidor forte" que se encontra no trabalho profissional com dados: o notebook é só a interface, o processamento pesado acontece no servidor.

## O que tem aqui

| Serviço | Função |
|---|---|
| **Ubuntu Server 24.04 LTS** | Sistema operacional base (ARM64) |
| **Samba** | Servidor de arquivos dos discos externos, acessível de macOS / Windows / Linux |
| **Docker + Compose** | Roda a stack de dados em containers |
| **PostgreSQL 16** | Banco relacional (cliente–servidor, não SQLite) |
| **JupyterLab** | Ambiente de notebooks, imagem própria com o driver do Postgres embutido |
| **snapshots com rsync** | Backup incremental diário, disco 1 → disco 2, histórico de 30 dias |

## Hardware

- Raspberry Pi 5 — 16 GB de RAM
- SSD NVMe 1 TB em HAT (flat cable) — sistema operacional
- Dock USB3 com 2 HDs de 2 TB (`Disco1`, `Disco2`), com fonte própria

## Arquitetura

Os dois containers conversam pela rede interna do Docker: o Jupyter alcança o banco apenas pelo nome do serviço `postgres`, sem precisar de IP — o mesmo padrão que você usa depois contra um banco na nuvem, mudando só o endereço.

## Início rápido (a stack de dados)

```bash
cd docker
cp .env.example .env          # depois edite o .env com sua senha + token
docker compose up -d --build
docker compose ps             # postgres + jupyter devem aparecer como "Up"
```

Abra o JupyterLab em `http://<ip-do-pi>:8888` e conecte ao banco a partir de um notebook (ver exemplo na seção em inglês acima).

## Uma carga de verdade

O script `scripts/load_bolsa_familia.py` carrega um **dataset público de 1,34 GB (≈14 milhões de linhas)** no PostgreSQL usando leitura em pedaços (chunks), para a memória nunca estourar os 16 GB do Pi — a técnica que diferencia o "CSV de tutorial" de dados que não cabem confortavelmente na RAM.

## Análise — benefícios por estado

Duas perguntas rápidas respondidas a partir dos 14 milhões de linhas, com os scripts em `scripts/`:

**Onde há mais benefícios?** (volume por estado)

![Benefícios por estado](images/grafico_bolsa_familia_uf.png)

**Onde o valor médio é mais alto?** (gradiente regional)

![Valor médio por estado](images/grafico_bolsa_familia_media.png)

> A Bahia lidera em volume (~1,8 milhão de benefícios no mês analisado), seguida de São Paulo e Pernambuco. Mas o maior valor *médio* está no Norte (Acre no topo) — mais benefícios e maior valor são dois mapas diferentes.

## Performance — o efeito de um índice

Um amigo perguntou no LinkedIn: um índice ajudaria a consultar esses 14 milhões de linhas? Medido com `EXPLAIN ANALYZE`, uma busca seletiva (todos os pagamentos de um município):

| | Estratégia | Tempo |
|---|---|---|
| **Sem índice** | `Seq Scan` — lê os 14M, descarta 99,8% | **~836 ms** |
| **Com índice** | `Bitmap Index Scan` — vai direto às linhas | **~11 ms** |

## Performance — the effect of an index

A friend asked on LinkedIn: would an index help query these 14M rows? Measured with `EXPLAIN ANALYZE`, a selective lookup (all payments of one município):

| | Strategy | Time |
|---|---|---|
| **Without index** | `Seq Scan` — reads all 14M rows, discards 99.8% | **~836 ms** |
| **With index** | `Bitmap Index Scan` — jumps straight to the rows | **~11 ms** |

<details>
<summary>EXPLAIN ANALYZE — before / after</summary>

```
-- Without index:
Parallel Seq Scan on bolsa_familia_pagamentos
  Filter: (nome_municipio_siafi = 'ARAPIRACA')
  Rows Removed by Filter: 4667455
Execution Time: 835.765 ms

-- With index:
Bitmap Heap Scan on bolsa_familia_pagamentos
  ->  Bitmap Index Scan on idx_municipio
        Index Cond: (nome_municipio_siafi = 'ARAPIRACA')
Execution Time: 11.152 ms
```

</details>


One `CREATE INDEX` on the filtered column — about **75× faster**.

![Query time before vs after the index](images/grafico_indice_antes_depois.png)

**The trade-off:** the index isn't free. It took **95 MB** (~6% of the table's 1.6 GB) and makes every write a little slower, since the index must be updated too. An index also only helps queries that *filter* by that column — indexing the wrong column is just wasted disk. Optimization is a balance, not a silver bullet.

## Security notes

Um `CREATE INDEX` na coluna filtrada — cerca de **75× mais rápido**.

![Tempo da consulta antes vs depois do índice](images/grafico_indice_antes_depois.png)

**O trade-off:** o índice não é de graça. Ocupou **95 MB** (~6% dos 1,6 GB da tabela) e deixa cada escrita um pouco mais lenta, porque ele também precisa ser atualizado. Um índice só ajuda consultas que *filtram* por aquela coluna — indexar a coluna errada é só desperdiçar disco. Otimização é equilíbrio, não bala de prata.

## Notas de segurança

- **Nenhum segredo neste repositório.** Senhas e tokens ficam só num `.env` local, listado no `.gitignore`. O arquivo versionado é o `.env.example`, com valores de exemplo.
- Tudo aqui roda apenas em **rede local**.

## Licença

MIT — veja `LICENSE`.
