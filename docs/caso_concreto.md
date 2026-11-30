# Caso concreto: passo a passo

Gerado por `scripts/caso_concreto.py` em 30/11/2026, com o catálogo e os parâmetros atuais. Os números saem das mesmas funções usadas pelo app.

> ⚠️ **Valores simulados neste caso** (modo demonstração): fim_suporte, preco_brl, satisfacao. Depois do preenchimento manual, rode o script de novo para atualizar os números.

## 1. Entradas do usuário

| Entrada | Valor |
|---|---|
| Aparelho atual | Samsung Galaxy A54 5G |
| Revenda atual (R_atual,0) | R$ 1.650,00 |
| Gasto previsto por ano (G_ano) | R$ 450,00 |
| Condição / saúde da bateria / atende | boa / 85% / sim |
| Modelo pretendido | Samsung Galaxy S24 5G |
| Total pago (T), à vista | R$ 5.400,00 |
| Horizonte (H) | 3 anos |
| Pesos (normalizados) | Câmera 15%, Processamento 15%, Bateria 15%, Segurança (suporte) 15%, Armazenamento 10%, Satisfação 10%, Custo líquido 20% |

## 2. Dados do catálogo

| modelo | segmento (k-means) | câmera | processamento | bateria | armazenamento | satisfação | a | d | fim do suporte | preço catálogo |
|---|---|---|---|---|---|---|---|---|---|---|
| Samsung Galaxy A54 5G | Forte em bateria, mediano nos demais | 5,180 | 6,740 | 5,610 | 5,070 | 6,840 | 0,696 | 0,063 | 2028-03 | R$ 2.050,00 |
| Samsung Galaxy S24 5G | Forte em câmera, processamento e armazenamento, fraco em bateria | 5,180 | 8,540 | 0,840 | 8,450 | 6,840 | 0,526 | 0,067 | 2031-01 | R$ 5.200,00 |

As notas vêm da **sumarização** (percentil no catálogo). `a` e `d` vêm da **regressão** (random forest, mediana do segmento). A satisfação vem do **classificador** (por marca). Fontes: preço: SIMULADO (preço Índia × câmbio 0.065); suporte: calculado: lançamento 2023-03 + 5 anos (política oficial) — https://news.samsung.com/global/the-samsung-galaxy-a54-5g-and-galaxy-a34-5g-awesome-experiences-for-all; satisfação: classificador (reviews Amazon, por marca).

## 3. Reprodução da fórmula da proposta

Parâmetros da proposta: `d` = 0,30, revenda do novo partindo do preço (`a` = 1) e G = 450 como **gasto único**.

| H | R_atual,H | C_manter = G − R_atual,H | R_novo,H | C_trocar = T − R_atual,0 − R_novo,H | Saldo |
|---|---|---|---|---|---|
| 1 | R$ 1.155,00 | −R$ 705,00 | R$ 3.780,00 | −R$ 30,00 | **−R$ 675,00** |
| 2 | R$ 808,50 | −R$ 358,50 | R$ 2.646,00 | R$ 1.104,00 | **−R$ 1.462,50** |
| 3 | R$ 565,95 | −R$ 115,95 | R$ 1.852,20 | R$ 1.897,80 | **−R$ 2.013,75** |

O resultado bate com o caso de referência: **−675; −1.463; −2.014** (arredondados). O teste `test_caso_referencia_gasto_unico` verifica esses valores.

## 4. Modelo financeiro do TrocaCerta

O protótipo trata G como **anual** e usa `a` e `d` estimados. Atual: d = 0,0628. Novo: a = 0,5262, d = 0,0670, logo R_novo,0 = R$ 5.400,00 × 0,5262 = R$ 2.841,48.

| H | R_atual,H | C_manter = G·H − R_atual,H | R_novo,H | C_trocar | Saldo |
|---|---|---|---|---|---|
| 1 | R$ 1.546,38 | −R$ 1.096,38 | R$ 2.651,10 | R$ 1.098,90 | **−R$ 2.195,28** |
| 2 | R$ 1.449,27 | −R$ 549,27 | R$ 2.473,48 | R$ 1.276,52 | **−R$ 1.825,79** |
| 3 | R$ 1.358,25 | −R$ 8,25 | R$ 2.307,75 | R$ 1.442,25 | **−R$ 1.450,50** |
| 4 | R$ 1.272,96 | R$ 527,04 | R$ 2.153,13 | R$ 1.596,87 | **−R$ 1.069,82** |
| 5 | R$ 1.193,01 | R$ 1.056,99 | R$ 2.008,87 | R$ 1.741,13 | **−R$ 684,14** |

Em H = 3, o saldo do pretendido é **−R$ 1.450,50** (manter sai mais barato). A queda imediata de valor do aparelho novo (`a` < 1) pesa contra a troca.

## 5. Ajustes do aparelho atual

- Fator de condição (boa) = 0,90, aplicado a câmera, processamento e bateria.
- Bateria × saúde: 5,61 × 0,90 × 0,85 = 4,29.
- Segurança = min(meses restantes, 12H)/(12H) × 10 = min(16, 36)/36 × 10 = 4,44.
- 'Atende = sim': sem redução.

## 6. Alternativas comparáveis

São o pretendido mais os modelos do mesmo segmento (k-means) com preço até ±30% de R$ 5.400,00, no máximo 6 contando *manter*: Manter: Samsung Galaxy A54 5G, Samsung Galaxy S21 Plus 5G, Xiaomi 13 Pro 5G, Samsung Galaxy S26 FE, Samsung Galaxy Note 20, Samsung Galaxy S24 5G.

## 7. TOPSIS passo a passo

**7.1 Matriz de decisão** (notas de 0 a 10; custo em R$ no horizonte):

| Alternativa | Câmera | Processamento | Bateria | Segurança (suporte) | Armazenamento | Satisfação | Custo líquido |
|---|---|---|---|---|---|---|---|
| Manter: Samsung Galaxy A54 5G | 4,66 | 6,07 | 4,29 | 4,44 | 5,07 | 6,84 | -8,25 |
| Samsung Galaxy S21 Plus 5G | 8,05 | 8,22 | 2,48 | 10,00 | 8,45 | 6,84 | 1.551,05 |
| Xiaomi 13 Pro 5G | 5,18 | 8,76 | 2,59 | 10,00 | 8,45 | 6,56 | 1.539,59 |
| Samsung Galaxy S26 FE | 5,18 | 8,07 | 2,70 | 10,00 | 5,07 | 6,84 | 1.498,94 |
| Samsung Galaxy Note 20 | 8,05 | 7,14 | 1,25 | 10,00 | 8,45 | 6,84 | 1.551,05 |
| Samsung Galaxy S24 5G | 5,18 | 8,54 | 0,84 | 10,00 | 8,45 | 6,84 | 1.442,25 |

Como há custo ≤ 0, o custo foi transladado para x − mín + 1 antes da normalização (mín = −R$ 8,25). A ordem se mantém.


**7.2 Matriz normalizada R = x / √(Σx²):**

| Alternativa | Câmera | Processamento | Bateria | Segurança (suporte) | Armazenamento | Satisfação | Custo líquido |
|---|---|---|---|---|---|---|---|
| Manter: Samsung Galaxy A54 5G | 0,3062 | 0,3153 | 0,6716 | 0,1949 | 0,2762 | 0,4110 | 0,0003 |
| Samsung Galaxy S21 Plus 5G | 0,5287 | 0,4273 | 0,3881 | 0,4386 | 0,4603 | 0,4110 | 0,4571 |
| Xiaomi 13 Pro 5G | 0,3402 | 0,4553 | 0,4053 | 0,4386 | 0,4603 | 0,3942 | 0,4538 |
| Samsung Galaxy S26 FE | 0,3402 | 0,4195 | 0,4225 | 0,4386 | 0,2762 | 0,4110 | 0,4419 |
| Samsung Galaxy Note 20 | 0,5287 | 0,3711 | 0,1956 | 0,4386 | 0,4603 | 0,4110 | 0,4571 |
| Samsung Galaxy S24 5G | 0,3402 | 0,4439 | 0,1315 | 0,4386 | 0,4603 | 0,4110 | 0,4253 |

**7.3 Matriz ponderada V = w × R:**

| Alternativa | Câmera | Processamento | Bateria | Segurança (suporte) | Armazenamento | Satisfação | Custo líquido |
|---|---|---|---|---|---|---|---|
| Manter: Samsung Galaxy A54 5G | 0,0459 | 0,0473 | 0,1007 | 0,0292 | 0,0276 | 0,0411 | 0,0001 |
| Samsung Galaxy S21 Plus 5G | 0,0793 | 0,0641 | 0,0582 | 0,0658 | 0,0460 | 0,0411 | 0,0914 |
| Xiaomi 13 Pro 5G | 0,0510 | 0,0683 | 0,0608 | 0,0658 | 0,0460 | 0,0394 | 0,0908 |
| Samsung Galaxy S26 FE | 0,0510 | 0,0629 | 0,0634 | 0,0658 | 0,0276 | 0,0411 | 0,0884 |
| Samsung Galaxy Note 20 | 0,0793 | 0,0557 | 0,0293 | 0,0658 | 0,0460 | 0,0411 | 0,0914 |
| Samsung Galaxy S24 5G | 0,0510 | 0,0666 | 0,0197 | 0,0658 | 0,0460 | 0,0411 | 0,0851 |

**7.4 Soluções ideais** (máximo nos benefícios e mínimo no custo para A+; o inverso para A−):

|  | Câmera | Processamento | Bateria | Segurança (suporte) | Armazenamento | Satisfação | Custo líquido |
|---|---|---|---|---|---|---|---|
| A+ (ideal positivo) | 0,0793 | 0,0683 | 0,1007 | 0,0658 | 0,0460 | 0,0411 | 0,0001 |
| A− (ideal negativo) | 0,0459 | 0,0473 | 0,0197 | 0,0292 | 0,0276 | 0,0394 | 0,0914 |
| peso w | 0,1500 | 0,1500 | 0,1500 | 0,1500 | 0,1000 | 0,1000 | 0,2000 |

**7.5 Distâncias e proximidade:**

| Alternativa | D+ | D− | C = D−/(D+ + D−) | posição |
|---|---|---|---|---|
| Manter: Samsung Galaxy A54 5G | 0,0568 | 0,1221 | 0,6824 | 1º |
| Samsung Galaxy S21 Plus 5G | 0,1009 | 0,0675 | 0,4009 | 2º |
| Xiaomi 13 Pro 5G | 0,1031 | 0,0619 | 0,3752 | 3º |
| Samsung Galaxy S26 FE | 0,1018 | 0,0594 | 0,3684 | 4º |
| Samsung Galaxy Note 20 | 0,1166 | 0,0544 | 0,3179 | 5º |
| Samsung Galaxy S24 5G | 0,1208 | 0,0460 | 0,2758 | 6º |

## 8. Regras e veredito

- Suporte do atual: 16 meses contra o limite de 6 → regra não acionada.
- Atende às necessidades: sim → regra não acionada.
- Sem regra acionada, vale o TOPSIS entre as comparáveis.

**Veredito: Manter o atual.** Manter o Samsung Galaxy A54 5G ficou acima de todas as alternativas comparáveis (mesmo segmento e faixa de preço) no TOPSIS (proximidade 0,682 contra 0,401 de Samsung Galaxy S21 Plus 5G).

| Indicador | Valor |
|---|---|
| Adequação atual | 5,14 / 10 |
| Adequação do Samsung Galaxy S24 5G | 6,52 / 10 |
| Ganho de adequação | 1,38 |
| Saldo em 3 anos | −R$ 1.450,50 |
| Custo por ponto ganho | R$ 1.052,63 |
| Posição de *manter* / do pretendido | 1º / 6º de 6 |

## 9. Análise de sensibilidade

Cada peso foi variado em ±20% (com renormalização) e a taxa `d` de todos os modelos em ±10 p.p. O veredito se manteve em **100%** dos cenários, e o 1º lugar do ranking em **100%**.

| Parâmetro | Variação | Veredito | 1º lugar | Margem (troca − manter) | Mantém? |
|---|---|---|---|---|---|
| Câmera | -20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,3067 | sim |
| Câmera | +20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2537 | sim |
| Processamento | -20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2896 | sim |
| Processamento | +20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2720 | sim |
| Bateria | -20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2695 | sim |
| Bateria | +20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2934 | sim |
| Segurança (suporte) | -20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,3121 | sim |
| Segurança (suporte) | +20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2485 | sim |
| Armazenamento | -20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2889 | sim |
| Armazenamento | +20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2727 | sim |
| Satisfação | -20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2815 | sim |
| Satisfação | +20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2815 | sim |
| Custo líquido | -20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2140 | sim |
| Custo líquido | +20% | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,3413 | sim |
| Taxa de depreciação d (todos os modelos) | -10 p.p. | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2814 | sim |
| Taxa de depreciação d (todos os modelos) | +10 p.p. | Manter o atual | Manter: Samsung Galaxy A54 5G | -0,2228 | sim |

**Pontos de virada.** Cada parâmetro foi varrido sozinho até o veredito mudar. Para os pesos, o valor é a parcela do critério no total, com os demais pesos redistribuídos na proporção original:

| Parâmetro | Valor atual | Virada em | Novo veredito |
|---|---|---|---|
| Câmera (parcela do peso) | 15% | 34% | Vale a pena trocar |
| Processamento (parcela do peso) | 15% | 44% | Vale a pena trocar |
| Bateria (parcela do peso) | 15% | — | não vira na faixa testada |
| Segurança (suporte) (parcela do peso) | 15% | 32% | Vale a pena trocar |
| Armazenamento (parcela do peso) | 10% | 37% | Vale a pena trocar |
| Satisfação (parcela do peso) | 10% | — | não vira na faixa testada |
| Custo líquido (parcela do peso) | 20% | 4% | Vale a pena trocar |
| Taxa de depreciação d (deslocamento) | 0 p.p. | — | não vira na faixa testada |
| Preço do pretendido (R$) | R$ 5.400,00 | R$ 3.111,75 | Vale a pena trocar |

A grade tem 41 pontos por parâmetro. A virada é o ponto médio entre os dois pontos vizinhos da grade em que o veredito muda. Faixas testadas: pesos de 0% a 95%, `d` de −30 a +50 p.p., preço de 30% a 200% do informado.

