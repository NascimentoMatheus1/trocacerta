"""Aplica ao catálogo os preços de varejo coletados (data/pesquisa/varejo/*.csv).

Padrão do trabalho: preço de VAREJO (Amazon, Magazine Luiza, Americanas, Mercado Livre).
Valores de confiança 'alta' (página do produto aberta) ou 'media' (mesmo preço em três ou
mais lojas) entram normalmente. Valores vindos apenas de trechos de busca ('baixa') só
preenchem aparelhos que ainda NÃO têm preço real, nunca substituem um preço confirmado, e
entram com a fonte marcada como "BAIXA CONFIANÇA" (o app mostra um aviso e o modo frota,
na opção de dados reais, não os considera).

- Aparelhos cadastrados (data/aparelhos_manuais.csv): o preço de varejo substitui o da loja oficial.
- Aparelhos da Smartprix (data/precos_manuais.csv): preenche só o que estiver vazio.

Uso: python scripts/aplicar_precos_varejo.py [--aplicar]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd  # noqa: E402

from src.dados import (ARQ_APARELHOS_MANUAIS, ARQ_PRECOS_MANUAIS, BAIXA_CONFIANCA, COLS_APARELHO, DATA,  # noqa: E402
                       carregar_aparelhos_manuais)

ACEITAS = {"alta", "media"}


def ler_csv_varejo(arq: Path) -> pd.DataFrame:
    """Lê o CSV de varejo; a última coluna (observação) pode conter vírgulas ('R$ 2.159,10')."""
    linhas = arq.read_text(encoding="utf-8").splitlines()
    cab = linhas[0].split(",")
    df = pd.DataFrame([l.split(",", len(cab) - 1) for l in linhas[1:] if l.strip()], columns=cab)
    df["preco_brl"] = pd.to_numeric(df["preco_brl"], errors="coerce")
    return df


def main() -> None:
    arqs = sorted((DATA / "pesquisa" / "varejo").glob("*.csv"))
    var = pd.concat([ler_csv_varejo(a) for a in arqs], ignore_index=True)
    data_coleta = arqs[-1].stem.split("_")[-1]
    ok = var[var["confianca"].isin(ACEITAS) & var["preco_brl"].notna()].copy()
    ok["fonte"] = (ok["loja"] + " (vendido por " + ok["vendedor"] + "), consultado em " + data_coleta
                   + " — " + ok["url_preco"])
    print(f"Preços de varejo coletados: {var['preco_brl'].notna().sum()} | aceitos (alta/média): {len(ok)}")

    man = carregar_aparelhos_manuais()
    precos = pd.read_csv(ARQ_PRECOS_MANUAIS, dtype=str).set_index("modelo")
    n_man = n_cat = 0
    for _, r in ok.iterrows():
        m = r["modelo"]
        if m in set(man["modelo"]):
            i = man.index[man["modelo"] == m][0]
            antes = man.loc[i, "preco_brl"]
            man.loc[i, ["preco_brl", "fonte_preco"]] = [float(r["preco_brl"]), r["fonte"]]
            print(f"  {m}: {antes} -> {r['preco_brl']:.2f} ({r['loja']}, confiança {r['confianca']})")
            n_man += 1
        elif m in precos.index and pd.isna(precos.loc[m, "preco_brl"]):
            precos.loc[m, ["preco_brl", "data_coleta", "fonte_preco", "observacao"]] = [
                f"{r['preco_brl']:.2f}", data_coleta, r["fonte"], f"varejo; confiança {r['confianca']}"]
            n_cat += 1
    print(f"Atualizados: {n_man} aparelhos cadastrados e {n_cat} da base Smartprix.")

    # baixa confiança: só onde ainda não há preço real; a fonte carrega o aviso e a observação da coleta
    baixa = var[(var["confianca"] == "baixa") & var["preco_brl"].notna()]
    n_baixa = 0
    for _, r in baixa.iterrows():
        m = r["modelo"]
        fonte = (f"{BAIXA_CONFIANCA} (visto só em trecho de busca, não confirmado na página; {r['observacao']}) — "
                 f"{r['loja']} (vendido por {r['vendedor']}), consultado em {data_coleta} — {r['url_preco']}")
        if m in set(man["modelo"]):
            i = man.index[man["modelo"] == m][0]
            if pd.isna(man.loc[i, "preco_brl"]):
                man.loc[i, ["preco_brl", "fonte_preco"]] = [float(r["preco_brl"]), fonte]
                n_baixa += 1
        elif m in precos.index and pd.isna(precos.loc[m, "preco_brl"]):
            precos.loc[m, ["preco_brl", "data_coleta", "fonte_preco", "observacao"]] = [
                f"{r['preco_brl']:.2f}", data_coleta, fonte, "varejo; confiança baixa"]
            n_baixa += 1
    print(f"Baixa confiança: {len(baixa)} coletados, {n_baixa} aplicados (os demais já tinham preço confirmado).")
    if "--aplicar" in sys.argv:
        man.reindex(columns=COLS_APARELHO).to_csv(ARQ_APARELHOS_MANUAIS, index=False, encoding="utf-8")
        precos.reset_index().to_csv(ARQ_PRECOS_MANUAIS, index=False, encoding="utf-8")
        print("Gravado. Rode gerar_catalogo.py e gerar_analitica.py --pular-classificador.")
    else:
        print("(Revisão apenas. Use --aplicar para gravar.)")


if __name__ == "__main__":
    main()
