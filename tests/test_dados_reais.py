"""Testes de integração com o catálogo real (modo demonstração)."""
from src.dados import carregar_catalogo, validar_aparelho
from src.decisao import AparelhoAtual, Compra, avaliar, plano_frota, PerfilFrota

CURADORIA = ["Apple iPhone 15", "Samsung Galaxy A55 5G", "Motorola Moto G54 5G", "Redmi Note 13 5G", "Realme C55"]

NOVO = {"modelo": "Samsung Galaxy A56 5G (teste)", "marca": "Samsung", "camera_mp": 50, "processador": "Exynos 1580",
        "clock_ghz": 2.9, "spec_score": None, "bateria_mah": 5000, "ram_gb": 8, "armazenamento_gb": 128,
        "sistema": "Android", "tem_5g": True, "preco_brl": 2499.0, "fim_suporte": "2031-03",
        "fonte_fim_suporte": "teste"}


def test_catalogo_completo_no_modo_demo(hoje):
    cat = carregar_catalogo(modo_demo=True, hoje=hoje)
    assert len(cat) >= 150                                     # curadoria + regra
    assert set(CURADORIA) <= set(cat["modelo"])                # a curadoria nunca sai
    assert cat["modelo"].is_unique
    for c in ["fim_suporte", "satisfacao", "nota_camera", "cluster", "taxa_depreciacao", "origem"]:
        assert cat[c].notna().all(), c
    # sem preço só ficam aparelhos cadastrados para os quais nenhuma fonte foi encontrada
    sem_preco = cat[cat["preco_brl"].isna()]
    assert (sem_preco["origem"] != "Smartprix (curadoria)").all() and len(sem_preco) <= 5
    assert cat.loc[cat["origem"].str.startswith("Smartprix"), "preco_brl"].notna().all()
    assert (cat["taxa_depreciacao"] >= 0).all()
    assert cat.groupby("cluster")["segmento"].nunique().eq(1).all()
    assert cat["segmento"].nunique() == cat["cluster"].nunique()     # nomes de segmento únicos


def test_aparelho_cadastrado_pelo_usuario_entra_no_catalogo(hoje):
    cat = carregar_catalogo(modo_demo=True, hoje=hoje, extras=[NOVO])
    l = cat.set_index("modelo").loc[NOVO["modelo"]]
    assert l["origem"] == "cadastro do usuário (sessão)"
    assert 0 <= l["nota_processamento"] <= 10 and l["segmento"] in set(cat["segmento"])
    assert "spec_score (estimado" in l["campos_imputados"]
    assert l["preco_brl"] == 2499.0 and l["fim_suporte"] == "2031-03"
    assert l["fator_revenda_inicial"] > 0 and l["taxa_depreciacao"] >= 0
    # e pode ser usado na decisão, como atual e como pretendido
    r = avaliar(AparelhoAtual(NOVO["modelo"], 1200, 100), Compra("Samsung Galaxy A55 5G", 2600), {}, 3, cat, hoje=hoje)
    assert r.veredito
    r2 = avaliar(AparelhoAtual("Samsung Galaxy A14 5G", 500, 100), Compra(NOVO["modelo"], 2499), {}, 3, cat, hoje=hoje)
    assert NOVO["modelo"] in r2.tabela.index


def test_validar_aparelho():
    assert validar_aparelho(NOVO, {"Outro"}) == []
    erros = validar_aparelho(NOVO | {"camera_mp": 0, "fim_suporte": "03/2031"}, {NOVO["modelo"]})
    assert len(erros) == 3                                     # duplicado, câmera e formato do suporte


def test_avaliacao_com_catalogo_real(hoje):
    cat = carregar_catalogo(modo_demo=True, hoje=hoje)
    preco = float(cat.set_index("modelo").loc["Samsung Galaxy A55 5G", "preco_brl"])
    r = avaliar(AparelhoAtual("Samsung Galaxy A14 5G", 500, 150, "regular", 78, "parcialmente"),
                Compra("Samsung Galaxy A55 5G", preco), {"custo": 20, "bateria": 20, "camera": 10}, 3,
                cat, hoje=hoje)
    assert 2 <= len(r.tabela) <= 6                           # decisão: manter + comparáveis
    assert r.tabela["comparavel"].all()
    com_preco = set(cat.loc[cat["preco_brl"].notna(), "modelo"]) - {"Samsung Galaxy A14 5G"}
    assert len(r.ranking_completo) == len(com_preco) + 1     # informativo: manter + catálogo com preço
    assert com_preco <= set(r.ranking_completo.index)
    assert r.ranking_completo["proximidade"].is_monotonic_decreasing
    assert r.tabela["proximidade"].between(0, 1).all()
    assert len(r.saldo_anos) == 5


def test_frota_com_catalogo_real(hoje):
    cat = carregar_catalogo(modo_demo=True, hoje=hoje)
    perfis = [PerfilFrota("Operacional", 30, "Motorola Moto G04", 250, 80, "regular", 75, "sim",
                          {"custo": 40, "bateria": 25, "seguranca": 20, "processamento": 15})]
    r = plano_frota(perfis, 50_000, 3, cat, hoje=hoje, suporte_minimo_meses=24)
    assert len(r["modelos_escolhidos"]) <= 2
