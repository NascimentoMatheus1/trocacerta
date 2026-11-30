"""Importa a pesquisa web de preços e fim de suporte para os arquivos manuais.

Entrada: data/pesquisa/*.json — listas de objetos com as chaves
  modelo, preco_brl, configuracao_encontrada, loja_preco, url_preco,
  fim_suporte, metodo_suporte, url_suporte, observacao

Sem --aplicar: só mostra a tabela de revisão (nada é gravado).
Com --aplicar: grava em data/precos_manuais.csv e data/suporte_manual.csv
  apenas os campos ainda VAZIOS (valores preenchidos à mão nunca são sobrescritos),
  com fonte (loja + URL) e data da coleta. Depois rode:
  python scripts/gerar_catalogo.py && python scripts/gerar_analitica.py --pular-classificador

Uso: python scripts/importar_pesquisa.py [--aplicar] [--data AAAA-MM-DD]
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.dados import ARQ_CATALOGO, ARQ_PRECOS_MANUAIS, ARQ_SUPORTE, DATA  # noqa: E402

PASTA = DATA / "pesquisa"


def carregar_pesquisa() -> pd.DataFrame:
    linhas = []
    for arq in sorted(PASTA.glob("*.json")):
        for item in json.loads(arq.read_text(encoding="utf-8")):
            linhas.append(item | {"arquivo": arq.name})
    df = pd.DataFrame(linhas)
    if df.empty:
        raise SystemExit(f"Nenhum JSON em {PASTA}")
    df["preco_brl"] = pd.to_numeric(df["preco_brl"], errors="coerce")
    ok = df["fim_suporte"].astype(str).str.fullmatch(r"\d{4}-(0[1-9]|1[0-2])")
    df.loc[~ok, "fim_suporte"] = None
    return df


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--data", default=pd.Timestamp.today().date().isoformat())
    args = ap.parse_args()

    pesq = carregar_pesquisa()
    cat = set(pd.read_csv(ARQ_CATALOGO)["modelo"])
    fora = sorted(set(pesq["modelo"]) - cat)
    if fora:
        print(f"⚠️ Modelos da pesquisa que não estão no catálogo (ignorados): {fora}")
    pesq = pesq[pesq["modelo"].isin(cat)]

    pd.set_option("display.width", 250, "display.max_colwidth", 60)
    print(pesq[["modelo", "preco_brl", "configuracao_encontrada", "loja_preco", "fim_suporte",
                "metodo_suporte"]].to_string(index=False))
    print(f"\nCom preço: {pesq['preco_brl'].notna().sum()}/{len(pesq)} | "
          f"com fim do suporte: {pesq['fim_suporte'].notna().sum()}/{len(pesq)} | "
          f"suporte estimado: {pesq['metodo_suporte'].astype(str).str.startswith('estimativa').sum()}")
    if not args.aplicar:
        print("\n(Revisão apenas. Rode com --aplicar para gravar nos arquivos manuais.)")
        return

    precos = pd.read_csv(ARQ_PRECOS_MANUAIS, dtype=str).set_index("modelo")
    sup = pd.read_csv(ARQ_SUPORTE, dtype=str).set_index("modelo")
    n_p = n_s = 0
    for _, r in pesq.iterrows():
        m = r["modelo"]
        if pd.notna(r["preco_brl"]) and m in precos.index and pd.isna(precos.loc[m, "preco_brl"]):
            precos.loc[m, ["preco_brl", "data_coleta", "fonte_preco", "observacao"]] = [
                f"{r['preco_brl']:.2f}", args.data, f"{r['loja_preco']} — {r['url_preco']}",
                f"config. {r['configuracao_encontrada']}; pesquisa web assistida"]
            n_p += 1
        if pd.notna(r["fim_suporte"]) and m in sup.index and pd.isna(sup.loc[m, "fim_suporte"]):
            metodo = re.sub(r"\s+", " ", str(r["metodo_suporte"]))
            sup.loc[m, ["fim_suporte", "fonte_fim_suporte"]] = [r["fim_suporte"], f"{metodo} — {r['url_suporte']}"]
            n_s += 1
    precos.reset_index().to_csv(ARQ_PRECOS_MANUAIS, index=False, encoding="utf-8")
    sup.reset_index().to_csv(ARQ_SUPORTE, index=False, encoding="utf-8")
    print(f"\nGravado: {n_p} preços em {ARQ_PRECOS_MANUAIS.name}, {n_s} datas em {ARQ_SUPORTE.name}.")


if __name__ == "__main__":
    main()
