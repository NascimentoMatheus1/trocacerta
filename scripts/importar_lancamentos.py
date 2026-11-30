"""Importa a pesquisa web de modelos ATUAIS (lançamentos) para o catálogo.

Entrada: data/pesquisa/lancamentos/*.json — listas de objetos com as chaves
  modelo, marca, camera_mp, processador, clock_ghz, bateria_mah, ram_gb, armazenamento_gb,
  tem_5g, lancamento, preco_brl, url_preco, fim_suporte, metodo_suporte, url_suporte,
  url_specs, observacao

Regras:
- Modelo que JÁ está no catálogo: não é duplicado; preço e fim do suporte vão para
  data/precos_manuais.csv e data/suporte_manual.csv (só campos vazios).
- Modelo novo: vai para data/aparelhos_manuais.csv (cadastro manual), com as fontes.
- Specs fora das faixas de sanidade são descartadas (ficam vazias e são imputadas
  pela mediana da marca, com registro em campos_imputados).
- Nada é inventado: campos sem fonte ficam vazios.

Sem --aplicar: só mostra a revisão. Com --aplicar: grava. Depois rode:
  python scripts/gerar_catalogo.py && python scripts/gerar_analitica.py --pular-classificador
Uso: python scripts/importar_lancamentos.py [--aplicar] [--data AAAA-MM-DD]
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.dados import (ARQ_APARELHOS_MANUAIS, ARQ_CATALOGO, ARQ_PRECOS_MANUAIS, ARQ_SUPORTE,  # noqa: E402
                       COLS_APARELHO, DATA, carregar_aparelhos_manuais)

PASTA = DATA / "pesquisa" / "lancamentos"
FAIXAS = {"camera_mp": (2, 250), "clock_ghz": (1, 4.8), "bateria_mah": (1000, 10000),
          "ram_gb": (1, 24), "armazenamento_gb": (8, 2048)}


def chave(nome: str) -> str:
    """Nome normalizado para detectar o mesmo aparelho escrito de formas diferentes."""
    n = nome.lower().replace("xiaomi redmi", "redmi").replace("+", " plus")
    return re.sub(r"\s+", " ", n).strip()      # "X" e "X 5G" são aparelhos diferentes: o 5G fica no nome


def carregar() -> pd.DataFrame:
    linhas = []
    for arq in sorted(PASTA.glob("*.json")):
        for item in json.loads(arq.read_text(encoding="utf-8")):
            linhas.append(item | {"arquivo": arq.name})
    if not linhas:
        raise SystemExit(f"Nenhum JSON em {PASTA}")
    df = pd.DataFrame(linhas)
    for c in list(FAIXAS) + ["preco_brl"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["descartado"] = ""
    for c, (lo, hi) in FAIXAS.items():
        fora = df[c].notna() & ~df[c].between(lo, hi)
        df.loc[fora, "descartado"] += f"{c}={df.loc[fora, c].astype(str)};"
        df.loc[fora, c] = pd.NA
    ok = df["fim_suporte"].astype(str).str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])")
    df.loc[~ok, "fim_suporte"] = None
    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--data", default=pd.Timestamp.today().date().isoformat())
    args = ap.parse_args()

    df = carregar()
    cat = pd.read_csv(ARQ_CATALOGO)
    existentes = {chave(m): m for m in cat["modelo"]}
    manuais = carregar_aparelhos_manuais()
    ja_cad = {chave(m) for m in manuais["modelo"].dropna()}
    df["no_catalogo"] = df["modelo"].map(lambda m: existentes.get(chave(m)))
    df["ja_cadastrado"] = df["modelo"].map(lambda m: chave(m) in ja_cad)
    df = df.assign(_k=df["modelo"].map(chave)).drop_duplicates("_k").drop(columns="_k")

    pd.set_option("display.width", 250, "display.max_colwidth", 40)
    print(df[["marca", "modelo", "lancamento", "camera_mp", "clock_ghz", "bateria_mah", "ram_gb",
              "armazenamento_gb", "preco_brl", "fim_suporte", "no_catalogo"]].to_string(index=False))
    novos = df[df["no_catalogo"].isna() & ~df["ja_cadastrado"]]
    print(f"\nModelos: {len(df)} | novos: {len(novos)} | já no catálogo: {df['no_catalogo'].notna().sum()} | "
          f"já cadastrados: {df['ja_cadastrado'].sum()}")
    print(f"Com preço: {df['preco_brl'].notna().sum()} | com fim do suporte: {df['fim_suporte'].notna().sum()} | "
          f"specs incompletas: {df[list(FAIXAS)].isna().any(axis=1).sum()}")
    if df["descartado"].str.len().gt(0).any():
        print("Valores descartados (fora das faixas):", df.loc[df["descartado"] != "", ["modelo", "descartado"]]
              .to_dict("records"))
    if not args.aplicar:
        print("\n(Revisão apenas. Rode com --aplicar para gravar.)")
        return

    # 1. novos -> aparelhos_manuais.csv
    regs = []
    for _, r in novos.iterrows():
        metodo = re.sub(r"\s+", " ", str(r.get("metodo_suporte") or ""))
        regs.append({
            "modelo": r["modelo"], "marca": r["marca"], "camera_mp": r["camera_mp"], "processador": r["processador"],
            "clock_ghz": r["clock_ghz"], "spec_score": None, "bateria_mah": r["bateria_mah"], "ram_gb": r["ram_gb"],
            "armazenamento_gb": r["armazenamento_gb"], "sistema": "iOS" if r["marca"] == "Apple" else "Android",
            "tem_5g": bool(r["tem_5g"]) if pd.notna(r["tem_5g"]) else None, "preco_brl": r["preco_brl"],
            "fonte_preco": (f"{r['url_preco']} (consultado em {args.data})" if pd.notna(r["preco_brl"]) else None),
            "fim_suporte": r["fim_suporte"],
            "fonte_fim_suporte": (f"{metodo} — {r['url_suporte']}" if r["fim_suporte"] else None),
            "fonte_specs": r["url_specs"], "lancamento": r["lancamento"], "cadastrado_em": args.data,
        })
    if regs:
        tudo = pd.concat([manuais, pd.DataFrame(regs)], ignore_index=True) if len(manuais) else pd.DataFrame(regs)
        tudo.reindex(columns=COLS_APARELHO).to_csv(ARQ_APARELHOS_MANUAIS, index=False, encoding="utf-8")

    # 2. já no catálogo -> preço/suporte nos arquivos manuais (só campos vazios)
    precos = pd.read_csv(ARQ_PRECOS_MANUAIS, dtype=str).set_index("modelo")
    sup = pd.read_csv(ARQ_SUPORTE, dtype=str).set_index("modelo")
    n_p = n_s = 0
    # aparelhos já cadastrados em aparelhos_manuais.csv ficam como estão (o cadastro é a fonte deles)
    for _, r in df[df["no_catalogo"].notna() & ~df["ja_cadastrado"]].iterrows():
        m = r["no_catalogo"]
        if pd.notna(r["preco_brl"]) and m in precos.index and pd.isna(precos.loc[m, "preco_brl"]):
            precos.loc[m, ["preco_brl", "data_coleta", "fonte_preco", "observacao"]] = [
                f"{r['preco_brl']:.2f}", args.data, str(r["url_preco"]), "pesquisa web assistida (modelo atual)"]
            n_p += 1
        if r["fim_suporte"] and m in sup.index and pd.isna(sup.loc[m, "fim_suporte"]):
            sup.loc[m, ["fim_suporte", "fonte_fim_suporte"]] = [
                r["fim_suporte"], f"{r['metodo_suporte']} — {r['url_suporte']}"]
            n_s += 1
    precos.reset_index().to_csv(ARQ_PRECOS_MANUAIS, index=False, encoding="utf-8")
    sup.reset_index().to_csv(ARQ_SUPORTE, index=False, encoding="utf-8")
    print(f"\nGravado: {len(regs)} aparelhos novos em {ARQ_APARELHOS_MANUAIS.name}; "
          f"{n_p} preços e {n_s} datas de suporte de modelos já existentes.")


if __name__ == "__main__":
    main()
