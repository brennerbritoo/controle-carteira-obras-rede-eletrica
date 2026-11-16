-- =====================================================================
-- Controle da Carteira de Obras de Rede Elétrica
-- Consultas SQL (SQLite / DB Browser for SQLite)
-- Base: Base_Obras.db  (tabelas Obras, Avanco_Mensal, Equipes, Backlog_Ligacoes)
-- Observação: base fictícia, criada para estudo.
-- =====================================================================


-- ---------------------------------------------------------------------
-- 1) Obras em execução por regional e CAPEX total
-- ---------------------------------------------------------------------
SELECT
    Regional,
    COUNT(*)                         AS Qtd_Obras,
    SUM(Orcamento_CAPEX)             AS CAPEX_Total
FROM Obras
WHERE Status = 'Em execução'
GROUP BY Regional
ORDER BY CAPEX_Total DESC;


-- ---------------------------------------------------------------------
-- 2) Obras concluídas depois do Fim_Previsto e dias de atraso
-- ---------------------------------------------------------------------
SELECT
    ID_Obra,
    Empreiteira,
    Fim_Previsto,
    Fim_Real,
    CAST(julianday(Fim_Real) - julianday(Fim_Previsto) AS INTEGER) AS Dias_Atraso
FROM Obras
WHERE Status = 'Concluída'
  AND Fim_Real > Fim_Previsto
ORDER BY Dias_Atraso DESC;

-- 2b) Atraso médio por empreiteira (considerando só as obras concluídas)
SELECT
    Empreiteira,
    COUNT(*)                                                         AS Obras_Concluidas,
    SUM(CASE WHEN Fim_Real > Fim_Previsto THEN 1 ELSE 0 END)         AS Obras_Atrasadas,
    ROUND(AVG(MAX(julianday(Fim_Real) - julianday(Fim_Previsto), 0)), 1) AS Atraso_Medio_Dias
FROM Obras
WHERE Status = 'Concluída'
GROUP BY Empreiteira
ORDER BY Atraso_Medio_Dias DESC;


-- ---------------------------------------------------------------------
-- 3) % das obras concluídas dentro do prazo regulatório
-- ---------------------------------------------------------------------
SELECT
    COUNT(*)                                                             AS Obras_Concluidas,
    SUM(CASE WHEN Fim_Real <= Prazo_Regulatorio THEN 1 ELSE 0 END)       AS Dentro_do_Prazo,
    ROUND(100.0 * SUM(CASE WHEN Fim_Real <= Prazo_Regulatorio THEN 1 ELSE 0 END) / COUNT(*), 1)
                                                                         AS Pct_Dentro_do_Prazo
FROM Obras
WHERE Status = 'Concluída';


-- ---------------------------------------------------------------------
-- 4) Avanço físico de cada mês com função de janela (LAG)
--    avanço do mês = acumulado do mês - acumulado do mês anterior
-- ---------------------------------------------------------------------
WITH avanco AS (
    SELECT
        ID_Obra,
        Mes_Referencia,
        "Fisico_Real_Acum_%" AS Real_Acum,
        "Fisico_Real_Acum_%"
          - COALESCE(LAG("Fisico_Real_Acum_%") OVER (PARTITION BY ID_Obra ORDER BY Mes_Referencia), 0)
                             AS Avanco_Mes
    FROM Avanco_Mensal
)
SELECT ID_Obra, Mes_Referencia, Real_Acum, ROUND(Avanco_Mes, 1) AS Avanco_Mes
FROM avanco
ORDER BY Avanco_Mes DESC
LIMIT 10;


-- ---------------------------------------------------------------------
-- 5) Último mês: CAPEX orçado, custo real acumulado e % do orçamento gasto por regional
-- ---------------------------------------------------------------------
SELECT
    o.Regional,
    SUM(o.Orcamento_CAPEX)                                   AS CAPEX_Orcado,
    SUM(a.Custo_Real_Acum)                                   AS Custo_Real_Acum,
    ROUND(100.0 * SUM(a.Custo_Real_Acum) / SUM(o.Orcamento_CAPEX), 1) AS Pct_Orcamento_Gasto
FROM Obras o
JOIN Avanco_Mensal a
  ON a.ID_Obra = o.ID_Obra
 AND a.Mes_Referencia = (SELECT MAX(Mes_Referencia) FROM Avanco_Mensal WHERE ID_Obra = o.ID_Obra)
GROUP BY o.Regional
ORDER BY Pct_Orcamento_Gasto DESC;


-- ---------------------------------------------------------------------
-- 6) Indicadores de valor agregado por obra no último mês (base do dashboard)
--    PV = Custo_Previsto_Acum | EV = CAPEX x % físico real | AC = Custo_Real_Acum
-- ---------------------------------------------------------------------
WITH ultimo AS (
    SELECT a.*
    FROM Avanco_Mensal a
    WHERE a.Mes_Referencia = (SELECT MAX(Mes_Referencia) FROM Avanco_Mensal b WHERE b.ID_Obra = a.ID_Obra)
)
SELECT
    o.ID_Obra, o.Regional, o.Tipo_Obra, o.Empreiteira, o.Status,
    u."Fisico_Previsto_Acum_%"                                         AS Fisico_Previsto,
    u."Fisico_Real_Acum_%"                                             AS Fisico_Real,
    ROUND(u."Fisico_Real_Acum_%" / u."Fisico_Previsto_Acum_%", 2)     AS SPI,
    ROUND(o.Orcamento_CAPEX * u."Fisico_Real_Acum_%" / 100.0 / u.Custo_Real_Acum, 2) AS CPI
FROM Obras o
JOIN ultimo u ON u.ID_Obra = o.ID_Obra
WHERE o.Status = 'Em execução'
ORDER BY SPI;


-- ---------------------------------------------------------------------
-- 7) Dimensionamento de equipes para zerar o backlog de ligações em 3 meses
-- ---------------------------------------------------------------------
--    equipes necessárias = backlog / (produtividade x 3 meses), arredondado para cima
--    (o SQLite não tem CEILING, então: parte inteira + 1 quando sobra fração)
WITH calc AS (
    SELECT
        e.Regional,
        b.Ligacoes_em_Backlog,
        e.Produtividade_obras_por_equipe_mes                         AS Produtividade,
        e.Equipes_Disponiveis,
        b.Ligacoes_em_Backlog / (e.Produtividade_obras_por_equipe_mes * 3.0) AS Equipes_Exatas
    FROM Equipes e
    JOIN Backlog_Ligacoes b ON b.Regional = e.Regional
)
SELECT
    Regional,
    Ligacoes_em_Backlog,
    Produtividade,
    Equipes_Disponiveis,
    CAST(Equipes_Exatas AS INTEGER) + (Equipes_Exatas > CAST(Equipes_Exatas AS INTEGER)) AS Equipes_Necessarias,
    Equipes_Disponiveis
      - (CAST(Equipes_Exatas AS INTEGER) + (Equipes_Exatas > CAST(Equipes_Exatas AS INTEGER))) AS Saldo_Equipes
FROM calc
ORDER BY Saldo_Equipes;
