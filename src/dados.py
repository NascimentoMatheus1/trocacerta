"""Carga, limpeza, normalização de nomes e matching entre bases.

Funções reaproveitadas pelos scripts de pipeline (scripts/) e pelo app.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

import pandas as pd
from rapidfuzz import fuzz, process

RAIZ = Path(__file__).resolve().parents[1]
RAW = RAIZ / "data" / "raw"
PROCESSED = RAIZ / "data" / "processed"

ARQ_SMARTPRIX = RAW / "smartprix_cleaned_dataste_final.csv"
ARQ_AMAZON = RAW / "Amazon_Unlocked_Mobile.csv"
ARQ_USADOS = RAW / "used_device_data.csv"

DATA = RAIZ / "data"
ARQ_CATALOGO = DATA / "catalogo_br.csv"
ARQ_PENDENCIAS = DATA / "pendencias.csv"
# prefixo de fonte_preco para preço visto só em trecho de busca (não confirmado na página do produto)
BAIXA_CONFIANCA = "BAIXA CONFIANÇA"
ARQ_PRECOS_MANUAIS = DATA / "precos_manuais.csv"
ARQ_PRECOS_ML = DATA / "precos_ml.csv"          # gerado por scripts/coletar_ml.py
ARQ_AVALIACOES = DATA / "avaliacoes_manuais.csv"
ARQ_AVAL_ML = DATA / "avaliacoes_ml.csv"         # gerado por scripts/coletar_ml.py
ARQ_SUPORTE = DATA / "suporte_manual.csv"
ARQ_PARAMETROS = DATA / "parametros.json"
ARQ_APARELHOS_MANUAIS = DATA / "aparelhos_manuais.csv"   # cadastrados na Administração

# Colunas do cadastro manual de aparelho (admin ou usuário).
COLS_APARELHO = ["modelo", "marca", "camera_mp", "processador", "clock_ghz", "spec_score", "bateria_mah",
                 "ram_gb", "armazenamento_gb", "sistema", "tem_5g", "preco_brl", "fonte_preco", "fim_suporte",
                 "fonte_fim_suporte", "fonte_specs", "lancamento", "cadastrado_em"]

LIMIAR_MATCH = 85

# Marcas equivalentes: Redmi e Poco são submarcas da Xiaomi.
MAPA_MARCAS = {
    "redmi": "xiaomi",
    "poco": "xiaomi",
    "mi": "xiaomi",
    "lg electronics": "lg",
    "apple computer": "apple",
    "motorola mobility": "motorola",
    "moto": "motorola",
    "oneplus": "oneplus",
    "one plus": "oneplus",
}

CORES = [
    "space gray", "space grey", "rose gold", "jet black", "midnight black",
    "black", "white", "gold", "silver", "gray", "grey", "blue", "red", "green",
    "pink", "purple", "violet", "yellow", "orange", "bronze", "titanium",
    "graphite", "champagne", "midnight", "starlight", "coral", "lavender",
]

# Termos que não identificam o modelo (comerciais, operadora, conectividade).
RUIDO = [
    r"factory unlocked", r"unlocked", r"refurbished", r"certified", r"renewed",
    r"pre-?owned", r"international version", r"us version", r"global version",
    r"no warranty", r"\bsmart ?phone\b", r"\bcell ?phone\b", r"\bmobile phone\b", r"\bphone\b",
    r"\bcellular\b", r"\bwireless\b",
    r"dual sim", r"single sim", r"gsm", r"cdma", r"4g lte", r"lte", r"\b[345]g\b",
    r"at&t", r"verizon", r"t-mobile", r"sprint", r"cricket", r"boost mobile",
    r"straight talk", r"tracfone", r"metropcs", r"\bwith\b.*$", r"\bw/.*$",
    r"\bnew\b", r"\bused\b", r"\bversion\b", r"\bedition\b",
]


def normalizar_marca(marca: str | float) -> str:
    """Minúsculas, sem espaços extras, aplicando equivalências de submarcas."""
    if not isinstance(marca, str):
        return ""
    m = re.sub(r"\s+", " ", marca.strip().lower())
    return MAPA_MARCAS.get(m, m)


def normalizar_nome(nome: str | float) -> str:
    """Normaliza o nome do modelo para comparação.

    Remove: texto após ' - ' ou ',', parênteses/colchetes, capacidades (GB/TB),
    cores, termos comerciais/de operadora e códigos de modelo (ex.: SM-G930F).
    """
    if not isinstance(nome, str):
        return ""
    n = nome.lower()
    n = re.split(r"\s[-–|]\s|,", n)[0]          # descarta o "rabo" descritivo
    n = re.sub(r"\(.*?\)|\[.*?\]", " ", n)        # parênteses e colchetes
    n = re.sub(r"\d+(\.\d+)?\s*(gb|tb|mb)\b", " ", n)  # capacidades
    n = re.sub(r"\d+\s*mp\b", " ", n)             # megapixels
    for c in CORES:
        n = re.sub(rf"\b{c}\b", " ", n)
    for r in RUIDO:
        n = re.sub(r, " ", n)
    # códigos de modelo do fabricante: sm-g930f, g930a, xt1575, a1660...
    n = re.sub(r"\b(sm-)?[a-z]{1,3}-?\d{3,5}[a-z]{0,2}\b", " ", n)
    n = re.sub(r"[^a-z0-9+ ]", " ", n)
    return re.sub(r"\s+", " ", n).strip()


QUALIFICADORES = {"pro", "max", "plus", "ultra", "lite", "fe", "neo", "mini", "fusion",
                   "power", "prime", "flip", "fold", "edge", "note", "+", "s", "e", "se"}


def tokens_numericos(nome_norm: str) -> frozenset[str]:
    """Tokens que identificam o modelo e precisam coincidir exatamente:
    os que contêm dígitos ('s23', '15', 'a55') e os qualificadores de linha
    ('pro', 'max', 'plus'...), pois 'iPhone 15' ≠ 'iPhone 15 Pro'.
    """
    return frozenset(t for t in nome_norm.split()
                     if any(ch.isdigit() for ch in t) or t in QUALIFICADORES)


def carregar_smartprix() -> pd.DataFrame:
    df = pd.read_csv(ARQ_SMARTPRIX).drop(columns=["Unnamed: 0"], errors="ignore")
    df["marca_norm"] = df["brand_name"].map(normalizar_marca)
    df["nome_norm"] = df["name"].map(normalizar_nome)
    return df


def carregar_parametros() -> dict:
    with open(ARQ_PARAMETROS, encoding="utf-8") as f:
        return json.load(f)


def salvar_parametros(params: dict) -> None:
    with open(ARQ_PARAMETROS, "w", encoding="utf-8") as f:
        json.dump(params, f, ensure_ascii=False, indent=2)


def carregar_aparelhos_manuais() -> pd.DataFrame:
    """Aparelhos cadastrados na Administração (data/aparelhos_manuais.csv)."""
    if not ARQ_APARELHOS_MANUAIS.exists():
        return pd.DataFrame(columns=COLS_APARELHO)
    df = pd.read_csv(ARQ_APARELHOS_MANUAIS, dtype={"modelo": str, "marca": str, "processador": str,
                                                    "sistema": str, "fim_suporte": str})
    return df.reindex(columns=COLS_APARELHO)


def validar_aparelho(ap: dict, modelos_existentes: set[str]) -> list[str]:
    """Erros de um cadastro de aparelho (lista vazia = válido)."""
    erros = []
    nome = str(ap.get("modelo") or "").strip()
    if not nome:
        erros.append("Informe o nome do modelo.")
    elif nome.lower() in {m.lower() for m in modelos_existentes}:
        erros.append(f"O modelo '{nome}' já existe no catálogo.")
    faixas = {"camera_mp": (2, 250), "clock_ghz": (1, 4.5), "bateria_mah": (1000, 10000),
              "ram_gb": (1, 24), "armazenamento_gb": (8, 2048)}
    for c, (lo, hi) in faixas.items():
        v = ap.get(c)
        if v is None or pd.isna(v) or not lo <= float(v) <= hi:
            erros.append(f"{c} deve estar entre {lo} e {hi}.")
    fim = ap.get("fim_suporte")
    if fim and not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", str(fim)):
        erros.append("Fim do suporte deve estar no formato AAAA-MM.")
    return erros


def adicionar_aparelho_manual(ap: dict) -> None:
    df = carregar_aparelhos_manuais()
    novo = {c: ap.get(c) for c in COLS_APARELHO} | {"cadastrado_em": date.today().isoformat()}
    df = pd.concat([df, pd.DataFrame([novo])], ignore_index=True) if len(df) else pd.DataFrame([novo])
    df.reindex(columns=COLS_APARELHO).to_csv(ARQ_APARELHOS_MANUAIS, index=False, encoding="utf-8")


def remover_aparelho_manual(modelo: str) -> None:
    df = carregar_aparelhos_manuais()
    df[df["modelo"] != modelo].to_csv(ARQ_APARELHOS_MANUAIS, index=False, encoding="utf-8")


def carregar_catalogo(modo_demo: bool | None = None, hoje: date | None = None,
                      extras: list[dict] | None = None) -> pd.DataFrame:
    """Lê data/catalogo_br.csv.

    Aparelhos cadastrados (data/aparelhos_manuais.csv) ainda não processados pelo
    pipeline, e os `extras` informados pelo usuário na sessão, são incorporados
    com analitica.incorporar_aparelhos (notas por percentil, segmento pelo
    centro de cluster mais próximo, a e d pela mediana do segmento).

    No modo de demonstração, preenche SÓ os campos vazios com valores
    simulados e registra isso em `campos_simulados` e nas colunas de fonte:
      - preco_brl  = preco_inr_ref × câmbio (parâmetro demo.cambio_inr_brl)
      - fim_suporte = hoje + demo.meses_suporte_simulado
      - satisfacao  = média do catálogo (marcas sem reviews suficientes)
    Valores reais (preenchidos nos arquivos manuais) nunca são sobrescritos.
    """
    texto = ["fonte_preco", "data_preco", "fim_suporte", "fonte_fim_suporte", "fonte_avaliacao",
             "segmento", "fonte_satisfacao", "versao_sistema", "campos_imputados", "origem"]
    cat = pd.read_csv(ARQ_CATALOGO, dtype={c: "object" for c in texto})
    novos = carregar_aparelhos_manuais()
    novos = novos[~novos["modelo"].isin(cat["modelo"])].assign(origem="cadastro manual (admin)")
    if extras:
        ext = pd.DataFrame(extras).reindex(columns=COLS_APARELHO).assign(origem="cadastro do usuário (sessão)")
        novos = pd.concat([novos, ext[~ext["modelo"].isin(cat["modelo"])]], ignore_index=True)
    if len(novos):
        from src.analitica import incorporar_aparelhos
        metricas = json.loads((PROCESSED / "metricas.json").read_text(encoding="utf-8"))
        sat = PROCESSED / "satisfacao_marca.csv"
        sat_marca = pd.read_csv(sat).set_index("marca_norm")["satisfacao"] if sat.exists() else pd.Series(dtype=float)
        cat = incorporar_aparelhos(cat, novos, metricas["agrupamento"], sat_marca)
    params = carregar_parametros()
    if modo_demo is None:
        modo_demo = params.get("modo_demo", False)
    cat["campos_simulados"] = ""
    if not modo_demo:
        return cat

    demo = params["demo"]
    hoje = hoje or date.today()
    sem_preco = cat["preco_brl"].isna()
    cat.loc[sem_preco, "preco_brl"] = (cat.loc[sem_preco, "preco_inr_ref"] * demo["cambio_inr_brl"]).round(-1)
    cat.loc[sem_preco, "fonte_preco"] = f"SIMULADO (preço Índia × câmbio {demo['cambio_inr_brl']})"
    cat.loc[sem_preco, "campos_simulados"] += "preco_brl;"

    sem_sup = cat["fim_suporte"].isna()
    m = hoje.year * 12 + (hoje.month - 1) + int(demo["meses_suporte_simulado"])
    cat["fim_suporte"] = cat["fim_suporte"].astype("object")
    cat.loc[sem_sup, "fim_suporte"] = f"{m // 12:04d}-{m % 12 + 1:02d}"
    cat.loc[sem_sup, "fonte_fim_suporte"] = f"SIMULADO (hoje + {demo['meses_suporte_simulado']} meses)"
    cat.loc[sem_sup, "campos_simulados"] += "fim_suporte;"

    sem_sat = cat["satisfacao"].isna()
    media = round(float(cat["satisfacao"].mean()), 2)
    cat.loc[sem_sat, "satisfacao"] = media
    cat.loc[sem_sat, "fonte_satisfacao"] = "SIMULADO (média do catálogo; marca sem reviews suficientes)"
    cat.loc[sem_sat, "campos_simulados"] += "satisfacao;"
    return cat


def carregar_amazon(colunas=None) -> pd.DataFrame:
    df = pd.read_csv(ARQ_AMAZON, usecols=colunas)
    return df


def casar_modelos(
    nomes_origem: pd.DataFrame,
    nomes_alvo: pd.DataFrame,
    limiar: int = LIMIAR_MATCH,
) -> pd.DataFrame:
    """Casa cada nome de origem com o melhor nome-alvo da MESMA marca.

    Ambos os DataFrames precisam das colunas: nome, marca_norm, nome_norm.
    Usa rapidfuzz.fuzz.token_sort_ratio; mantém só pares com score >= limiar.
    Restrição adicional: os tokens numéricos (número do modelo) devem ser
    idênticos — sem ela, 'galaxy s5' casa com 'galaxy s23' (score 91), pois a
    similaridade é por caracteres.
    """
    linhas = []
    for marca, grupo in nomes_origem.groupby("marca_norm"):
        alvos = nomes_alvo[nomes_alvo["marca_norm"] == marca]
        if alvos.empty or not marca:
            continue
        escolhas = dict(zip(alvos["nome"], alvos["nome_norm"]))
        num_alvo = {k: tokens_numericos(v) for k, v in escolhas.items()}
        for _, r in grupo.iterrows():
            if not r["nome_norm"]:
                continue
            num = tokens_numericos(r["nome_norm"])
            cands = {k: v for k, v in escolhas.items() if num_alvo[k] == num}
            if not cands:
                continue
            res = process.extractOne(
                r["nome_norm"], cands, scorer=fuzz.token_sort_ratio, score_cutoff=limiar
            )
            if res:
                _, score, nome_alvo = res
                linhas.append({
                    "nome_origem": r["nome"], "nome_origem_norm": r["nome_norm"],
                    "nome_alvo": nome_alvo, "nome_alvo_norm": escolhas[nome_alvo],
                    "marca": marca, "score": round(score, 1),
                })
    return pd.DataFrame(linhas)
