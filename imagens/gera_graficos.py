import sqlite3, pandas as pd, numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter
MESES=["jan","fev","mar","abr","mai","jun","jul","ago","set","out","nov","dez"]
br=lambda v,d=1: f"{v:.{d}f}".replace(".", ",")
comma=FuncFormatter(lambda v,p: br(v,1))

DB = "../Base_Obras.db"
OUT = "./"
SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
BLUE, ORANGE, AQUA, YEL = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
CRIT, GOOD = "#d03b3b", "#0ca30c"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF})

def clean(ax, grid_axis="y"):
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)

c = sqlite3.connect(DB)
ob = pd.read_sql("select * from Obras", c)
av = pd.read_sql("select * from Avanco_Mensal", c)
cap = ob.set_index("ID_Obra").Orcamento_CAPEX
last = av.sort_values("Mes_Referencia").groupby("ID_Obra").last().reset_index().merge(ob, on="ID_Obra")
last["PV"] = last.Orcamento_CAPEX * last["Fisico_Previsto_Acum_%"] / 100
last["EV"] = last.Orcamento_CAPEX * last["Fisico_Real_Acum_%"] / 100
last["SPI"] = last.EV / last.PV
last["CPI"] = last.EV / last.Custo_Real_Acum
ex = last[last.Status == "Em execução"].copy()

# ---------- 1. Curva S ----------
months = sorted(av.Mes_Referencia.unique())
rows = []
for m in months:
    sub = av[av.Mes_Referencia <= m].sort_values("Mes_Referencia").groupby("ID_Obra").last()
    w = cap[sub.index]
    rows.append((pd.Timestamp(m), (sub["Fisico_Previsto_Acum_%"] * w).sum() / cap.sum(),
                 (sub["Fisico_Real_Acum_%"] * w).sum() / cap.sum()))
cs = pd.DataFrame(rows, columns=["mes", "prev", "real"])
cs.to_csv(OUT + "curva_s.csv", index=False)
fig, ax = plt.subplots(figsize=(9, 4.6))
ax.plot(cs.mes, cs.prev, color=BLUE, lw=2, marker="o", ms=5, label="Físico previsto")
ax.plot(cs.mes, cs.real, color=ORANGE, lw=2, marker="o", ms=5, label="Físico real")
ax.fill_between(cs.mes, cs.real, cs.prev, color=CRIT, alpha=0.06)
for col, y, txt in [(BLUE, cs.prev.iloc[-1], f"Previsto {br(cs.prev.iloc[-1])}%"),
                    (ORANGE, cs.real.iloc[-1], f"Real {br(cs.real.iloc[-1])}%")]:
    ax.annotate(txt, (cs.mes.iloc[-1], y), xytext=(8, 0), textcoords="offset points", va="center", color=INK, fontsize=10)
gap = cs.prev.iloc[-1] - cs.real.iloc[-1]
ax.annotate(f"{br(gap)} p.p. de atraso", (cs.mes.iloc[-2], (cs.prev.iloc[-2] + cs.real.iloc[-2]) / 2),
            xytext=(-120, 10), textcoords="offset points", color=INK2, fontsize=9,
            arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
ax.set_ylim(0, 105); ax.set_ylabel("% físico acumulado (ponderado pelo CAPEX)")
ax.set_xticks(cs.mes, [MESES[d.month-1] for d in cs.mes])
ax.set_xlim(cs.mes.iloc[0] - pd.Timedelta(days=10), cs.mes.iloc[-1] + pd.Timedelta(days=62))
clean(ax); ax.legend(frameon=False, loc="upper left")
ax.set_title("Curva S da carteira: avanço físico previsto x real (jan a out/2026)", loc="left", color=INK, fontsize=12, pad=12)
fig.tight_layout(); fig.savefig(OUT + "01_curva_s.png", dpi=160); plt.close()

# ---------- 2. SPI por regional e por empreiteira ----------
def spi_bar(group, fname, title):
    t = ex.groupby(group).agg(PV=("PV", "sum"), EV=("EV", "sum"), AC=("Custo_Real_Acum", "sum"), n=("ID_Obra", "count"))
    t["SPI"] = t.EV / t.PV
    t = t.sort_values("SPI")
    fig, ax = plt.subplots(figsize=(8, 0.62 * len(t) + 1.4))
    cols = [CRIT if v < 0.9 else BLUE for v in t.SPI]
    ax.barh(t.index, t.SPI, color=cols, height=0.55)
    ax.axvline(0.9, color=INK2, lw=1, ls="--")
    ax.text(0.9, len(t) - 0.35, " meta 0,90", color=INK2, fontsize=9, va="bottom")
    for i, (v, n) in enumerate(zip(t.SPI, t.n)):
        flag = "  ▼ abaixo da meta" if v < 0.9 else ""
        ax.text(max(v, 0.9) + 0.015, i, f"{v:.2f}".replace(".", ",") + f"  ({n} obras){flag}", va="center", color=INK, fontsize=9)
    ax.set_xlim(0, 1.35); ax.set_xlabel("SPI (valor agregado ÷ valor planejado)"); ax.xaxis.set_major_formatter(comma)
    clean(ax, "x")
    ax.set_title(title, loc="left", color=INK, fontsize=12, pad=10)
    fig.tight_layout(); fig.savefig(OUT + fname, dpi=160); plt.close()
    return t

t_reg = spi_bar("Regional", "02_spi_regional.png", "SPI da carteira em execução por regional (out/2026)")
t_emp = spi_bar("Empreiteira", "03_spi_empreiteira.png", "SPI da carteira em execução por empreiteira (out/2026)")

# ---------- 3. Gantt / caminho crítico ----------
ativ = [("A", "Projeto executivo", 0, 10, 0), ("B", "Licenciamento ambiental", 10, 30, 0),
        ("C", "Compra do transformador", 10, 55, 15), ("D", "Terraplenagem", 30, 45, 0),
        ("E", "Obras civis", 45, 70, 0), ("F", "Montagem eletromecânica", 70, 90, 0),
        ("G", "Linha de conexão", 30, 60, 30), ("H", "Comissionamento e testes", 90, 97, 0),
        ("I", "Energização", 97, 99, 0)]
fig, ax = plt.subplots(figsize=(9.5, 4.6))
for i, (k, d, s, e, f) in enumerate(ativ):
    y = len(ativ) - 1 - i
    ax.barh(y, e - s, left=s, color=CRIT if f == 0 else BLUE, height=0.55)
    if f:
        ax.barh(y, f, left=e, color="none", edgecolor=INK2, hatch="///", height=0.55, lw=0.6)
        ax.text(e + f + 1, y, f"folga {f} d", va="center", fontsize=8.5, color=INK2)
    ax.text(-2, y, f"{k}  {d}", ha="right", va="center", fontsize=9.5, color=INK)
ax.set_yticks([]); ax.set_xlim(0, 106); ax.set_ylim(-0.6, len(ativ) + 1.2); ax.set_xlabel("dias desde o início do projeto")
clean(ax, "x")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=CRIT, label="Caminho crítico (folga 0)"), Patch(color=BLUE, label="Atividade com folga"),
                   Patch(facecolor="none", edgecolor=INK2, hatch="///", label="Folga")],
          frameon=False, loc="upper right", fontsize=9)
ax.set_title("Cronograma da nova subestação: caminho crítico de 99 dias", loc="left", color=INK, fontsize=12, pad=10)
fig.subplots_adjust(left=0.30, right=0.97, top=0.88, bottom=0.13)
fig.savefig(OUT + "04_gantt_caminho_critico.png", dpi=160); plt.close()

# ---------- 4. Equipes ----------
eq = pd.read_sql("select e.*, b.Ligacoes_em_Backlog from Equipes e join Backlog_Ligacoes b using(Regional)", c)
eq["Necessarias"] = np.ceil(eq.Ligacoes_em_Backlog / (eq.Produtividade_obras_por_equipe_mes * 3)).astype(int)
eq["Saldo"] = eq.Equipes_Disponiveis - eq.Necessarias
eq = eq.sort_values("Saldo")
fig, ax = plt.subplots(figsize=(8.5, 4))
x = np.arange(len(eq)); w = 0.36
ax.bar(x - w / 2 - 0.01, eq.Equipes_Disponiveis, w, color=BLUE, label="Equipes disponíveis")
ax.bar(x + w / 2 + 0.01, eq.Necessarias, w, color=ORANGE, label="Equipes necessárias (3 meses)")
for i, r in enumerate(eq.itertuples()):
    s = r.Saldo
    txt = f"déficit {abs(s)}" if s < 0 else ("sobra 1" if s > 0 else "equilibrado")
    ax.text(i, max(r.Equipes_Disponiveis, r.Necessarias) + 0.4, ("▼ " if s < 0 else "") + txt, ha="center",
            color=CRIT if s < 0 else INK2, fontsize=9)
ax.set_xticks(x, eq.Regional); ax.set_ylim(0, 16.5); ax.set_ylabel("equipes")
clean(ax); ax.legend(frameon=False, loc="upper left", fontsize=9)
ax.set_title("Equipes para zerar o backlog de ligações em 3 meses", loc="left", color=INK, fontsize=12, pad=10)
fig.tight_layout(); fig.savefig(OUT + "05_equipes.png", dpi=160); plt.close()

# ---------- 5. Painel ----------
spi_cart = ex.EV.sum() / ex.PV.sum(); cpi_cart = ex.EV.sum() / ex.Custo_Real_Acum.sum()
co = ob[ob.Status == "Concluída"]
fig = plt.figure(figsize=(13, 8.2))
fig.text(0.03, 0.955, "Painel de Controle da Carteira de Obras  ·  data de corte 31/10/2026", fontsize=15, color=INK, weight="bold")
fig.text(0.03, 0.925, "40 obras de rede elétrica (23 em execução, 17 concluídas)  ·  base fictícia para estudo", fontsize=10, color=INK2)
cards = [("CAPEX orçado", f"R$ {ob.Orcamento_CAPEX.sum()/1e6:.1f} mi".replace(".", ",")),
         ("Custo realizado", f"R$ {last.Custo_Real_Acum.sum()/1e6:.1f} mi".replace(".", ",")),
         ("SPI da carteira", f"{spi_cart:.2f}".replace(".", ",")),
         ("CPI da carteira", f"{cpi_cart:.2f}".replace(".", ",")),
         ("Obras atrasadas (SPI < 0,9)", f"{(ex.SPI < 0.9).sum()} de {len(ex)}"),
         ("Concluídas no prazo regulatório", f"{(co.Fim_Real <= co.Prazo_Regulatorio).sum()} de {len(co)}")]
for i, (lab, val) in enumerate(cards):
    x0 = 0.03 + i * 0.158
    axc = fig.add_axes([x0, 0.78, 0.148, 0.115]); axc.axis("off")
    axc.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0,rounding_size=0.06", fc="white", ec=GRID, transform=axc.transAxes))
    axc.text(0.08, 0.66, lab, fontsize=9, color=INK2, transform=axc.transAxes)
    axc.text(0.08, 0.22, val, fontsize=17, color=INK, weight="bold", transform=axc.transAxes)
a1 = fig.add_axes([0.05, 0.42, 0.55, 0.3])
a1.plot(cs.mes, cs.prev, color=BLUE, lw=2, marker="o", ms=4, label="Previsto")
a1.plot(cs.mes, cs.real, color=ORANGE, lw=2, marker="o", ms=4, label="Real")
a1.set_xticks(cs.mes, [MESES[d.month-1] for d in cs.mes]); a1.set_ylim(0, 100); clean(a1)
a1.legend(frameon=False, fontsize=9, loc="upper left"); a1.set_title("Curva S: % físico acumulado", loc="left", color=INK, fontsize=11)
a2 = fig.add_axes([0.69, 0.42, 0.28, 0.3])
tr = t_reg
a2.barh(tr.index, tr.SPI, color=[CRIT if v < 0.9 else BLUE for v in tr.SPI], height=0.55)
a2.axvline(0.9, color=INK2, lw=1, ls="--"); a2.set_xlim(0, 1.15); clean(a2, "x"); a2.xaxis.set_major_formatter(comma)
for i, v in enumerate(tr.SPI):
    a2.text(max(v, 0.9) + 0.015, i, f"{v:.2f}".replace(".", ","), va="center", fontsize=9, color=INK)
a2.set_title("SPI por regional (meta 0,90)", loc="left", color=INK, fontsize=11)
a3 = fig.add_axes([0.03, 0.03, 0.94, 0.32]); a3.axis("off")
top = ex.sort_values("SPI").head(8)
cols = ["Obra", "Regional", "Tipo", "Empreiteira", "% previsto", "% real", "SPI", "CPI"]
data = [[r.ID_Obra, r.Regional, r.Tipo_Obra, r.Empreiteira, br(r.FP), br(r.FR),
         f"{r.SPI:.2f}".replace(".", ","), f"{r.CPI:.2f}".replace(".", ",")] for r in
        top.rename(columns={"Fisico_Previsto_Acum_%": "FP", "Fisico_Real_Acum_%": "FR"}).itertuples()]
tb = a3.table(cellText=data, colLabels=cols, loc="upper center", cellLoc="left", colLoc="left",
              colWidths=[0.07, 0.11, 0.25, 0.15, 0.09, 0.08, 0.07, 0.07])
tb.auto_set_font_size(False); tb.set_fontsize(9); tb.scale(1, 1.35)
for (r, cidx), cell in tb.get_celld().items():
    cell.set_edgecolor(GRID)
    if r == 0:
        cell.set_text_props(color="white", weight="bold"); cell.set_facecolor("#33435c")
    elif cidx == 6:
        cell.set_text_props(color=CRIT, weight="bold")
a3.set_title("Obras com pior SPI (em vermelho: abaixo de 0,90)", loc="left", color=INK, fontsize=11)
fig.savefig(OUT + "06_painel_controle.png", dpi=150); plt.close()

print(t_reg.round(2)); print(t_emp.round(2)); print(eq); print("SPI", spi_cart, "CPI", cpi_cart)
