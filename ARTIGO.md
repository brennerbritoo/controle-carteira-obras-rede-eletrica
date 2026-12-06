# Controle da Carteira de Obras de Rede Elétrica: caminho crítico, valor agregado e dimensionamento de equipes

*16 de novembro de 2026 · Brenner*

## Introdução

A carteira analisada termina outubro com 12,7 pontos percentuais de atraso físico (SPI de 0,83): 8 das 23 obras em execução estão abaixo da meta, e só 1 das 17 obras concluídas cumpriu o prazo regulatório.

Este estudo foi desenvolvido com base no método CRISP-DM, a fim de garantir uma sequência lógica entre o entendimento do negócio, a análise dos dados e a implantação das ações. O tema é o planejamento e controle de obras de rede elétrica em uma distribuidora de energia: acompanhar prazo, custo e capacidade das equipes para entregar os investimentos dentro dos prazos regulatórios.

O estudo tem quatro frentes:
- **Planejamento:** caminho crítico (CPM) do cronograma de uma nova subestação.
- **Controle:** valor agregado (EVM), Curva S e SPI/CPI por obra, regional e empreiteira.
- **Capacidade:** dimensionamento das equipes para zerar o backlog de ligações em 3 meses.
- **Automação:** um script em Python que gera sozinho o relatório das obras atrasadas.

Os dados foram organizados em SQL (SQLite), analisados no Excel e em Python, e os gráficos foram feitos em Python (matplotlib). A base é fictícia, criada para estudo, com 40 obras e dados de janeiro a outubro de 2026 (data de corte: 31/10/2026); ela não representa nenhuma empresa real.

Todos os cálculos, consultas e scripts estão neste repositório, para quem quiser acompanhar o estudo inteiro.

## Entendimento do Negócio

### Contextualização do negócio

Uma distribuidora de energia investe todo ano em obras de rede: expansão de rede de média tensão, reforço de baixa tensão, substituição de postes e cabos e ligação de novos clientes. Essas obras têm prazos definidos pela agência reguladora (ANEEL), e o atraso gera multa, compensação ao cliente e piora nos indicadores da empresa.

A área de planejamento e controle de obras precisa responder todo mês três perguntas: as obras estão no prazo, estão dentro do orçamento e temos equipes suficientes para o que vem pela frente. Para isso, alguns indicadores são fundamentais.

**CAPEX (Capital Expenditure)** — o investimento em obras e equipamentos, ou seja, o orçamento de cada obra. É a base para medir quanto de obra foi entregue em reais.

**CPM (Critical Path Method, método do caminho crítico)** — monta a rede de atividades de um projeto e encontra o caminho mais longo entre o início e o fim. As atividades desse caminho não têm folga: qualquer dia de atraso nelas atrasa a obra inteira.

**EVM (Earned Value Management, gerenciamento do valor agregado)** — mede prazo e custo juntos, em reais:
- **PV** (Valor Planejado): quanto de obra deveria estar pronto até hoje.
- **EV** (Valor Agregado): quanto de obra está pronto de fato (orçamento × % físico real).
- **AC** (Custo Real): quanto já foi gasto.
- **SPI** (Índice de Desempenho de Prazo) = EV ÷ PV: abaixo de 1, a obra está atrasada.
- **CPI** (Índice de Desempenho de Custo) = EV ÷ AC: abaixo de 1, a obra está gastando mais do que deveria.
- **EAC** (Estimativa no Término): quanto a obra deve custar no final.

**Curva S** — mostra o avanço físico acumulado previsto e real ao longo dos meses. O nome vem do formato: começa devagar, acelera no meio e desacelera no fim. A distância entre as duas curvas é o atraso da carteira.

### Objetivos

- Identificar o caminho crítico de uma nova subestação e simular o impacto de atrasos.
- Medir o desempenho de prazo e custo da carteira por obra, regional e empreiteira.
- Dimensionar as equipes necessárias para zerar o backlog de ligações em 3 meses.
- Propor um plano de ação e automatizar o relatório de obras atrasadas.

### Premissas

- A obra com SPI abaixo de 0,90 é considerada atrasada (meta da carteira).
- O avanço físico informado pela fiscalização reflete a situação real da obra.
- A produtividade de cada equipe se mantém constante nos próximos 3 meses.

### Riscos envolvidos

- O avanço físico pode estar superestimado, o que esconderia atrasos.
- Chuvas, falta de material e licenças podem mudar o ritmo das obras e não aparecem nos dados.
- O SPI perde força no fim da obra: perto de 100% ele tende a 1 mesmo com atraso em dias.

### Custo x Benefício

**Benefícios:** enxergar o atraso cedo, agir antes de vencer o prazo regulatório e direcionar equipes e cobranças para onde o problema está.
**Custos:** tempo para organizar os dados, manter as consultas e acompanhar o painel todo mês.
**Conclusão:** uma única multa regulatória evitada já paga o esforço do acompanhamento.

### Critérios de sucesso

O projeto será considerado bem-sucedido se:
- For possível apontar as obras, regionais e empreiteiras que concentram o atraso.
- O plano de ação tiver responsável, prazo e custo para cada problema encontrado.
- O relatório de obras atrasadas puder ser gerado sem trabalho manual.

## Entendimento dos Dados

### Descrição dos dados e coleta

Para este estudo foram utilizadas quatro tabelas do banco `Base_Obras.db` (SQLite):

| Tabela | Linhas | Conteúdo |
|---|---|---|
| Obras | 40 | Cadastro de cada obra: regional, tipo, empreiteira, orçamento (CAPEX), datas previstas e reais, prazo regulatório e status |
| Avanco_Mensal | 264 | Avanço físico (%) e custo acumulados, previsto e real, por obra e mês |
| Equipes | 5 | Equipes disponíveis e produtividade (ligações por equipe por mês) por regional |
| Backlog_Ligacoes | 5 | Ligações de clientes pendentes por regional |

Das 40 obras, 23 estão em execução e 17 foram concluídas. O CAPEX somado é de R$ 24,9 milhões, distribuído em cinco regionais (Metropolitana, Norte, Sul, Sudoeste e Leste) e quatro empreiteiras.

Primeiro foi feita a visualização das primeiras linhas de cada tabela. Depois foi verificado se havia obras sem avanço lançado ou obras concluídas sem data de fim: as duas consultas voltaram vazias — todas as obras têm avanço lançado e todas as concluídas têm data de fim.

### Dicionário de dados

| Coluna | Tabela | Descrição |
|---|---|---|
| ID_Obra | Obras, Avanco_Mensal | Código da obra (OB001 a OB040) |
| Regional | Obras | Regional responsável pela obra |
| Tipo_Obra | Obras | Expansão de rede MT, reforço de rede BT, substituição de postes e cabos ou ligação de cliente |
| Empreiteira | Obras | Empresa contratada que executa a obra |
| Orcamento_CAPEX | Obras | Orçamento total da obra, em R$ |
| Inicio/Fim_Previsto | Obras | Datas do cronograma original |
| Inicio/Fim_Real | Obras | Datas reais (Fim_Real vazio = obra em execução) |
| Prazo_Regulatorio | Obras | Data limite definida pela regulação |
| Mes_Referencia | Avanco_Mensal | Último dia do mês medido |
| Fisico_Previsto/Real_Acum_% | Avanco_Mensal | Avanço físico acumulado previsto e real, em % |
| Custo_Previsto/Real_Acum | Avanco_Mensal | Custo acumulado previsto e real, em R$ |

*MT = média tensão; BT = baixa tensão.*

A partir dessas colunas foram calculados, para cada obra e mês, o valor agregado (CAPEX × % físico real), o SPI e o CPI.

### Planejamento: caminho crítico da nova subestação

A nova subestação leva 99 dias, e 7 das 9 atividades estão no caminho crítico: só a compra do transformador (15 dias) e a linha de conexão (30 dias) têm folga.

| Atividade | Descrição | Duração (dias) | Predecessoras |
|---|---|---|---|
| A | Projeto executivo | 10 | – |
| B | Licenciamento ambiental | 20 | A |
| C | Compra e entrega do transformador | 45 | A |
| D | Terraplenagem | 15 | B |
| E | Obras civis (bases e casa de comando) | 25 | D |
| F | Montagem eletromecânica | 20 | C, E |
| G | Linha de distribuição de conexão | 30 | B |
| H | Comissionamento e testes | 7 | F, G |
| I | Energização | 2 | H |

O cálculo foi feito em duas passadas na planilha:
- **Ida** (início e fim mais cedo): cada atividade começa quando a última predecessora termina. Quando há duas predecessoras, vale a que termina mais tarde, com a função MÁXIMO. A montagem eletromecânica (F), por exemplo, depende do transformador (dia 55) e das obras civis (dia 70), então só começa no dia 70.
- **Volta** (início e fim mais tarde): saindo do fim do projeto, cada atividade precisa terminar quando a sucessora mais cedo começa, com a função MÍNIMO.

Folga = início mais tarde − início mais cedo. Folga zero = caminho crítico.

O caminho crítico é **A → B → D → E → F → H → I**, com 99 dias.

**Simulações de atraso:**
- O transformador (C) atrasa 20 dias: a obra atrasa só 5 dias e termina no dia 104, porque C tem 15 dias de folga.
- O licenciamento ambiental (B) atrasa 10 dias: a obra atrasa os 10 dias inteiros e termina no dia 109, porque B está no caminho crítico.

O atraso menor gerou o impacto maior. O que importa não é o tamanho do atraso, e sim onde ele acontece.

**Onde acelerar para antecipar a energização:** colocar mais recursos só faz sentido nas atividades do caminho crítico; acelerar C ou G não muda o prazo final. Existem três trajetos do início ao fim: A-B-D-E-F-H-I (99 dias), A-C-F-H-I (84 dias) e A-B-G-H-I (69 dias). O ganho de acelerar uma atividade crítica é limitado pela menor folga dos trajetos que não passam por ela:
- B, D e E: até 15 dias, quando o trajeto do transformador (84 dias) vira o crítico.
- F: até 30 dias, quando o trajeto da linha de conexão (69 dias) vira o crítico.
- A, H e I: até a própria duração, porque estão nos três trajetos.

Para antecipar 5 dias, qualquer uma delas resolve; a escolha vai pelo menor custo de aceleração. Na prática, isso significa comparar o custo de uma frente extra nas obras civis (E), de uma segunda equipe de montagem (F) ou de um licenciamento acompanhado mais de perto (B).

## Controle: prazo e custo da carteira

### Valor agregado na prática: um exemplo

Antes de olhar a carteira, vale ver o cálculo em uma obra só. Uma obra de expansão de rede tem orçamento total (BAC) de R$ 2.000.000. O plano previa 60% de avanço até hoje, a obra está com 45% e já foram gastos R$ 1.100.000.

| Indicador | Cálculo | Resultado |
|---|---|---|
| PV (Valor Planejado) | 2.000.000 × 60% | R$ 1.200.000 |
| EV (Valor Agregado) | 2.000.000 × 45% | R$ 900.000 |
| AC (Custo Real) | informado | R$ 1.100.000 |
| SPI | 900.000 ÷ 1.200.000 | 0,75 |
| CPI | 900.000 ÷ 1.100.000 | 0,82 |

SPI de 0,75: a obra entregou só 75% do que deveria até hoje. Em dinheiro, faltam R$ 300 mil de obra que já deveriam estar prontos. CPI de 0,82: cada R$ 1,00 gasto rendeu R$ 0,82 de obra. Para entregar R$ 900 mil, foram gastos R$ 1,1 milhão.

O custo final (EAC) depende da causa do problema, e por isso foram calculados dois cenários:

| Cenário | Fórmula | EAC | Estouro |
|---|---|---|---|
| Problema estrutural (produtividade baixa, preço de material acima do orçado) | BAC ÷ CPI | R$ 2,44 milhões | 22% |
| Problema pontual e já resolvido (chuva forte, retrabalho isolado) | AC + (BAC − EV) | R$ 2,20 milhões | 10% |

Antes de reportar o número, o ideal é investigar a causa do CPI baixo: é ela que define qual dos dois cenários usar.

### Curva S da carteira

Até 31/10/2026, a carteira deveria ter 92,4% do avanço físico concluído (ponderado pelo CAPEX de cada obra), mas tem 79,7%: um atraso de 12,7 pontos percentuais. A distância entre as curvas já aparece em abril, chega a 16,8 pontos em junho e só cai para 12,7 em outubro: a carteira recupera o atraso devagar demais para fechar o ano no prazo.

### SPI por regional e por empreiteira

Considerando as 23 obras em execução, o SPI da carteira é 0,83 e o CPI é 0,95: o problema principal é prazo, não custo.

- **Leste** (SPI 0,54): a pior regional, puxada pelas obras OB002 (0,43) e OB018 (0,52), ambas de expansão de rede de média tensão.
- **Norte** (0,80) e **Sudoeste** (0,86): abaixo da meta. Na Norte, a OB010 tem só 8,6% de avanço contra 32,7% previstos.
- **Sul** (0,98) e **Metropolitana** (0,95): dentro da meta.
- **Empreiteira Beta** (SPI 0,61): o pior desempenho, com 3 das 8 obras mais atrasadas.
- **Empreiteira Alfa** (SPI 0,82): concentra 14 das 23 obras em execução, então pesa mais no resultado da carteira.
- **Gama e Delta** (0,97): dentro da meta, mas com poucas obras em execução (1 e 3).

### Análises em SQL

As consultas completas estão no arquivo [`consultas_sql.sql`](consultas_sql.sql). As principais descobertas:

1. **Obras concluídas fora do prazo.** Nenhuma das 17 obras concluídas terminou no Fim_Previsto, e só 1 cumpriu o prazo regulatório (5,9%).
2. **Atraso médio por empreiteira.** A Alfa teve 92 dias de atraso médio nas concluídas (2 obras), a Beta 61,5 (4 obras), a Delta 56 (6 obras) e a Gama 55 (5 obras). A função `julianday()` calcula a diferença em dias entre as datas, como o `DATEDIFF` do SQL Server.
3. **Avanço de cada mês com função de janela.** O avanço lançado é acumulado; para saber quanto cada obra avançou no mês, a função `LAG` traz o valor do mês anterior da mesma obra. O maior avanço em um mês foi da OB030, com 75,6 pontos em maio.
4. **Orçamento gasto por regional.** No último mês, a regional Sul já gastou 101,5% do CAPEX das suas obras, enquanto a Leste gastou 57,2%. Na Leste, o gasto baixo não é economia: acompanha o avanço físico baixo.

## Capacidade: dimensionamento de equipes

Para zerar o backlog de 176 ligações em 3 meses, faltam 5 equipes em três regionais e sobra só 1 na Metropolitana.

O número de equipes necessárias em cada regional sai de uma conta simples, arredondada para cima porque não existe meia equipe. No Excel, a fórmula fica `=ARREDONDAR.PARA.CIMA(B7/(C7*$B$4);0)`, com o prazo de 3 meses em uma célula própria para simular outros prazos.

| Regional | Backlog | Produtividade (por equipe/mês) | Disponíveis | Necessárias | Saldo |
|---|---|---|---|---|---|
| Norte | 36 | 1,5 | 6 | 8 | −2 |
| Leste | 28 | 1,5 | 5 | 7 | −2 |
| Sudoeste | 22 | 1,4 | 5 | 6 | −1 |
| Sul | 30 | 1,5 | 7 | 7 | 0 |
| Metropolitana | 60 | 1,6 | 14 | 13 | +1 |

### Redistribuição

A equipe que sobra na Metropolitana deve ir para a Leste, que além do déficit tem o pior SPI da carteira (0,54). Mesmo assim, faltam 4 equipes: 2 na Norte, 1 na Leste e 1 na Sudoeste. Para fechar essa conta, há três caminhos: contratar 4 equipes terceirizadas por 3 meses, usar hora extra ou negociar um prazo maior. Com as equipes atuais, a Norte levaria 4 meses para zerar o backlog e a Sudoeste, cerca de 3,1.

### Case: a obra OB019

A OB019 deve terminar perto de 15/12/2026, colada no prazo regulatório, e custar cerca de R$ 2,77 milhões, 29% acima do orçamento. É uma expansão de rede de média tensão na regional Sudoeste, executada pela Empreiteira Alfa, com CAPEX de R$ 2,15 milhões. Em outubro, está com 71,5% de avanço contra 97,7% previstos (SPI 0,73) e CPI de 0,77.

- **Causa:** a obra começou devagar (menos de 9 pontos por mês até julho) e só acelerou em agosto. Nos últimos dois meses, avançou 20 pontos por mês.
- **Prazo:** no ritmo atual, os 28,5 pontos que faltam levam cerca de 1,4 mês. A obra termina perto de 15/12, duas semanas depois do Fim_Previsto (30/11) e no limite do prazo regulatório (15/12). Qualquer chuva ou falta de material faz a obra estourar o prazo.
- **Custo:** com CPI de 0,77, cada R$ 1,00 gasto rendeu R$ 0,77 de obra. Mantido esse desempenho, o custo final (EAC = BAC ÷ CPI) fica em R$ 2,77 milhões, um estouro de cerca de R$ 630 mil.
- **Ação:** reunião imediata com a empreiteira para entender o custo alto, uma frente extra de trabalho para criar margem antes de 15/12 e acompanhamento semanal do avanço até o fim da obra.

## Conclusões críticas gerais

- O problema é de prazo, não de custo: SPI de 0,83 contra CPI de 0,95 na carteira em execução.
- O atraso está concentrado: regional Leste (SPI 0,54), Empreiteira Beta (0,61) e 8 obras com SPI abaixo de 0,90, 5 delas de expansão de rede de média tensão.
- O controle detecta o atraso tarde: só 1 das 17 obras concluídas cumpriu o prazo regulatório, com atraso médio de 55 a 92 dias por empreiteira.
- Falta capacidade: 5 equipes de déficit para zerar o backlog de ligações em 3 meses.

**Questão a pensar:** a Empreiteira Alfa concentra 14 das 23 obras em execução. Vale avaliar se tanta obra em uma empreiteira só não está passando da capacidade dela.

## Implantação

### Plano de ação sugerido

A partir das conclusões, foi montado um plano de ação com a técnica 5W2H, uma ferramenta de planejamento que organiza cada ação em sete perguntas: What (o que será feito?), Why (por que?), Where (onde?), When (quando?), Who (quem?), How (como?) e How much (quanto custa?).

| Prioridade | O quê | Por quê | Onde | Quando | Quem | Como | Quanto |
|---|---|---|---|---|---|---|---|
| 1 | Plano de recuperação da OB019 | SPI 0,73 e CPI 0,77; termina colada no prazo regulatório | Sudoeste – Empreiteira Alfa | Imediato (nov/2026) | Engenharia da regional + fiscal da obra | Reunião com a empreiteira, frente extra e acompanhamento semanal | Custo da frente extra; EAC de R$ 2,77 mi |
| 2 | Reforço de equipes na Leste | SPI 0,54, o pior da carteira, e déficit de 2 equipes | Leste | Nov/2026 | Gestão de obras | Emprestar a equipe da Metropolitana e contratar 1 terceirizada | 1 equipe terceirizada por 3 meses |
| 3 | Revisão de desempenho da Empreiteira Beta | SPI 0,61 e atraso médio de 61 dias nas concluídas | Obras da Beta | Até dez/2026 | Suprimentos + engenharia | Avaliar produtividade, aplicar cláusulas contratuais e redistribuir obras | Sem custo direto |
| 4 | Equipes para o backlog de ligações | Faltam 4 equipes mesmo após a redistribuição | Norte (2), Leste (1), Sudoeste (1) | Nov/2026 a jan/2027 | Gestão de obras | Contrato temporário de 3 meses | 4 equipes por 3 meses |
| 5 | Painel semanal da carteira | Só 1 de 17 obras concluídas cumpriu o prazo regulatório | Todas as regionais | Contínuo | Analista de dados | Curva S, SPI/CPI por obra e alerta para SPI abaixo de 0,90 | Horas de análise |

O plano ataca primeiro o risco regulatório mais próximo (a OB019), depois as regionais e empreiteiras que concentram o atraso, e por fim a causa de fundo: o atraso só é percebido quando a obra já venceu o prazo.

### Automação do relatório de obras atrasadas

Para que o acompanhamento não dependa de trabalho manual, foi escrito um script em Python (pandas) — [`relatorio_obras_atrasadas.py`](relatorio_obras_atrasadas.py) — que lê a base, pega o último mês de cada obra, calcula SPI e CPI e gera um Excel só com as obras de SPI abaixo de 0,90, da pior para a melhor. O script encontrou as mesmas 8 obras do painel. Rodando todo mês, ele substitui a montagem manual do relatório.

### Painel de controle da carteira

O painel (pasta [`imagens/`](imagens/)) reúne os principais indicadores: orçamento e custo, SPI e CPI da carteira, Curva S, SPI por regional e as obras com pior desempenho. Ele responde às três perguntas do início do estudo em uma tela: a carteira está atrasada (SPI 0,83), o custo está perto do previsto (CPI 0,95), e o atraso está concentrado na regional Leste, na Empreiteira Beta e em 8 obras que precisam de ação imediata.
