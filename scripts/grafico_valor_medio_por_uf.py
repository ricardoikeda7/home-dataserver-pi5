"""
Bar chart: average benefit value by state (all UFs, ordered).

Reveals the regional gradient in the average Bolsa Família payment.
Note the ::numeric cast — PostgreSQL's ROUND(value, 2) requires numeric,
not the double precision that the column was loaded as.
"""

import os

import pandas as pd
import matplotlib.pyplot as plt
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv("/home/jovyan/work/.env")
senha = os.getenv("POSTGRES_PASSWORD")
engine = create_engine(
    f"postgresql+psycopg2://datauser:{senha}@postgres:5432/datascience"
)

# average benefit value by state, all UFs, ascending
df = pd.read_sql("""
    SELECT uf,
           ROUND(AVG(valor_beneficio)::numeric, 2) AS media
    FROM bolsa_familia_pagamentos
    GROUP BY uf
    ORDER BY media ASC;
""", engine)

fig, ax = plt.subplots(figsize=(9, 8))
barras = ax.barh(df["uf"], df["media"], color="#2f6d3b")

ax.set_xlabel("Valor médio do benefício (R$)")
ax.set_title("Bolsa Família — valor médio por estado (jan/2015)\nOrdenado do menor para o maior",
             fontsize=13, fontweight="bold", loc="left")

for barra, media in zip(barras, df["media"]):
    ax.text(barra.get_width() + 1, barra.get_y() + barra.get_height() / 2,
            f"R$ {media:.0f}", va="center", fontsize=9, color="#333")

ax.spines[["top", "right"]].set_visible(False)
ax.margins(x=0.10)
plt.tight_layout()
plt.savefig("/home/jovyan/work/grafico_bolsa_familia_media.png", dpi=150, bbox_inches="tight")
plt.show()
