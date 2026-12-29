# controle-carteira-obras-rede-eletrica

Este projeto aplica técnicas de planejamento e controle de obras e de análise de dados para acompanhar uma carteira de 40 obras de rede elétrica de uma distribuidora de energia (base fictícia, criada para estudo, com dados de jan a out/2026).

**Dashboard interativo:** https://brennerbritoo.github.io/controle-carteira-obras-rede-eletrica/

O estudo combina:
- **Caminho crítico (CPM)** para o cronograma de uma nova subestação: folgas, impacto de atrasos e onde acelerar.
- **Valor agregado (EVM)**: SPI, CPI e estimativa de custo final (EAC) em dois cenários.
- **SQL** (SQLite) para extrair indicadores da carteira: atrasos por empreiteira, cumprimento do prazo regulatório, avanço mensal com função de janela (LAG) e orçamento gasto por regional.
- **Python (pandas)** para gerar automaticamente o relatório das obras atrasadas (SPI abaixo de 0,90).
- **Dimensionamento de equipes** para zerar o backlog de ligações em 3 meses.
- **Plano de ação 5W2H** para as obras e regionais críticas.

Todo o processo foi documentado em um artigo neste repositório, [ARTIGO.md](ARTIGO.md), onde explico a metodologia, os indicadores e as conclusões.

## Arquivos
| Arquivo | Conteúdo |
|---|---|
| `ProjetoControleObras.xlsx` | Base, cálculos com fórmulas, resultados das consultas, plano 5W2H e gráficos |
| `Base_Obras.db` | Banco SQLite com as tabelas Obras, Avanco_Mensal, Equipes e Backlog_Ligacoes |
| `consultas_sql.sql` | Consultas SQL comentadas |
| `relatorio_obras_atrasadas.py` | Script pandas que gera o `Relatorio_Obras_Atrasadas.xlsx` |
| `imagens/` | Gráficos e painel usados no artigo, e o script `gera_graficos.py` (matplotlib) que os gera |
