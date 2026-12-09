"""
Bar chart: number of Bolsa Família benefits by state (top 10 UFs).

Queries the PostgreSQL table loaded by load_bolsa_familia.py, aggregates
~14 million rows by state, and saves a horizontal bar chart as a PNG.
This is the chart used in the LinkedIn write-up of the project.
"""

import os

import pandas as pd
import matplotlib.pyplot as plt
from dotenv import load_dotenv
from sqlalchemy import create_engine

# connection — the password is read from .env, never hard-coded
load_dotenv("/home/jovyan/work/.env")
senha = os.getenv("POSTGRES_PASSWORD")
engine = create_engine(
    f"postgresql+psycopg2://datauser:{senha}@postgres:5432/datascience"
)

# top 10 states by number of benefits
df = pd.read_sql("""
    SELECT uf,
           COUNT(*) AS qtd
    FROM bolsa_familia_pagamentos
    GROUP BY uf
    ORDER BY qtd DESC
    LIMIT 10;
""", engine)

# sort ascending so the horizontal bars run largest-at-top
df = df.sort_values("qtd")

fig, ax = plt.subplots(figsize=(9, 6))
barras = ax.barh(df["uf"], df["qtd"] / 1_000_000, color="#1f5f8b")

ax.set_xlabel("Benefícios pagos (milhões)")
ax.set_title("Bolsa Família — benefícios por estado (jan/2015)\nTop 10 UFs por volume",
             fontsize=13, fontweight="bold", loc="left")

for barra, qtd in zip(barras, df["qtd"]):
    ax.text(barra.get_width() + 0.02, barra.get_y() + barra.get_height() / 2,
            f"{qtd/1_000_000:.2f}M", va="center", fontsize=10, color="#333")

ax.spines[["top", "right"]].set_visible(False)
ax.margins(x=0.12)
plt.tight_layout()
plt.savefig("/home/jovyan/work/grafico_bolsa_familia_uf.png", dpi=150, bbox_inches="tight")
plt.show()
