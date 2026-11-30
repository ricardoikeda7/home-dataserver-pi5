"""
Load a large public CSV (~14 million rows, 1.34 GB) into PostgreSQL in chunks.

Dataset: Bolsa Família payments, a Brazilian open-government dataset.
The file is far larger than what fits comfortably in the Raspberry Pi's RAM
once pandas expands it, so we read it in chunks and write each chunk to the
database before reading the next. Memory stays flat regardless of file size —
the standard technique for data that doesn't fit in memory.

Run this from a JupyterLab notebook or as a script inside the Jupyter
container, where the data disk is mounted read-only at /mnt/disco1.
"""

import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

# --- connection (password comes from .env, never hard-coded) -----------------
load_dotenv("/home/jovyan/work/.env")
PASSWORD = os.getenv("POSTGRES_PASSWORD")
engine = create_engine(
    f"postgresql+psycopg2://datauser:{PASSWORD}@postgres:5432/datascience"
)

# --- source file -------------------------------------------------------------
CSV_PATH = (
    "/mnt/disco1/datasets/bolsa-familia/"
    "201501_BolsaFamilia_Pagamentos.csv"
)

# Clean, predictable column names (snake_case, no accents/spaces) so SQL never
# needs quoted identifiers. Accents stay in the *values*, only labels change.
COLUMN_NAMES = [
    "ano_mes_referencia",
    "ano_mes_competencia",
    "uf",
    "codigo_municipio_siafi",
    "nome_municipio_siafi",
    "nis_beneficiario",
    "nome_beneficiario",
    "valor_beneficio",
]

TABLE = "bolsa_familia_pagamentos"
CHUNK_SIZE = 100_000


def main() -> None:
    total = 0
    reader = pd.read_csv(
        CSV_PATH,
        sep=";",                 # Brazilian public data uses semicolons
        encoding="latin-1",      # and Latin-1, not UTF-8 (2015-era export)
        header=0,
        names=COLUMN_NAMES,
        skiprows=1,              # replace the original header with our names
        chunksize=CHUNK_SIZE,
    )

    for i, chunk in enumerate(reader):
        # "112,00" (text, comma decimal) -> 112.00 (real number) so we can
        # actually compute averages and sums later.
        chunk["valor_beneficio"] = (
            chunk["valor_beneficio"].str.replace(",", ".").astype(float)
        )

        # first chunk creates/replaces the table; the rest append
        mode = "replace" if i == 0 else "append"
        chunk.to_sql(TABLE, engine, if_exists=mode, index=False)

        total += len(chunk)
        print(f"chunk {i + 1}: +{len(chunk)} rows (total: {total})")

    print(f"Done. Total rows loaded: {total}")


if __name__ == "__main__":
    main()
