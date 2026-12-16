"""
Bar chart: query time before vs after adding an index (PostgreSQL, 14M rows).

The numbers come from EXPLAIN ANALYZE, run on the bolsa_familia_pagamentos
table on the Raspberry Pi. A selective lookup (all payments of one município)
went from a full Seq Scan (~836 ms) to a Bitmap Index Scan (~11 ms) after a
single CREATE INDEX on the filtered column — about 75x faster.

The values are hard-coded from the measured runs, so this script needs no
database connection; it just renders the comparison.
"""

import matplotlib.pyplot as plt

labels = ["Sem índice\n(Seq Scan)", "Com índice\n(Bitmap Index Scan)"]
tempos = [836, 11]            # ms, measured with EXPLAIN ANALYZE (warm cache)
cores = ["#9a3324", "#2f6d3b"]  # red = slow, green = fast

fig, ax = plt.subplots(figsize=(7, 6))
barras = ax.bar(labels, tempos, color=cores, width=0.6)

ax.set_ylabel("Tempo de execução (ms)")
ax.set_title("Mesma consulta em 14 milhões de linhas\nO efeito de um índice no PostgreSQL",
             fontsize=13, fontweight="bold", loc="left")

for barra, t in zip(barras, tempos):
    ax.text(barra.get_x() + barra.get_width() / 2, barra.get_height() + 15,
            f"{t} ms", ha="center", fontsize=13, fontweight="bold")

ax.annotate("~75× mais rápido", xy=(1, 11), xytext=(1, 480),
            ha="center", fontsize=12, color="#2f6d3b", fontweight="bold")

ax.spines[["top", "right"]].set_visible(False)
ax.set_ylim(0, 950)
plt.tight_layout()
plt.savefig("/home/jovyan/work/grafico_indice_antes_depois.png", dpi=150, bbox_inches="tight")
plt.show()
