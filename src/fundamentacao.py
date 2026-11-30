"""Fundamentação teórica do TrocaCerta: de onde vem cada variável, método, fórmula e ferramenta.

Conteúdo estático, exibido na aba "Fundamentação" da página de validação.
As chaves de citação (ex.: "Hwang e Yoon (1981)") apontam para REFERENCIAS.
"""
import pandas as pd

# (variável, o que é, por que entra no modelo, referências)
VARIAVEIS = [
    ("Critérios técnicos (câmera, processamento, bateria e armazenamento)",
     "Atributos técnicos do aparelho, convertidos em notas de 0 a 10.",
     "A escolha de um celular é tratada na literatura como decisão com múltiplos critérios técnicos.",
     "Işıklar e Büyüközkan (2007)"),
    ("Custo líquido no horizonte",
     "Custo de cada caminho, manter ou trocar, no mesmo período.",
     "O custo total de propriedade considera aquisição, posse, uso e descarte, não só o preço de compra.",
     "Ellram (1995)"),
    ("Depreciação (taxa d)",
     "Perda de valor do aparelho a uma taxa anual.",
     "Preços de bens usados indicam depreciação próxima de uma taxa constante ao ano.",
     "Hulten e Wykoff (1981)"),
    ("Queda inicial de valor (fator a)",
     "Fração do preço que resta logo após a compra.",
     "A incerteza sobre a qualidade de um bem usado reduz o seu preço em relação ao novo.",
     "Akerlof (1970)"),
    ("Segurança (suporte de software)",
     "Prazo restante de atualizações de segurança do fabricante.",
     "Os fabricantes atualizam os aparelhos por prazo limitado; depois disso eles ficam desprotegidos.",
     "CERT.br (2022)"),
    ("Saúde da bateria",
     "Percentual da capacidade original da bateria.",
     "A capacidade das baterias de íon-lítio cai com o uso e o tempo.",
     "Vetter et al. (2005)"),
    ("Condição do aparelho",
     "Estado de conservação, em quatro níveis.",
     "O mercado de usados classifica os aparelhos em graus de conservação.",
     "CTIA (2026)"),
    ("Satisfação",
     "Proporção de avaliações positivas dos compradores.",
     "Avaliações publicadas na internet influenciam as vendas e sinalizam a qualidade percebida.",
     "Chevalier e Mayzlin (2006)"),
]

# (item, para que foi utilizado, referências)
METODOS = [
    ("Percentil", "Converter especificações de unidades diferentes em notas comparáveis de 0 a 10.",
     "Han, Kamber e Pei (2011)"),
    ("k-means", "Reunir os modelos em grupos com notas parecidas.", "MacQueen (1967)"),
    ("Coeficiente de silhueta", "Medir a separação dos grupos e escolher o número de grupos.", "Rousseeuw (1987)"),
    ("Limite de 3 a 7 grupos", "Manter a quantidade de segmentos compreensível para o decisor.", "Miller (1956)"),
    ("Regressão linear e floresta aleatória", "Estimar a razão entre o preço usado e o preço novo.", "Breiman (2001)"),
    ("Validação cruzada", "Avaliar os modelos em dados não utilizados no treino.", "Kohavi (1995)"),
    ("TF-IDF", "Transformar o texto das avaliações em números.", "Salton e Buckley (1988)"),
    ("Regressão logística com classes ponderadas", "Classificar as avaliações em positivas ou negativas.",
     "Pang, Lee e Vaithyanathan (2002)"),
    ("TOPSIS", "Ordenar as alternativas pela proximidade da solução ideal.",
     "Hwang e Yoon (1981)"),
    ("Análise de sensibilidade", "Verificar se o veredito muda com os pesos e os parâmetros.",
     "Triantaphyllou e Sánchez (1997)"),
    ("Controle de acesso por perfil", "Mostrar a cada usuário só as páginas da sua função.", "Sandhu et al. (1996)"),
]

# (nome, fórmula em LaTeX, explicação, fonte)
FORMULAS = [
    ("Curva de depreciação", r"\text{razão}(t) = a \times (1 - d)^t",
     "t é o tempo de uso em anos; a é a fração do preço que resta logo após a compra; d é a taxa anual.",
     "Adaptado de Hulten e Wykoff (1981)"),
    ("Valor de revenda no horizonte",
     r"R_{atual,H} = R_{atual,0}\,(1-d)^H \qquad R_{novo,H} = \text{preço} \times a \times (1-d)^H",
     "H é o horizonte em anos; R atual,0 é o valor de revenda informado pelo usuário.",
     "Adaptado de Hulten e Wykoff (1981)"),
    ("Custos e saldo",
     r"C_{manter} = G_{ano} H - R_{atual,H} \qquad C_{trocar} = T - R_{atual,0} - R_{novo,H} \qquad "
     r"\text{Saldo} = C_{manter} - C_{trocar}",
     "T é o total pago pelo aparelho novo; G ano são os gastos anuais para manter o atual. "
     "Saldo positivo: trocar sai mais barato.",
     "Adaptado de Blank e Tarquin (2017)"),
    ("Nota de segurança",
     r"\text{Segurança} = \frac{\min(\text{meses de suporte},\ 12H)}{12H} \times 10",
     "Parte do horizonte que ainda estará coberta por atualizações de segurança.",
     "Autoria própria"),
    ("Coeficiente de proximidade do TOPSIS", r"C = \frac{D^-}{D^+ + D^-}",
     "D+ e D− são as distâncias até a solução ideal positiva e a ideal negativa. Quanto mais perto de 1, melhor.",
     "Hwang e Yoon (1981)"),
]

# (ferramenta, para que foi utilizada, referência)
FERRAMENTAS = [
    ("Python", "Linguagem de programação.", "Python Software Foundation (2026)"),
    ("pandas", "Tratamento dos dados em tabelas.", "McKinney (2010)"),
    ("NumPy", "Cálculo numérico.", "Harris et al. (2020)"),
    ("scikit-learn", "Agrupamento, regressão e classificação.", "Pedregosa et al. (2011)"),
    ("RapidFuzz", "Comparação dos nomes dos modelos entre as bases.", "Bachmann (2026)"),
    ("Streamlit", "Interface web.", "Snowflake Inc. (2026)"),
    ("Plotly", "Gráficos.", "Plotly Technologies Inc. (2026)"),
]

# Parâmetros sem estimativa empírica: declarados como hipóteses de trabalho
HIPOTESES = [
    "Fatores de condição do aparelho (1,0; 0,9; 0,75; 0,5).",
    "Redução de 15% nas notas quando o aparelho atende parcialmente à necessidade.",
    "Pesos iniciais dos perfis da frota (o gestor pode alterar).",
    "Limite de 6 meses de suporte para a regra de troca necessária (o administrador pode alterar).",
]

REFERENCIAS = [
    "AKERLOF, G. A. The market for “lemons”: quality uncertainty and the market mechanism. The Quarterly Journal of Economics, v. 84, n. 3, p. 488-500, 1970.",
    "BACHMANN, M. RapidFuzz: rapid fuzzy string matching in Python. 2026. Disponível em: https://github.com/rapidfuzz/RapidFuzz.",
    "BLANK, L.; TARQUIN, A. Engineering economy. 8. ed. New York: McGraw-Hill Education, 2017.",
    "BREIMAN, L. Random forests. Machine Learning, v. 45, n. 1, p. 5-32, 2001.",
    "CERT.BR. Cartilha de segurança para internet: fascículo celulares e tablets. São Paulo: NIC.br, 2022.",
    "CHEVALIER, J. A.; MAYZLIN, D. The effect of word of mouth on sales: online book reviews. Journal of Marketing Research, v. 43, n. 3, p. 345-354, 2006.",
    "CTIA. Wireless device grading scales: criteria and definitions. Version 5.1. Washington, DC: CTIA Certification, 2026.",
    "ELLRAM, L. M. Total cost of ownership: an analysis approach for purchasing. International Journal of Physical Distribution & Logistics Management, v. 25, n. 8, p. 4-23, 1995.",
    "HAN, J.; KAMBER, M.; PEI, J. Data mining: concepts and techniques. 3. ed. Waltham: Morgan Kaufmann, 2011.",
    "HARRIS, C. R. et al. Array programming with NumPy. Nature, v. 585, p. 357-362, 2020.",
    "HULTEN, C. R.; WYKOFF, F. C. The estimation of economic depreciation using vintage asset prices. Journal of Econometrics, v. 15, n. 3, p. 367-396, 1981.",
    "HWANG, C. L.; YOON, K. Multiple attribute decision making: methods and applications. Berlin: Springer-Verlag, 1981.",
    "IŞIKLAR, G.; BÜYÜKÖZKAN, G. Using a multi-criteria decision making approach to evaluate mobile phone alternatives. Computer Standards & Interfaces, v. 29, n. 2, p. 265-274, 2007.",
    "KOHAVI, R. A study of cross-validation and bootstrap for accuracy estimation and model selection. In: IJCAI, 14., 1995, Montreal. Proceedings [...]. p. 1137-1143.",
    "MACQUEEN, J. Some methods for classification and analysis of multivariate observations. In: BERKELEY SYMPOSIUM ON MATHEMATICAL STATISTICS AND PROBABILITY, 5., 1967. Proceedings [...]. v. 1, p. 281-297.",
    "MCKINNEY, W. Data structures for statistical computing in Python. In: PYTHON IN SCIENCE CONFERENCE, 9., 2010, Austin. Proceedings [...]. p. 56-61.",
    "MILLER, G. A. The magical number seven, plus or minus two. Psychological Review, v. 63, n. 2, p. 81-97, 1956.",
    "PANG, B.; LEE, L.; VAITHYANATHAN, S. Thumbs up? Sentiment classification using machine learning techniques. In: EMNLP, 2002, Philadelphia. Proceedings [...]. p. 79-86.",
    "PEDREGOSA, F. et al. Scikit-learn: machine learning in Python. Journal of Machine Learning Research, v. 12, p. 2825-2830, 2011.",
    "PLOTLY TECHNOLOGIES INC. Plotly Python open source graphing library. 2026. Disponível em: https://plotly.com/python/.",
    "PYTHON SOFTWARE FOUNDATION. Python language reference. 2026. Disponível em: https://www.python.org.",
    "ROUSSEEUW, P. J. Silhouettes: a graphical aid to the interpretation and validation of cluster analysis. Journal of Computational and Applied Mathematics, v. 20, p. 53-65, 1987.",
    "SALTON, G.; BUCKLEY, C. Term-weighting approaches in automatic text retrieval. Information Processing & Management, v. 24, n. 5, p. 513-523, 1988.",
    "SANDHU, R. S. et al. Role-based access control models. Computer, v. 29, n. 2, p. 38-47, 1996.",
    "SNOWFLAKE INC. Streamlit documentation. 2026. Disponível em: https://docs.streamlit.io.",
    "TRIANTAPHYLLOU, E.; SÁNCHEZ, A. A sensitivity analysis approach for some deterministic multi-criteria decision-making methods. Decision Sciences, v. 28, n. 1, p. 151-194, 1997.",
    "VETTER, J. et al. Ageing mechanisms in lithium-ion batteries. Journal of Power Sources, v. 147, n. 1-2, p. 269-281, 2005.",
]


def tabela_variaveis() -> pd.DataFrame:
    return pd.DataFrame(VARIAVEIS, columns=["Variável", "O que é", "Por que entra no modelo", "Referência"])


def tabela_metodos() -> pd.DataFrame:
    return pd.DataFrame(METODOS, columns=["Método", "Para que foi utilizado", "Referência"])


def tabela_ferramentas() -> pd.DataFrame:
    return pd.DataFrame(FERRAMENTAS, columns=["Ferramenta", "Para que foi utilizada", "Referência"])
