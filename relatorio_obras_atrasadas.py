"""
Relatório automático de obras atrasadas
---------------------------------------
Lê a base de avanço mensal das obras, calcula o SPI (Índice de Desempenho de Prazo)
do último mês de cada obra e gera um Excel só com as obras de SPI abaixo de 0,9,
da pior para a melhor.

SPI = % físico real acumulado / % físico previsto acumulado
CPI = valor agregado / custo real = (CAPEX x % físico real) / custo real acumulado

Uso:
    python relatorio_obras_atrasadas.py
Entrada:  ProjetoControleObras.xlsx (abas Obras e Avanco_Mensal)
Saída:    Relatorio_Obras_Atrasadas.xlsx
"""

import pandas as pd

ARQUIVO_BASE = "ProjetoControleObras.xlsx"
ARQUIVO_SAIDA = "Relatorio_Obras_Atrasadas.xlsx"
LIMITE_SPI = 0.9

obras = pd.read_excel(ARQUIVO_BASE, sheet_name="Obras")
avanco = pd.read_excel(ARQUIVO_BASE, sheet_name="Avanco_Mensal")

# último mês informado de cada obra
avanco["Mes_Referencia"] = pd.to_datetime(avanco["Mes_Referencia"])
ultimo = (
    avanco.sort_values("Mes_Referencia")
    .groupby("ID_Obra", as_index=False)
    .last()
)

base = ultimo.merge(obras, on="ID_Obra", how="left")
base = base[base["Status"] == "Em execução"]

base["SPI"] = base["Fisico_Real_Acum_%"] / base["Fisico_Previsto_Acum_%"]
base["Valor_Agregado"] = base["Orcamento_CAPEX"] * base["Fisico_Real_Acum_%"] / 100
base["CPI"] = base["Valor_Agregado"] / base["Custo_Real_Acum"]

relatorio = (
    base[base["SPI"] < LIMITE_SPI]
    .sort_values("SPI")
    [[
        "ID_Obra", "Regional", "Tipo_Obra", "Empreiteira", "Mes_Referencia",
        "Fisico_Previsto_Acum_%", "Fisico_Real_Acum_%", "SPI", "CPI",
        "Fim_Previsto", "Prazo_Regulatorio",
    ]]
    .round({"SPI": 2, "CPI": 2})
)

with pd.ExcelWriter(ARQUIVO_SAIDA, engine="openpyxl", datetime_format="DD/MM/YYYY") as writer:
    relatorio.to_excel(writer, sheet_name="Obras_Atrasadas", index=False)
    ws = writer.sheets["Obras_Atrasadas"]
    for col in ws.columns:
        largura = max(len(str(c.value)) if c.value is not None else 0 for c in col) + 2
        ws.column_dimensions[col[0].column_letter].width = min(largura, 40)

print(f"{len(relatorio)} obras com SPI abaixo de {LIMITE_SPI} salvas em {ARQUIVO_SAIDA}")
print(relatorio[["ID_Obra", "Regional", "Empreiteira", "SPI", "CPI"]].to_string(index=False))
