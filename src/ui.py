"""Utilitários compartilhados pelas páginas Streamlit: autenticação, cache, estado e gráficos."""
from __future__ import annotations

import hmac
import json
from datetime import date

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.dados import (ARQ_APARELHOS_MANUAIS, PROCESSED, carregar_catalogo, carregar_parametros,
                       validar_aparelho)
from src.decisao import BENEFICIO, CRITERIOS, ROTULOS, Parametros

# Paleta de referência (validada): azul/vermelho = polaridade; azul/laranja = séries
AZUL, LARANJA, VERMELHO, CINZA = "#2a78d6", "#eb6834", "#e34948", "#8a8984"

PESOS_PADRAO = {"camera": 15, "processamento": 15, "bateria": 15, "seguranca": 15,
                "armazenamento": 10, "satisfacao": 10, "custo": 20}
CONDICOES = {"otima": "Ótima", "boa": "Boa", "regular": "Regular", "ruim": "Ruim"}
ATENDE = {"nao": "Não", "parcialmente": "Parcialmente", "sim": "Sim", "totalmente": "Totalmente"}


# ------------------------------------------------------------------ autenticação
def usuarios() -> dict:
    try:
        return {k: dict(v) for k, v in st.secrets["usuarios"].items()}
    except (KeyError, FileNotFoundError):
        return {}


def autenticar(usuario: str, senha: str) -> str | None:
    """Retorna o papel do usuário (consumidor, gestor, admin) ou None."""
    u = usuarios().get(usuario.strip().lower())
    if u and hmac.compare_digest(str(u.get("senha", "")), senha):
        return u.get("papel")
    return None


def exigir_papel(*papeis: str) -> None:
    if st.session_state.get("papel") not in papeis:
        st.error("Acesso restrito ao seu perfil.")
        st.stop()


# ------------------------------------------------------------------ dados
@st.cache_data(show_spinner=False)
def catalogo(versao: str, hoje: date, extras_json: str = "[]") -> pd.DataFrame:
    # `versao` e `extras_json` fazem parte da chave do cache (parâmetros sem "_" inicial).
    return carregar_catalogo(hoje=hoje, extras=json.loads(extras_json) or None)


def versao_parametros() -> str:
    """Parâmetros + aparelhos cadastrados: qualquer mudança invalida o cache do catálogo."""
    manuais = ARQ_APARELHOS_MANUAIS.read_text(encoding="utf-8") if ARQ_APARELHOS_MANUAIS.exists() else ""
    return json.dumps(carregar_parametros(), sort_keys=True) + str(hash(manuais))


def aparelhos_sessao() -> list[dict]:
    """Aparelhos que o usuário cadastrou nesta sessão (não são salvos em disco)."""
    return st.session_state.setdefault("aparelhos_sessao", [])


def cat() -> pd.DataFrame:
    return catalogo(versao_parametros(), date.today(), json.dumps(aparelhos_sessao(), sort_keys=True, default=str))


def formulario_aparelho(chave: str, modelos_existentes: set[str], botao: str) -> dict | None:
    """Formulário de cadastro de aparelho. Retorna o aparelho validado ao enviar, ou None."""
    with st.form(chave, clear_on_submit=False):
        c1, c2 = st.columns([2, 1])
        modelo = c1.text_input("Nome do modelo", placeholder="ex.: Samsung Galaxy A56 5G")
        marca = c2.selectbox("Marca", ["Samsung", "Motorola", "Xiaomi", "Apple", "Realme", "Outra"])
        c3, c4, c5 = st.columns(3)
        camera = c3.number_input("Câmera principal (MP)", 2.0, 250.0, 50.0, 1.0)
        bateria = c4.number_input("Bateria (mAh)", 1000, 10000, 5000, 100)
        processador = c5.text_input("Processador", placeholder="ex.: Snapdragon 7s Gen 2")
        c6, c7, c8 = st.columns(3)
        clock = c6.number_input("Clock máximo (GHz)", 1.0, 4.5, 2.4, 0.05)
        ram = c7.number_input("RAM (GB)", 1, 24, 8)
        arm = c8.selectbox("Armazenamento (GB)", [32, 64, 128, 256, 512, 1024], index=2)
        c9, c10, c11 = st.columns(3)
        tem_5g = c9.checkbox("Tem 5G", True)
        preco = c10.number_input("Preço à vista no Brasil (R$, 0 = não sei)", 0.0, 30_000.0, 0.0, 50.0)
        fim = c11.text_input("Fim do suporte (AAAA-MM, opcional)", placeholder="2030-06")
        fonte = st.text_input("Fonte das informações (link da ficha técnica ou da política de atualizações)")
        enviado = st.form_submit_button(botao, type="primary")
    if not enviado:
        return None
    ap = {"modelo": modelo.strip(), "marca": marca, "camera_mp": camera, "processador": processador.strip() or None,
          "clock_ghz": clock, "spec_score": None, "bateria_mah": bateria, "ram_gb": ram, "armazenamento_gb": arm,
          "sistema": "iOS" if marca == "Apple" else "Android", "tem_5g": tem_5g,
          "preco_brl": preco or None, "fim_suporte": fim.strip() or None,
          "fonte_fim_suporte": fonte.strip() or None, "fonte_specs": fonte.strip() or None}
    erros = validar_aparelho(ap, modelos_existentes)
    for e in erros:
        st.error(e)
    return None if erros else ap


def params() -> Parametros:
    return Parametros.de_dict(carregar_parametros())


@st.cache_data(show_spinner=False)
def metricas() -> dict:
    arq = PROCESSED / "metricas.json"
    return json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}


def baixa_confianca(cat_df: pd.DataFrame, modelos: list[str]) -> list[str]:
    """Modelos (entre os informados) cujo preço veio só de trecho de busca, sem confirmação na página."""
    fontes = cat_df.set_index("modelo")["fonte_preco"].fillna("").astype(str)
    return [m for m in dict.fromkeys(modelos) if fontes.get(m, "").startswith("BAIXA CONFIANÇA")]


def aviso_baixa_confianca(cat_df: pd.DataFrame, modelos: list[str]) -> None:
    ms = baixa_confianca(cat_df, modelos)
    if ms:
        st.warning("⚠️ **Preço de baixa confiança** em " + ", ".join(ms) + ": o valor foi visto apenas em um trecho "
                   "de resultado de busca, sem abrir a página do produto, e pode estar desatualizado ou ser de outra "
                   "variante. Confira o preço na loja antes de decidir.")


def simulados(cat_df: pd.DataFrame, modelos: list[str]) -> list[str]:
    nomes = {"preco_brl": "preço", "fim_suporte": "fim do suporte", "satisfacao": "satisfação"}
    por_campo: dict[str, list[str]] = {}
    for m in dict.fromkeys(modelos):
        campos = cat_df.loc[cat_df["modelo"] == m, "campos_simulados"]
        for c in (campos.iloc[0] if len(campos) else "").split(";"):
            if c:
                por_campo.setdefault(nomes.get(c, c), []).append(m)
    return [f"{c} ({len(ms)} modelo{'s' if len(ms) > 1 else ''}: {', '.join(ms)})" for c, ms in por_campo.items()]


AVISO_LGPD = """
**Quem usa e onde.** O TrocaCerta é um protótipo acadêmico acessado pelo navegador, com três perfis:
consumidor (decide sobre o próprio aparelho), gestor de frota (planeja a renovação dos celulares da
empresa) e administrador (mantém catálogo e parâmetros). Cada perfil só enxerga as próprias páginas.

**Dados tratados.** O sistema usa apenas o nome de usuário do login e as informações sobre aparelhos
digitadas na sessão (modelo, valores, condição, pesos). Não pede nome, CPF, e-mail, telefone,
localização nem dados sensíveis. No modo frota, os aparelhos são informados por **perfil de uso e
quantidade**, sem identificar funcionários.

**Finalidade e retenção.** Os dados servem só para calcular a recomendação (princípios da finalidade e
da necessidade, art. 6º da Lei nº 13.709/2018). Ficam na memória da sessão e são descartados ao sair ou
fechar o navegador; nada é gravado em banco de dados nem compartilhado com terceiros. O administrador
grava apenas dados de aparelhos e parâmetros do modelo.

**Segurança.** O acesso exige usuário e senha, com permissões por perfil; as senhas ficam fora do
código-fonte (art. 46 da LGPD).
"""


def coluna_unica(largura_max: int = 860) -> None:
    """Página em uma coluna legível: limita a largura do conteúdo em telas largas
    (o app usa layout 'wide'); em telas estreitas ocupa a largura toda."""
    st.markdown(f"<style>[data-testid='stMainBlockContainer']{{max-width:{largura_max}px;}}</style>",
                unsafe_allow_html=True)


def aviso_demo() -> None:
    p = carregar_parametros()
    if p.get("modo_demo"):
        st.info("🧪 **Modo demonstração:** campos sem dado real usam valores **simulados**, sempre "
                "identificados como tal. " + p["demo"]["aviso"].split(":", 1)[-1].strip(), icon=None)


# ------------------------------------------------------------------ estado
def pesos() -> dict:
    if "pesos" not in st.session_state:
        st.session_state["pesos"] = dict(PESOS_PADRAO)
    return st.session_state["pesos"]


def normalizar(pesos: dict) -> dict:
    from src.decisao import normalizar_pesos
    return normalizar_pesos(pesos)


def horizonte() -> int:
    return int(st.session_state.get("horizonte", 3))


def fonte(texto: str) -> None:
    st.caption(f"ⓘ Fonte: {texto}")


# ------------------------------------------------------------------ formatação
def brl(v) -> str:
    from src.relatorio import brl as _brl
    return _brl(v)


def tabela_ranking(tab: pd.DataFrame) -> pd.DataFrame:
    t = tab.reset_index()
    tipo = {"manter": "Manter o atual", "pretendido": "Pretendido"}
    out = pd.DataFrame({
        "Posição": t["posicao"],
        "Alternativa": t["alternativa"],
        "Tipo": t["tipo"].map(tipo).fillna(""),
        "Comparável": t["comparavel"].map({True: "✔", False: ""}) if "comparavel" in t else "",
        "Preço": t["preco"].map(brl) if "preco" in t else "—",
        "Proximidade TOPSIS": t["proximidade"].round(3),
        "Adequação (0-10)": t["adequacao"].round(1),
        "Ganho": t["ganho_adequacao"].round(1),
        "Custo no horizonte": t["custo"].map(brl),
        "Saldo": t["saldo"].map(brl),
        "Suporte (meses)": t["meses_suporte"].map(lambda m: "—" if pd.isna(m) else f"{max(m, 0):.0f}"),
    })
    return out


# ------------------------------------------------------------------ gráficos
def _layout(fig: go.Figure, titulo: str, altura: int = 320) -> go.Figure:
    fig.update_layout(title=dict(text=titulo, x=0, font=dict(size=15)), height=altura,
                      margin=dict(l=8, r=8, t=48, b=8), bargap=0.35,
                      hoverlabel=dict(font_size=13), legend=dict(orientation="h", y=-0.15))
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.18)", zeroline=True,
                     zerolinecolor="rgba(128,128,128,0.6)", zerolinewidth=1)
    return fig


def grafico_saldo(saldo_anos: pd.DataFrame, h: int) -> go.Figure:
    cores = [AZUL if s >= 0 else VERMELHO for s in saldo_anos["saldo"]]
    opac = [1.0 if a == h else 0.55 for a in saldo_anos["ano"]]
    fig = go.Figure(go.Bar(
        x=[f"{a} ano" + ("s" if a > 1 else "") for a in saldo_anos["ano"]], y=saldo_anos["saldo"],
        marker=dict(color=cores, opacity=opac, cornerradius=4),
        customdata=saldo_anos[["custo_manter", "custo_trocar"]].map(brl).to_numpy(),
        text=[brl(s) if a == h else "" for a, s in zip(saldo_anos["ano"], saldo_anos["saldo"])],
        textposition="outside",
        hovertemplate="<b>%{x}</b><br>Saldo: R$ %{y:,.0f}<br>Manter: %{customdata[0]}"
                      "<br>Trocar: %{customdata[1]}<extra></extra>"))
    fig.update_yaxes(title="R$ (positivo = trocar sai mais barato)", tickformat=",.0f")
    return _layout(fig, "Saldo ano a ano (horizonte escolhido em destaque)")


def mostrar_ranking(tab: pd.DataFrame) -> None:
    """Ranking da decisão: manter + alternativas comparáveis."""
    st.dataframe(tabela_ranking(tab).drop(columns=["Comparável"]), hide_index=True, width="stretch")


def mostrar_ranking_catalogo(completo: pd.DataFrame) -> None:
    """Ranking informativo com o catálogo inteiro (TOPSIS independente)."""
    st.dataframe(tabela_ranking(completo), hide_index=True, width="stretch",
                 height=min(38 + 35 * len(completo), 600))
    st.caption(f"TOPSIS **separado** com {len(completo)} alternativas (manter + todo o catálogo), com os mesmos "
               "pesos e custos. ✔ = alternativas comparáveis usadas no veredito. É apenas uma referência de "
               "mercado: como o TOPSIS depende do conjunto avaliado (*rank reversal*), as posições aqui podem "
               "diferir das do ranking da decisão.")


VERDE_AGUA = "#1baf7a"   # 3ª série da paleta de referência


def grafico_posicao(notas_ajustadas: dict, cat_df: pd.DataFrame, linha: pd.Series) -> go.Figure:
    """Sumarização visual: aparelho do usuário (com ajustes de uso) × mediana do segmento × mediana do catálogo."""
    crit = ["camera", "processamento", "bateria", "armazenamento", "satisfacao"]
    cols = {"camera": "nota_camera", "processamento": "nota_processamento", "bateria": "nota_bateria",
            "armazenamento": "nota_armazenamento", "satisfacao": "satisfacao"}
    rot = [ROTULOS[c] for c in crit]
    seg = cat_df[cat_df["cluster"] == linha["cluster"]]
    series = [("Seu aparelho (ajustado pelo uso)", [notas_ajustadas[c] for c in crit], AZUL),
              ("Mediana do segmento", [float(seg[cols[c]].median()) for c in crit], VERDE_AGUA),
              ("Mediana do catálogo", [float(cat_df[cols[c]].median()) for c in crit], CINZA)]
    fig = go.Figure()
    for nome, vals, cor in series:
        fig.add_bar(y=rot, x=vals, name=nome, orientation="h", marker=dict(color=cor, cornerradius=4),
                    hovertemplate="%{y}: %{x:.1f}<extra>" + nome + "</extra>")
    fig.update_layout(barmode="group", bargroupgap=0.1)
    fig.update_xaxes(range=[0, 10], title="Nota (0-10)")
    fig.update_yaxes(autorange="reversed", showgrid=False, zeroline=False)
    return _layout(fig, "Seu aparelho em relação ao mercado", 400)


def grafico_ranking(tab: pd.DataFrame, recomendado: str) -> go.Figure:
    t = tab.sort_values("proximidade")
    cores = [CINZA if tp == "manter" else AZUL for tp in t["tipo"]]
    fig = go.Figure(go.Bar(
        y=t.index, x=t["proximidade"], orientation="h",
        marker=dict(color=cores, cornerradius=4),
        text=[f"{v:.3f}".replace(".", ",") + ("  ★" if i == recomendado else "")
              for i, v in zip(t.index, t["proximidade"])],
        textposition="outside",
        hovertemplate="<b>%{y}</b><br>Proximidade: %{x:.3f}<extra></extra>"))
    fig.update_xaxes(range=[0, 1.15], title="Proximidade à solução ideal (TOPSIS)")
    fig.update_yaxes(showgrid=False, zeroline=False)
    return _layout(fig, "Ranking TOPSIS (cinza = manter o atual; ★ = recomendado)", 60 + 48 * len(t))


def grafico_criterios(tab: pd.DataFrame, atual_idx: str, rec_idx: str) -> go.Figure:
    rot = [ROTULOS[c] for c in BENEFICIO]
    fig = go.Figure()
    for idx, cor, nome in [(atual_idx, LARANJA, f"Atual: {atual_idx.replace('Manter: ', '')}"),
                           (rec_idx, AZUL, f"Recomendado: {rec_idx}")]:
        fig.add_bar(y=rot, x=[tab.loc[idx, c] for c in BENEFICIO], name=nome, orientation="h",
                    marker=dict(color=cor, cornerradius=4),
                    hovertemplate="%{y}: %{x:.1f}<extra>" + nome + "</extra>")
    fig.update_layout(barmode="group", bargroupgap=0.12)
    fig.update_xaxes(range=[0, 10], title="Nota (0-10)")
    fig.update_yaxes(autorange="reversed", showgrid=False, zeroline=False)
    return _layout(fig, "Comparativo por critério", 380)


def editor_pesos(chave: str, pesos_ini: dict) -> dict:
    """Sliders 0-100 por critério; mostra a soma e os pesos normalizados (somam 100%)."""
    novos = {}
    cols = st.columns(2)
    for i, c in enumerate(CRITERIOS):
        novos[c] = cols[i % 2].slider(ROTULOS[c], 0, 100, int(pesos_ini.get(c, 0)), 5, key=f"{chave}_{c}")
    soma = sum(novos.values())
    if soma == 0:
        st.warning("Todos os pesos estão em zero: serão usados pesos iguais.")
    else:
        norm = " · ".join(f"{ROTULOS[c]} {v / soma:.0%}" for c, v in novos.items() if v)
        st.caption(f"Soma dos sliders: **{soma}** → normalizados para 100%: {norm}")
    return novos
