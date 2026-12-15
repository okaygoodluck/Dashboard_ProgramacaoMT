# Relatório Gerencial de Produtividade Individual por Técnico

- **Documento:** Avaliação de Desempenho Individual — Programação MT
- **Período Analisado:** 23/11/2026 a 26/11/2026 *(dados de 26/11 parciais até 15:36)*
- **Data de Emissão:** 26/11/2026 16:07 (horário de Brasília)
- **Fontes Oficiais (somente leitura):**
  - `ccp_app.db` (atualização em 26/11/2026 15:37:44)
  - `ccp_data.db` (atualização em 26/11/2026 15:36:26)
- **Base Histórica de Referência (`Base/dia`):** 09/11/2026 a 19/11/2026 (9 dias úteis; 20/11 feriado).

> **Critério Metodológico:** Este relatório avalia **exclusivamente a produção e a atuação individual** registradas no sistema por cada profissional, desconsiderando o volume de ingresso regional de demandas. Os indicadores analisados são: solicitações `Iniciadas`, solicitações `Tratadas` (desdobradas em `Enviadas ao CONDIS`, taxa `% CONDIS`, `Elaboradas / Em Análise`, `Reprovadas / Canceladas` e `Pendentes de Conciliação`), regularidade diária, janela horária de registros, comparativo com a média individual histórica e **retenções individuais em estágios intermediários** (`Em Elaboração` atual, `Em Elaboração > 2 dias` e `Elaboradas / Em Análise > 2 dias`). São classificados como **Pontos de Atenção** não apenas os casos de baixo volume, mas também casos com alto volume de elaboração/tratamento cujo envio efetivo ao CONDIS é reduzido ou que apresentem concentração elevada em `Em Elaboração (+2 dias)` ou `Elaboradas (+2 dias)`. Eventuais desvios devem ser confrontados pela gerência com registros de ponto, férias, folgas, realocações ou dependências de validação externa.

---

## 1. Sumário Executivo — Vetores de Atenção Gerencial

- **Vetor 1 — Alto volume de elaboração/abertura com baixo envio efetivo ao CONDIS:**
  - **Emanuelle Souza Landim (`DV, IJ, PR`)** — `24` iniciadas e `25` tratadas, porém apenas **`3` envios ao CONDIS (`12%`)**; `18` permaneceram em `ELABORADA`.
  - **Ana Paula Alves Gomes da Silva (`AL, IR, TO`)** — `24` iniciadas e `22` tratadas, porém apenas **`6` envios ao CONDIS (`27%`)**; `8` permaneceram em `ELABORADA` e `15` seguem em elaboração.
  - **Débora de Oliveira Lourenço (`TB, UR`)** — `21` iniciadas e `24` tratadas, com **`11` envios ao CONDIS (`46%`)**; `7` permaneceram em `ELABORADA`.
  - **Anderson Henrique dos Santos (`AF, OP, PA`)** — `26` iniciadas e `19` tratadas, com **`9` envios ao CONDIS** (`47%` sobre tratadas; `35%` sobre iniciadas).
  - **Laura Catharina Ferreira Evangelista (`NL, SG, SL`)** — `17` iniciadas e `10` tratadas, com **`6` envios ao CONDIS** (`35%` sobre iniciadas; `10` retidas em elaboração).
  - **Gabriel Leonardo Rodrigues da Silva (`AR, BH`)** — `13` iniciadas e `9` tratadas, com **`4` envios ao CONDIS (`44%`)**.
  - *Nota técnica:* **Gustavo Henrique Andrade Pires (`BT, CL`)** apresenta `% CONDIS` de `46%` (`17` em `37` tratadas), porém esse índice decorre de `14` reprovações/cancelamentos e `6` pendentes de conciliação, com **`0` itens retidos** em `Em Elaboração` ou `ELABORADA`.

- **Vetor 2 — Retenção elevada em `Em Elaboração (+2 dias)`:**
  - **Ana Carolina Moreira Santiago Pereira (`FR, UL`):** **`8` itens** (`100%` de seu estoque em elaboração está parado há mais de 2 dias).
  - **Ana Paula Alves Gomes da Silva (`AL, IR, TO`):** **`6` itens** há mais de 2 dias (de `15` em elaboração).
  - **Laura Catharina Ferreira Evangelista (`NL, SG, SL`):** **`5` itens** há mais de 2 dias (de `10` em elaboração).
  - **Kassius Alves Fargnoli (`JF, JM, SJ`):** **`5` itens** há mais de 2 dias (de `17` em elaboração) — ponto de atenção específico apesar da liderança em volume e envios ao CONDIS.
  - **Luis Alberto de Araujo** *(sem região fixa)*: **`3` itens** há mais de 2 dias (`100%` de seu estoque em elaboração, com `0` envios ao CONDIS).
  - **Gabriel Leandro Ferreira** *(`SubGerencial`)*: **`2` itens** há mais de 2 dias (de `4` em elaboração).

- **Vetor 3 — Retenção elevada em `Elaboradas / Em Análise (+2 dias)`:**
  - **Emanuelle Souza Landim (`DV, IJ, PR`):** **`16` itens** há mais de 2 dias (de `30` abertos no status `ELABORADA`).
  - **Ana Paula Alves Gomes da Silva (`AL, IR, TO`):** **`6` itens** há mais de 2 dias (de `12` abertos no status `ELABORADA`).
  - **Débora de Oliveira Lourenço (`TB, UR`):** **`6` itens** há mais de 2 dias (de `8` abertos no status `ELABORADA`).
  - **Anderson Henrique dos Santos (`AF, OP, PA`):** **`2` itens** há mais de 2 dias (de `6` abertos no status `ELABORADA`).

- **Vetor 4 — Baixa produção consolidada, descontinuidade diária e validação de escala:**
  - **Gabriel Leonardo (`AR, BH`)**, **Laura Catharina (`NL, SG, SL`)**, **Ana Paula (`AL, IR, TO`)**, **Amanda Andrade (`FM, TC, VR`)** (3 dias iniciais de baixa produção) e **Anderson Henrique (`AF, OP, PA`)** concentram os principais desvios de entrega diária.
  - **Sujeitos à validação de escala/ausência:** **Pabliane** (interrompeu registros em 26/11 às `08:04`), **Poliane** (entregou regiões em 24/11 `15:38`), **Luiz Gustavo** (`SubGerencial`, sem registros desde 18/11), **Luiz Henrique** (`SubGerencial`, redução de 75%) e **Priscila** (`SubGerencial`, lote de `15` tratadas às `06:04:05` em 26/11).

---

## 2. Quadro Consolidado de Produção Individual — Equipe Operacional (`Usuario`)

Legenda: `Inic` = Iniciadas; `Trat` = Tratadas Totais; `CONDIS` = Enviadas ao CONDIS; `% CONDIS` = `CONDIS / Trat`; `Elab` = Elaboradas / Em Análise; `R/C` = Reprovadas / Canceladas; `PC` = Pendentes de Conciliação; `EmEl (+2d)` = Estoque em elaboração em 26/11 (entre parênteses, há +2 dias); `ElAb (+2d)` = Pendências em `ELABORADA` na fila de conciliação (entre parênteses, há +2 dias).

| Técnico | Regiões Atuais | Inic | Trat | CONDIS | % CONDIS | Elab | R/C | PC | Diário Trat (23/24/25/26) | Med/d (Base) | EmEl (+2d) | ElAb (+2d) | Classificação Gerencial |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---|
| Kassius Alves Fargnoli | JF, JM, SJ | 49 | 43 | 27 | 63% | 0 | 13 | 3 | 3 / 24 / 13 / 3 | 10,8 (13,6) | 17 (5) | 0 (0) | Alto Volume c/ Ponto de Atenção (EmElab > 2d) |
| Amanda Pires Pardinho | JB, PI, PT, SI | 43 | 33 | 23 | 70% | 0 | 7 | 3 | 11 / 6 / 12 / 4 | 8,3 (10,0) | 11 (0) | 0 (0) | Desempenho Regular a Elevado |
| Kaicke Rafael do Carmo Pereira | CR, GV, IP, RA | 25 | 36 | 22 | 61% | 0 | 8 | 6 | 0 / 15 / 6 / 15 | 9,0 (2,6) | 2 (1) | 0 (0) | Desempenho Regular a Elevado |
| Nathaly Nilza Evangelista de Souza | *(Apoio)* | 13 | 22 | 21 | 95% | 1 | 0 | 0 | 8 / 6 / 4 / 4 | 5,5 (6,3) | 1 (0) | 2 (0) | Desempenho Regular a Elevado |
| Ana Carolina Moreira S. Pereira | FR, UL | 19 | 22 | 21 | 95% | 0 | 0 | 1 | 8 / 6 / 5 / 3 | 5,5 (6,4) | 8 (8) | 1 (1) | Ponto de Atenção (EmElab > 2d / Queda) |
| Pabliane Gonçalves Malheiros | BC, IA, LV | 25 | 32 | 20 | 63% | 0 | 9 | 3 | 7 / 17 / 8 / 0 | 8,0 (8,7) | 1 (0) | 0 (0) | Sujeito à Validação de Escala |
| Eduardo Richelmi F. Miranda | AX, PM | 23 | 26 | 19 | 73% | 0 | 3 | 4 | 10 / 5 / 1 / 10 | 6,5 (2,2) | 6 (1) | 0 (0) | Desempenho Regular a Elevado |
| João Victor Justino da S. Lopes | AG, BD, PO | 24 | 25 | 19 | 76% | 0 | 5 | 1 | 3 / 11 / 2 / 9 | 6,3 (6,6) | 5 (0) | 0 (0) | Desempenho Regular a Elevado |
| Breno Augusto Lage A. e Silva* | LF, PN | 26 | 32 | 18 | 56% | 0 | 4 | 9 | 9 / 1 / 9 / 13 | 8,0 (4,2) | 4 (0) | 0 (0) | Desempenho Regular a Elevado |
| Victor Coelho da Gama | JN, MO, UN | 34 | 31 | 18 | 58% | 0 | 11 | 2 | 6 / 6 / 12 / 7 | 7,8 (7,2) | 2 (1) | 0 (0) | Desempenho Regular a Elevado |
| Gustavo Henrique Andrade Pires | BT, CL | 28 | 37 | 17 | 46% | 0 | 14 | 6 | 7 / 9 / 9 / 12 | 9,3 (7,7) | 0 (0) | 0 (0) | Desempenho Regular a Elevado |
| Alexandre Teixeira Salgado | *(Apoio)* | 6 | 21 | 15 | 71% | 2 | 3 | 1 | 5 / 6 / 6 / 4 | 5,3 (2,9) | 1 (0) | 2 (0) | Desempenho Regular a Elevado |
| Amanda Andrade Abreu | FM, TC, VR | 17 | 20 | 13 | 65% | 0 | 6 | 1 | 4 / 2 / 1 / 13 | 5,0 (5,4) | 4 (1) | 0 (0) | **Atenção Prioritária (Baixa Entrega d23–25)** |
| Poliane Alves Gomes da Silva | *(Entregou d24)* | 10 | 15 | 12 | 80% | 0 | 2 | 1 | 10 / 5 / 0 / 0 | 3,8 (9,0) | 1 (0) | 0 (0) | Sujeito à Validação de Escala |
| Débora de Oliveira Lourenço | TB, UR | 21 | 24 | 11 | 46% | 7 | 3 | 3 | 6 / 8 / 5 / 5 | 6,0 (6,2) | 4 (1) | 8 (6) | **Ponto de Atenção (Baixo CONDIS / Elab. > 2d)** |
| Anderson Henrique dos Santos | AF, OP, PA | 26 | 19 | 9 | 47% | 5 | 5 | 0 | 5 / 2 / 2 / 10 | 4,8 (2,8) | 8 (1) | 6 (2) | **Atenção Prioritária (Baixo CONDIS / Oscilação)** |
| Ana Paula Alves Gomes da Silva | AL, IR, TO | 24 | 22 | 6 | 27% | 8 | 2 | 6 | 0 / 7 / 7 / 8 | 5,5 (7,4) | 15 (6) | 12 (6) | **Atenção Prioritária (Baixo CONDIS / Retenção > 2d)** |
| Laura Catharina F. Evangelista | NL, SG, SL | 17 | 10 | 6 | 60% | 0 | 3 | 1 | 2 / 1 / 5 / 2 | 2,5 (4,2) | 10 (5) | 0 (0) | **Atenção Prioritária (Baixa Entrega / EmElab > 2d)** |
| Gabriel Leonardo R. da Silva | AR, BH | 13 | 9 | 4 | 44% | 0 | 3 | 2 | 4 / 1 / 2 / 2 | 2,3 (0,2) | 0 (0) | 0 (0) | **Atenção Prioritária (Baixa Entrega Efetiva)** |
| Emanuelle Souza Landim | DV, IJ, PR | 24 | 25 | 3 | 12% | 18 | 2 | 2 | 2 / 5 / 8 / 10 | 6,3 (7,7) | 0 (0) | 30 (16) | **Atenção Prioritária (Baixo CONDIS / Elab. > 2d)** |
| Luis Alberto de Araujo | *(Sem reg.)* | 2 | 4 | 0 | 0% | 0 | 0 | 4 | 0 / 0 / 0 / 4 | 1,0 (0,4) | 3 (3) | 0 (0) | Validação de Escala (EmElab > 2d / 0 CONDIS) |
| Pablo Alexandre Rodrigues | *(Sem reg.)* | 0 | 0 | 0 | - | 0 | 0 | 0 | 0 / 0 / 0 / 0 | 0,0 (0,1) | 0 (0) | 0 (0) | Sem Atuação no Período |
| Natália Queiroz da Cruz | *(Sem reg.)* | 0 | 0 | 0 | - | 0 | 0 | 0 | 0 / 0 / 0 / 0 | 0,0 (0,0) | 0 (0) | 0 (0) | Sem Atuação no Período |

*\*Nota aritmética: Breno Augusto Lage Andrade e Silva possui `1` solicitação contabilizada no status `Cadastrada` (`18 CONDIS + 0 Elab + 4 R/C + 9 PC + 1 Cadastrada = 32`).*

---

## 3. Análise Individual por Técnico

### 3.1. Atenção Prioritária — Baixa Produção Efetiva, Baixa Conversão ao CONDIS ou Retenção Crítica

#### 1. Emanuelle Souza Landim (`e241849` | `DV, IJ, PR`)
- **Produção individual (23–26/11):** `24` iniciadas | `25` tratadas (**apenas `3` CONDIS — `12%`**, `18` `ELABORADA`, `2` reprovadas, `2` pend. conciliação) | Média: `6,25/dia` (base `7,7/dia`).
- **Retenção individual:** `0` em elaboração atual; **`30` abertas no status `ELABORADA`**, sendo **`16` há mais de 2 dias**.
- **Detalhamento diário e horários:** `23/11`: `I6/T2` (`08:21–14:56`) | `24/11`: `I8/T5` (`07:32–15:24`) | `25/11`: `I3/T8` (`08:57–16:10`) | `26/11`: `I7/T10` (`07:10–14:30`).
- **Avaliação:** não há indício de ociosidade na abertura ou no horário de trabalho, porém apresenta a **menor taxa de envio efetivo ao CONDIS da equipe (`12%`)**. De cada 25 demandas tratadas, 18 permanecem retidas em `ELABORADA`, somando `16` casos acima de 2 dias. Requer verificação imediata sobre eventual dependência de validador externo ou necessidade de conclusão direta ao CONDIS pela técnica.

#### 2. Ana Paula Alves Gomes da Silva (`e258503` | `AL, IR, TO`)
- **Produção individual (23–26/11):** `24` iniciadas | `22` tratadas (**apenas `6` CONDIS — `27%`**, `8` `ELABORADA`, `2` reprovadas, `6` pend. conciliação) | Média: `5,50/dia` (abaixo da base `7,4/dia`).
- **Retenção individual:** **`15` em elaboração (`6` há mais de 2 dias)** e **`12` abertas em `ELABORADA` (`6` há mais de 2 dias, com origem desde `18/11`)**.
- **Detalhamento diário e horários:** `23/11`: `I6/T0` (`07:31–08:46`, sem registros após esse horário) | `24/11`: `I7/T7` (`07:32–16:20`) | `25/11`: `I6/T7` (`09:29–15:57`) | `26/11`: `I5/T8` (`07:22–15:36`, `0` CONDIS).
- **Avaliação:** reúne três vetores de alerta simultâneos: interrupção de atividade em `23/11` após `08:46`, baixa conversão ao CONDIS (`27%`) e retenção elevada acima de 2 dias tanto em `Em Elaboração` (`6`) quanto em `ELABORADA` (`6`).

#### 3. Laura Catharina Ferreira Evangelista (`c058798` | `NL, SG, SL`)
- **Produção individual (23–26/11):** `17` iniciadas | `10` tratadas (`6` CONDIS — `60%` sobre tratadas e **`35%` sobre iniciadas**, `3` reprovadas, `1` pend. conciliação) | Média: `2,50/dia` (retração de 40% ante a base `4,2/dia`).
- **Retenção individual:** **`10` em elaboração (`5` há mais de 2 dias)** | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I2/T2` (`14:06–16:20`) | `24/11`: `I7/T1` (`09:05–15:11`, `0` CONDIS) | `25/11`: `I6/T5` (`09:29–16:30`) | `26/11`: `I2/T2` (`10:23–14:00`, `0` CONDIS).
- **Contexto operacional:** sem registros entre `18/11` e a manhã de `23/11`; reassumiu `SG` e `SL` (`23/11 16:40`) e recebeu `NL` (`24/11 15:38`).
- **Avaliação:** baixa conclusão efetiva aliada a represamento de `Em Elaboração (+2 dias)`. Abre solicitações sem finalizá-las (`17` iniciadas para apenas `6` envios ao CONDIS) e registrou `0` envios ao CONDIS nos dias 24 e 26/11.

#### 4. Gabriel Leonardo Rodrigues da Silva (`c059565` | `AR, BH`)
- **Produção individual (23–26/11):** `13` iniciadas | `9` tratadas (`4` CONDIS — `44%`, `2` reprovadas, `1` cancelada, `2` pend. conciliação) | Média: `2,25/dia`.
- **Retenção individual:** `0` em elaboração atual | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I2/T4` (`14:49–16:33`) | `24/11`: `I5/T1` (`10:38–16:50`, `0` CONDIS) | `25/11`: `I3/T2` (`08:26–16:16`) | `26/11`: `I3/T2` (`09:40–13:54`).
- **Contexto operacional:** retornou de período sem registros desde `10/11`, assumindo `AR` (`23/11 16:40`) e `BH` (`24/11 15:38`).
- **Avaliação:** apresenta o menor volume efetivo de conclusão entre os técnicos ativos. Mesmo desconsiderando a manhã de `23/11`, somou apenas `5` tratadas entre terça e quinta-feira (`3` envios ao CONDIS).

#### 5. Anderson Henrique dos Santos (`c060097` | `AF, OP, PA`)
- **Produção individual (23–26/11):** `26` iniciadas | `19` tratadas (`9` CONDIS — `47%` sobre tratadas e **`35%` sobre iniciadas**, `5` `ELABORADA`, `5` reprovadas) | Média: `4,75/dia` (base `2,8/dia` influenciada por semana `09–13/11`).
- **Retenção individual:** `8` em elaboração (`1` há mais de 2 dias) e **`6` abertas em `ELABORADA` (`2` há mais de 2 dias)**.
- **Detalhamento diário e horários:** `23/11`: `I5/T5` (`08:58–16:26`) | `24/11`: `I2/T2` (`07:39–16:13`, `0` CONDIS) | `25/11`: `I15/T2` (`07:54–16:30`, `1` CONDIS) | `26/11`: `I4/T10` (`08:28–15:12`, `6` CONDIS).
- **Avaliação:** dois dias úteis seguidos de entrega mínima (`24` e `25/11`: `4` tratadas e `1` CONDIS), concentração de `15` aberturas em `25/11` sem fechamento proporcional e baixa conversão global ao CONDIS (`9` de `26` iniciadas), mantendo `2` itens em `ELABORADA > 2 dias`.

#### 6. Amanda Andrade Abreu (`e258504` | `FM, TC, VR`)
- **Produção individual (23–26/11):** `17` iniciadas | `20` tratadas (`13` CONDIS — `65%`, `5` reprovadas, `1` cancelada, `1` pend. conciliação) | Média: `5,00/dia` (próxima à base `5,4/dia`).
- **Retenção individual:** `4` em elaboração (`1` há mais de 2 dias) | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I3/T4` (`10:19–16:08`) | `24/11`: `I5/T2` (`10:51–16:50`, `0` CONDIS) | `25/11`: `I5/T1` (`11:20–17:33`) | `26/11`: `I4/T13` (`06:04–12:37`, incluindo `2` reprovações às `06:04` em `PS` e `8` CONDIS).
- **Avaliação:** produtividade muito reduzida por três dias úteis consecutivos (`23` a `25/11`: `7` tratadas e `5` CONDIS no acumulado), sempre com primeiro registro diário após `10:19–11:20`. O pico de `26/11` atenuou a média final, mas a regularidade exige acompanhamento.

---

### 3.2. Pontos de Atenção Operacional — Retenção > 2 Dias ou Queda de Ritmo

#### 7. Ana Carolina Moreira Santiago Pereira (`e266221` | `FR, UL`)
- **Produção individual (23–26/11):** `19` iniciadas | `22` tratadas (`21` CONDIS — `95%`, `0` reprovadas, `1` pend. conciliação) | Média: `5,50/dia` (base `6,4/dia`).
- **Retenção individual:** **`8` em elaboração, todos há mais de 2 dias** (maior retenção da equipe nesse indicador) e `1` em `ELABORADA` há mais de 2 dias.
- **Detalhamento diário e horários:** `23/11`: `I8/T8` (`09:42–17:48`) | `24/11`: `I4/T6` (`08:39–17:02`) | `25/11`: `I4/T5` (`08:12–16:04`) | `26/11`: `I3/T3` (`09:04–10:59`).
- **Avaliação:** embora converta `95%` do que trata para o CONDIS, apresenta desaceleração diária contínua (`8 → 6 → 5 → 3`) e mantém **`8` demandas travadas em `Em Elaboração (+2 dias)`**, demandando destravamento imediato.

#### 8. Débora de Oliveira Lourenço (`e265152` | `TB, UR`)
- **Produção individual (23–26/11):** `21` iniciadas | `24` tratadas (`11` CONDIS — `46%`, `7` `ELABORADA`, `3` reprovadas, `3` pend. conciliação) | Média: `6,00/dia` (base `6,2/dia`).
- **Retenção individual:** `4` em elaboração (`1` há mais de 2 dias) e **`8` abertas em `ELABORADA`, sendo `6` há mais de 2 dias**.
- **Detalhamento diário e horários:** `23/11`: `I6/T6` (`08:21–16:20`) | `24/11`: `I8/T8` (`10:11–16:07`) | `25/11`: `I5/T5` (`07:41–15:12`) | `26/11`: `I2/T5` (`09:34–12:54`).
- **Avaliação:** volume diário estável, porém com baixa efetividade de envio ao CONDIS (`46%`) e **acúmulo expressivo de `6` itens em `ELABORADA (+2 dias)`**.

#### 9. Kassius Alves Fargnoli (`e248824` | `JF, JM, SJ`)
- **Produção individual (23–26/11):** `49` iniciadas | `43` tratadas (`27` CONDIS — `63%`, `13` reprovadas, `3` pend. conciliação) | Média: `10,75/dia` (base `13,6/dia`).
- **Retenção individual:** **`17` em elaboração, sendo `5` há mais de 2 dias** | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I16/T3` (`08:40–16:39`) | `24/11`: `I7/T24` (`07:52–15:18`) | `25/11`: `I13/T13` (`08:19–16:48`) | `26/11`: `I13/T3` (`07:52–13:48`).
- **Avaliação:** lidera a equipe em volume total e em envios ao CONDIS (`27`). Ainda assim, figura como **ponto de atenção por retenção em elaboração**, acumulando `17` solicitações em aberto (`5` há mais de 2 dias) decorrentes da operação em grandes lotes de abertura.

---

### 3.3. Desempenho Regular a Elevado

#### 10. Amanda Pires Pardinho (`e269994` | `JB, PI, PT, SI`)
- **Produção individual (23–26/11):** `43` iniciadas | `33` tratadas (`23` CONDIS — `70%`, `7` reprovadas, `3` pend. conciliação) | Média: `8,25/dia` (base `10,0/dia`).
- **Retenção individual:** `11` em elaboração recentes (`0` há mais de 2 dias) | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I10/T11` (`08:01–16:08`) | `24/11`: `I9/T6` (`07:18–16:13`) | `25/11`: `I13/T12` (`07:28–16:16`) | `26/11`: `I11/T4` (`08:11–15:30`).
- **Avaliação:** segundo maior volume de envios ao CONDIS, atuação regular em todos os dias e `0` retenções acima de 2 dias.

#### 11. Kaicke Rafael do Carmo Pereira (`c060148` | `CR, GV, IP, RA`)
- **Produção individual (23–26/11):** `25` iniciadas | `36` tratadas (`22` CONDIS — `61%`, `8` reprovadas, `6` pend. conciliação) | Média: `9,00/dia` (base `2,6/dia`).
- **Retenção individual:** `2` em elaboração (`1` há mais de 2 dias) | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I5/T0` (`07:37–11:10`) | `24/11`: `I10/T15` (`09:12–17:30`) | `25/11`: `I4/T6` (`09:36–16:30`) | `26/11`: `I6/T15` (`09:16–15:36`).
- **Avaliação:** terceiro maior volume de envios ao CONDIS e baixa retenção, com recuperação expressiva após a segunda-feira (`23/11`) sem conclusões após `11:10`.

#### 12. Nathaly Nilza Evangelista de Souza (`e268084` | Apoio sem região fixa)
- **Produção individual (23–26/11):** `13` iniciadas | `22` tratadas (`21` CONDIS — `95%`, `1` `ELABORADA`, `0` reprovadas) | Média: `5,50/dia` (base `6,3/dia`).
- **Retenção individual:** `1` em elaboração recente (`0` há +2d) e `2` em `ELABORADA` recentes (`0` há +2d).
- **Detalhamento diário e horários:** `23/11`: `I3/T8` (`08:07–16:01`) | `24/11`: `I3/T6` (`07:24–14:33`) | `25/11`: `I5/T4` (`08:12–15:57`) | `26/11`: `I2/T4` (`08:04–11:55`).
- **Avaliação:** atuação transversal consistente em sete regiões (`AR, AX, BH, BT, JB, PM, TB`), com `95%` de envio efetivo ao CONDIS e `0` retenções acima de 2 dias.

#### 13. Eduardo Richelmi Fernandes Miranda (`c060667` | `AX, PM`)
- **Produção individual (23–26/11):** `23` iniciadas | `26` tratadas (`19` CONDIS — `73%`, `3` reprovadas, `4` pend. conciliação) | Média: `6,50/dia` (base `2,2/dia`).
- **Retenção individual:** `6` em elaboração (`1` há mais de 2 dias) | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I9/T10` (`08:07–16:14`) | `24/11`: `I5/T5` (`07:59–16:01`) | `25/11`: `I5/T1` (`08:45–17:30`, `0` CONDIS) | `26/11`: `I4/T10` (`07:46–15:30`).
- **Avaliação:** produção consolidada sólida e bem superior à média histórica, com oscilação negativa pontual em `25/11` compensada no dia seguinte.

#### 14. João Victor Justino da Silva Lopes (`e261990` | `AG, BD, PO`)
- **Produção individual (23–26/11):** `24` iniciadas | `25` tratadas (`19` CONDIS — `76%`, `5` reprovadas, `1` pend. conciliação) | Média: `6,25/dia` (base `6,6/dia`).
- **Retenção individual:** `5` em elaboração recentes (`0` há mais de 2 dias) | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I6/T3` (`08:01–16:14`) | `24/11`: `I6/T11` (`08:25–16:13`) | `25/11`: `I6/T2` (`09:43–16:04`) | `26/11`: `I6/T9` (`09:47–13:25`).
- **Avaliação:** desempenho aderente ao padrão histórico, com `76%` de envio ao CONDIS e `0` retenções acima de 2 dias.

#### 15. Breno Augusto Lage Andrade e Silva (`c060658` | `LF, PN`)
- **Produção individual (23–26/11):** `26` iniciadas | `32` tratadas (`18` CONDIS — `56%`, `4` reprovadas, `9` pend. conciliação, `1` cadastrada) | Média: `8,00/dia` (base `4,2/dia`).
- **Retenção individual:** `4` em elaboração recentes (`0` há mais de 2 dias) | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I6/T9` (`08:33–16:26`) | `24/11`: `I6/T1` (`08:31–16:01`) | `25/11`: `I6/T9` (`08:00–15:18`) | `26/11`: `I8/T13` (`08:04–15:36`).
- **Avaliação:** produtividade expressivamente superior à base histórica e `0` retenções acima de 2 dias.

#### 16. Victor Coelho da Gama (`c060327` | `JN, MO, UN`)
- **Produção individual (23–26/11):** `34` iniciadas | `31` tratadas (`18` CONDIS — `58%`, `10` reprovadas, `1` cancelada, `2` pend. conciliação) | Média: `7,75/dia` (base `7,2/dia`).
- **Retenção individual:** `2` em elaboração (`1` há mais de 2 dias) | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I10/T6` (`08:14–17:36`) | `24/11`: `I8/T6` (`08:31–17:30`) | `25/11`: `I10/T12` (`07:47–16:48`) | `26/11`: `I6/T7` (`08:16–10:47`).
- **Avaliação:** desempenho regular, consistente e com baixa retenção intermediária.

#### 17. Gustavo Henrique Andrade Pires (`e270047` | `BT, CL`)
- **Produção individual (23–26/11):** `28` iniciadas | `37` tratadas (`17` CONDIS — `46%`, `12` reprovadas, `2` canceladas, `6` pend. conciliação) | Média: `9,25/dia` (base `7,7/dia`).
- **Retenção individual:** `0` em elaboração | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I4/T7` (`10:31–16:58`) | `24/11`: `I7/T9` (`11:04–18:17`) | `25/11`: `I9/T9` (`08:06–17:52`) | `26/11`: `I8/T12` (`08:46–15:30`).
- **Avaliação:** volume diário crescente e superior à base histórica, com `0` itens retidos. A taxa de `46%` ao CONDIS decorre de `14` reprovações/cancelamentos e `6` pendentes de conciliação (e não de retenção em `ELABORADA`).

#### 18. Alexandre Teixeira Salgado (`c060795` | Apoio sem região fixa)
- **Produção individual (23–26/11):** `6` iniciadas | `21` tratadas (`15` CONDIS — `71%`, `3` reprovadas, `2` `ELABORADA`, `1` pend. conciliação) | Média: `5,25/dia` (base `2,9/dia`).
- **Retenção individual:** `1` em elaboração recente (`0` há +2d) e `2` em `ELABORADA` recentes (`0` há +2d).
- **Detalhamento diário e horários:** `23/11`: `I0/T5` (`08:21–14:43`) | `24/11`: `I2/T6` (`08:59–16:56`) | `25/11`: `I3/T6` (`07:34–16:36`) | `26/11`: `I1/T4` (`09:34–14:06`).
- **Avaliação:** constância diária em apoio a seis regiões (`AR, BH, BT, MO, PM, PO`), superando a própria média histórica com `0` retenções acima de 2 dias.

---

### 3.4. Sujeitos à Validação de Escala / Ausência / Sem Atuação

#### 19. Pabliane Gonçalves Malheiros (`e213727` | `BC, IA, LV`)
- **Produção individual (23–26/11):** `25` iniciadas | `32` tratadas (`20` CONDIS — `63%`, `8` reprovadas, `1` cancelada, `3` pend. conciliação) | Média: `8,00/dia` (base `8,7/dia`).
- **Retenção individual:** `1` em elaboração recente (`0` há +2d) | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I7/T7` (`10:51–16:39`) | `24/11`: `I13/T17` (`11:04–17:33`) | `25/11`: `I4/T8` (`09:36–17:30`) | `26/11`: `I1/T0` (`08:04`, único registro do dia).
- **Avaliação:** produção elevada entre 23 e 25/11; a interrupção dos registros em `26/11` após `08:04` requer confirmação de eventual ausência ou ocorrência operacional.

#### 20. Poliane Alves Gomes da Silva (`c060556` | Transferiu `BH, NL` em `24/11 15:38`)
- **Produção individual (23–26/11):** `10` iniciadas | `15` tratadas (`12` CONDIS — `80%`, `2` reprovadas, `1` pend. conciliação) | Média no período: `3,75/dia` (`7,5/dia` nos dois dias ativos; base `9,0/dia`).
- **Retenção individual:** `1` em elaboração recente (`0` há +2d) | `0` em `ELABORADA`.
- **Detalhamento diário e horários:** `23/11`: `I6/T10` (`07:12–14:56`) | `24/11`: `I3/T5` (`07:18–11:31`) | `25/11`: sem registros | `26/11`: `I1/T0` (`10:59`).
- **Avaliação:** manteve produtividade elevada até a transferência de suas regiões em `24/11`; ausência de conclusões em `25` e `26/11` é compatível com folga, desligamento de escala ou realocação.

#### 21. Luis Alberto de Araujo (`c055288` | Sem região fixa)
- **Produção individual (23–26/11):** `2` iniciadas (`24/11` `14:26–14:39`) | `4` tratadas (`26/11` `10:04–10:11`, todas pendentes de conciliação em `BT`) | **`0` CONDIS (`0%`)** | **`3` itens em `Em Elaboração (+2 dias)`**. Base histórica: `0,4/dia`.
- **Avaliação:** atuação pontual, sem envios ao CONDIS e com `3` itens travados em elaboração há mais de 2 dias; validar se exerce outra atribuição fora do fluxo padrão do GDIS-PM.

#### 22. Pablo Alexandre Rodrigues (`c053332`) e 23. Natália Queiroz da Cruz (`e234466`)
- **Produção individual (23–26/11):** `0` iniciadas e `0` tratadas (Pablo com último registro em `09/11`; Natália sem histórico de ações no sistema).
- **Avaliação:** sem atuação operacional registrada no período; validar status funcional/cadastral.
- *(Nota: Flávio Horácio de Jesus — `c060672` — encontra-se marcado como desligado no cadastro e não integra a apuração.)*

---

## 4. Quadro Consolidado — Perfis `ADM`, `SubGerencial` e `Gerencial`

Estes perfis não integram a escala operacional padrão de `Usuario`, sendo apresentados separadamente para rastreabilidade gerencial.

| Nome | Nível | Regiões Atuais | Inic | Trat | CONDIS | % CONDIS | Elab | R/C | PC | Diário Trat (23/24/25/26) | Base/d | EmEl (+2d) | Observação Objetiva |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| Kennedy Vieira Garito | ADM | - | 23 | 29 | 21 | 72% | 1 | 1 | 6 | 4 / 8 / 8 / 9 | 9,3 | 0 (0) | Atuação transversal constante em 16 regiões; `1` item em `ELABORADA` recente. |
| Guilherme Junior dos A Xavier | SubGerencial | *(Entregou IP, GV d24)* | 3 | 23 | 2 | 9% | 0 | 19 | 2 | 2 / 20 / 1 / 0 | 10,6 | 0 (0) | 83% das tratadas foram reprovações/cancelamentos (17 em 24/11); sem ações após entrega das regiões. |
| Priscila Frances dos Santos | SubGerencial | PS *(desde d24 15:38)* | 0 | 15 | 0 | 0% | 0 | 12 | 3 | 0 / 0 / 0 / 15 | 1,3 | 0 (0) | Sem ações em 23–25/11; 15 tratadas registradas em lote às `06:04:05` de `26/11` (`12` reprovadas, `0` CONDIS). |
| Gabriel Leandro Ferreira | SubGerencial | - | 7 | 7 | 6 | 86% | 0 | 1 | 0 | 2 / 0 / 4 / 1 | 0,0 | 4 (2) | Retomou após `06/11`; sem ações em `24/11`; **ponto de atenção: `2` itens em `Em Elaboração (+2d)`**. |
| Luiz Henrique Bernardo | SubGerencial | - | 1 | 6 | 3 | 50% | 0 | 1 | 2 | 3 / 1 / 1 / 1 | 6,0 | 0 (0) | Redução de 75% ante sua base (`27`/semana nas 3 semanas anteriores); validar alocação gerencial. |
| Luiz Gustavo Carmo de Araujo | SubGerencial | - | 0 | 0 | 0 | - | 0 | 0 | 0 | 0 / 0 / 0 / 0 | 5,7 | 0 (0) | Sem registros desde `18/11` (base anterior de `24–35`/semana); validar férias/afastamento. |
| Vinicius Augusto Americo | Gerencial | - | 0 | 0 | 0 | - | 0 | 0 | 0 | 0 / 0 / 0 / 0 | 0,4 | 1 (1) | Sem atuação operacional no período; mantém `1` item em `Em Elaboração (+2d)` em `BH`. |
| Gilberto Cugola Ventura | Gerencial | - | 0 | 0 | 0 | - | 0 | 0 | 0 | 0 / 0 / 0 / 0 | 0,0 | 0 (0) | Perfil exclusivamente gerencial. |
| Rodrigo Pereira da Silva | Gerencial | - | 0 | 0 | 0 | - | 0 | 0 | 0 | 0 / 0 / 0 / 0 | 0,0 | 0 (0) | Perfil exclusivamente gerencial. |

---

## 5. Recomendações e Verificações Gerenciais Prévias

1. **Conferência de escala, férias e ponto:** validar a situação funcional de **Pabliane** (26/11), **Poliane** (25–26/11), **Luiz Gustavo** (período integral), **Luiz Henrique** (eventual dedicação gerencial), **Gabriel Leonardo** (manhã de 23/11), **Laura** (manhã de 23/11), **Ana Paula** (23/11 após `08:46`) e **Kaicke** (23/11 após `11:10`).
2. **Auditoria do lote matinal de `26/11` às `06:04:05` em `PS`:** verificar se as `12` reprovações atribuídas a **Priscila** e as `2` atribuídas a **Amanda Andrade** decorreram de tratamento manual noturno/madrugada ou de cancelamento em lote no sistema de origem (GDIS-PM).
3. **Plano de ação sobre baixa conversão ao CONDIS e `Elaboradas (+2 dias)`:** apurar com **Emanuelle** (`12%` CONDIS | `16` `ELABORADA > 2d` de `30`), **Ana Paula** (`27%` CONDIS | `6` `ELABORADA > 2d` de `12`), **Débora** (`46%` CONDIS | `6` `ELABORADA > 2d` de `8`) e **Anderson** (`47%` CONDIS | `2` `ELABORADA > 2d` de `6`) se existe bloqueio de validador/revisor externo ou necessidade de envio direto ao CONDIS.
4. **Destravamento imediato de `Em Elaboração (+2 dias)`:** cobrar regularização dos itens travados há mais de 2 dias sob responsabilidade de **Ana Carolina** (`8`), **Ana Paula** (`6`), **Laura** (`5`), **Kassius** (`5`), **Luis Alberto** (`3`) e **Gabriel Leandro** (`2`).
