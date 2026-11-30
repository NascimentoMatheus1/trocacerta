"""Gera docs/img/fluxo_dados.png: diagrama de fluxo de dados do TrocaCerta (para o relatório).

Uso: python scripts/gerar_figura_fluxo.py   (requer matplotlib)
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

AZUL, CINZA, TEXTO, FUNDO = "#2a78d6", "#52514e", "#0b0b0b", "#fcfcfb"
CLARO, BORDA = "#e6f0fb", "#9ec5f4"

fig, ax = plt.subplots(figsize=(11, 7.2), dpi=150)
fig.patch.set_facecolor(FUNDO)
ax.set_xlim(0, 110)
ax.set_ylim(0, 72)
ax.axis("off")


def caixa(x, y, w, h, titulo, linhas, destaque=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2",
                                fc=AZUL if destaque else CLARO, ec=AZUL if destaque else BORDA, lw=1.2))
    cor = "white" if destaque else TEXTO
    ax.text(x + w / 2, y + h - 2.3, titulo, ha="center", va="top", fontsize=9.5, weight="bold", color=cor)
    ax.text(x + w / 2, y + h - 5.6, "\n".join(linhas), ha="center", va="top", fontsize=7.6, color=cor,
            linespacing=1.35)


def seta(x1, y1, x2, y2, rotulo=None):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=11, lw=1.2, color=CINZA,
                                 shrinkA=2, shrinkB=2))
    if rotulo:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 1.3, rotulo, ha="center", fontsize=7, color=CINZA)


ax.text(1, 70.2, "Preparação dos dados (scripts, fora do sistema)", fontsize=8.5, color=CINZA, style="italic")
ax.text(1, 31.5, "Sistema (aplicação web)", fontsize=8.5, color=CINZA, style="italic")
ax.plot([0, 110], [33.5, 33.5], color=BORDA, lw=0.8, ls=(0, (4, 3)))

# linha 1: fontes -> tratamento -> funções analíticas -> catálogo
caixa(1, 44, 23, 23, "1. Fontes de dados",
      ["Smartprix: especificações", "Amazon: avaliações", "Base de usados: preços", "Pesquisa web: preços no varejo",
       "e prazos de suporte", "Cadastro manual de aparelhos"])
caixa(29, 44, 22, 23, "2. Tratamento",
      ["Normalização dos nomes", "Associação entre bases", "Seleção de modelos", "vendidos no Brasil",
       "União de duplicatas"])
caixa(56, 44, 24, 23, "3. Funções analíticas",
      ["Sumarização: notas 0 a 10", "Agrupamento: segmentos", "Regressão: depreciação", "Classificação: satisfação"])
caixa(85, 44, 24, 23, "4. Catálogo e métricas",
      ["Aparelhos com notas,", "segmento, preço, suporte,", "depreciação e satisfação", "", "Parâmetros do administrador"])
seta(24.5, 55.5, 28.5, 55.5)
seta(51.5, 55.5, 55.5, 55.5)
seta(80.5, 55.5, 84.5, 55.5)

# linha 2: usuário -> modelo de decisão -> saída
caixa(1, 6, 23, 23, "5. Usuário (por perfil)",
      ["Consumidor: aparelho atual,", "pesos, horizonte, pagamento", "Gestor: perfis, orçamento,", "suporte mínimo",
       "Administrador: parâmetros"])
caixa(29, 6, 51, 23, "6. Modelo de decisão",
      ["Regras de prioridade (fim do suporte, não atende)",
       "Modelo financeiro: custo de manter, custo de trocar e saldo",
       "TOPSIS: manter o atual + alternativas do mesmo segmento",
       "Modo frota: até 2 modelos, suporte mínimo e orçamento"], destaque=True)
caixa(85, 6, 24, 23, "7. Apoio à decisão",
      ["Veredito e justificativa", "Saldo em reais, ranking", "Origem de cada número", "Sensibilidade",
       "Decisão final registrada", "pelo usuário"])
seta(24.5, 17.5, 28.5, 17.5, "entradas")
seta(80.5, 17.5, 84.5, 17.5)
seta(97, 43.5, 62, 29.5, "arquivos processados")

saida = Path(__file__).resolve().parents[1] / "docs" / "img" / "fluxo_dados.png"
saida.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(saida, bbox_inches="tight", facecolor=FUNDO)
print("Gerado:", saida)
