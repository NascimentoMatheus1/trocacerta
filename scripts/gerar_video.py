"""Gera o vídeo de apresentação do TrocaCerta (modo consumidor): tela gravada + narração.

O script sobe o app, percorre o fluxo com o Playwright gravando a tela, gera a narração
com a voz neural do Edge (edge-tts) e junta tudo em um MP4 com o ffmpeg.

Requisitos (além do requirements.txt):
    pip install playwright edge-tts imageio-ffmpeg
    python -m playwright install chromium

Uso:
    python scripts/gerar_video.py            # gera video/trocacerta_apresentacao.mp4 (+ .srt)
    python scripts/gerar_video.py --ensaio   # sem voz: só percorre o fluxo e salva capturas

Atenção: o texto da narração é enviado ao serviço de voz da Microsoft (edge-tts).
Para mudar o que é dito ou feito em cada cena, edite a lista CENAS no fim do arquivo.
"""
import argparse
import asyncio
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "video"
PORTA = 8765
URL = f"http://localhost:{PORTA}"
LARGURA, ALTURA = 1280, 720
VOZ = "pt-BR-FranciscaNeural"      # alternativa masculina: pt-BR-AntonioNeural
VELOCIDADE = "+0%"
FOLGA = 0.7                        # silêncio (s) entre o fim de uma fala e a cena seguinte

CURSOR_JS = """
(() => {
  const criar = () => {
    if (document.getElementById('__cursor')) return;
    const c = document.createElement('div');
    c.id = '__cursor';
    c.style.cssText = 'position:fixed;z-index:2147483647;pointer-events:none;width:22px;height:22px;' +
      'margin:-11px 0 0 -11px;border-radius:50%;background:rgba(42,120,214,.30);border:2px solid #2a78d6;' +
      'left:-50px;top:-50px;transition:transform .12s';
    document.documentElement.appendChild(c);
    addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
    addEventListener('mousedown', () => { c.style.transform = 'scale(.55)'; }, true);
    addEventListener('mouseup', () => { c.style.transform = 'scale(1)'; }, true);
  };
  if (document.documentElement) criar();
  addEventListener('DOMContentLoaded', criar);
})();
"""

ROLAR_JS = """
([dy, ms]) => new Promise(fim => {
  const el = document.querySelector('[data-testid="stMain"]') || document.scrollingElement;
  const y0 = el.scrollTop, t0 = performance.now();
  const passo = t => {
    const k = Math.min(1, (t - t0) / ms);
    const e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
    el.scrollTop = y0 + dy * e;
    k < 1 ? requestAnimationFrame(passo) : fim();
  };
  requestAnimationFrame(passo);
})
"""


# ------------------------------------------------------------------ ajudantes de tela
async def pausa(pg, s: float) -> None:
    await pg.wait_for_timeout(int(s * 1000))


async def rolar(pg, px: float, s: float = 1.5) -> None:
    """Rola a página px pixels (negativo = para cima) de forma suave, em s segundos."""
    await pg.evaluate(ROLAR_JS, [px, s * 1000])


async def mostrar(pg, loc, s: float = 1.2, altura: float = 0.35) -> None:
    """Rola suavemente até o elemento ficar a `altura` (fração) da janela."""
    # Durante uma atualização o Streamlit mantém por instantes o widget antigo ao lado do novo.
    for _ in range(150):
        if await loc.count() == 1:
            break
        await pausa(pg, 0.2)
    await loc.wait_for(state="attached", timeout=30_000)
    y = await loc.evaluate("e => e.getBoundingClientRect().top")
    dy = y - ALTURA * altura
    if abs(dy) > 30:
        await rolar(pg, dy, s)


async def apontar(pg, loc) -> None:
    """Leva o cursor até o centro do elemento."""
    await mostrar(pg, loc)
    caixa = await loc.bounding_box()
    await pg.mouse.move(caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2, steps=30)
    await pausa(pg, 0.25)


async def clicar(pg, loc) -> None:
    await apontar(pg, loc)
    await loc.click()


async def digitar(pg, loc, texto: str) -> None:
    await clicar(pg, loc)
    await loc.press_sequentially(texto, delay=70)


async def numero(pg, rotulo, valor: str) -> None:
    """Preenche um st.number_input e confirma com Enter."""
    loc = pg.get_by_label(rotulo)
    await clicar(pg, loc)
    await loc.press("Control+a")
    await loc.press_sequentially(valor, delay=90)
    await loc.press("Enter")
    await pausa(pg, 0.9)


async def escolher(pg, indice: int, busca: str, opcao: str) -> None:
    """Escolhe uma opção em um st.selectbox digitando a busca."""
    campo = pg.locator('[data-testid="stSelectbox"]').nth(indice).locator("input")
    await clicar(pg, campo)
    await campo.press_sequentially(busca, delay=70)
    await pausa(pg, 0.6)
    await pg.get_by_role("option", name=opcao, exact=True).click()
    await pausa(pg, 1.2)


# ------------------------------------------------------------------ cenas
async def cena_decisao_apoiada(pg, _senha: str) -> None:
    await pausa(pg, 3.0)
    await apontar(pg, pg.get_by_text("vale a pena trocar de smartphone ou manter o atual?"))
    await pausa(pg, 6.0)
    await apontar(pg, pg.get_by_text(re.compile("calcula o custo de cada caminho em reais")))


async def cena_usuarios(pg, _senha: str) -> None:
    await pausa(pg, 1.0)
    await apontar(pg, pg.get_by_text(re.compile("Credenciais de teste no README")))


async def cena_abertura(pg, senha: str) -> None:
    await pausa(pg, 0.8)
    await digitar(pg, pg.get_by_label("Usuário", exact=True), "consumidor")
    await digitar(pg, pg.get_by_label("Senha", exact=True), senha)
    await pausa(pg, 0.4)
    await clicar(pg, pg.get_by_role("button", name="Entrar"))


async def cena_aparelho(pg, _senha: str) -> None:
    # A fala desta cena começa enquanto a página carrega depois do login.
    await pg.get_by_role("heading", name=re.compile("Seu aparelho atual")).wait_for(timeout=60_000)
    await pausa(pg, 1.5)
    await escolher(pg, 0, "Galaxy A54", "Samsung Galaxy A54 5G")
    await numero(pg, "Valor pago (R$)", "2200")
    await numero(pg, "Anos de uso", "2")


async def cena_uso(pg, _senha: str) -> None:
    await pausa(pg, 1.5)
    await numero(pg, re.compile("Quanto você conseguiria"), "1650")
    await apontar(pg, pg.get_by_text("Sugestão estimada pela regressão"))
    await pausa(pg, 2.0)
    await apontar(pg, pg.get_by_text("Saúde da bateria (%)"))
    await pausa(pg, 1.5)
    await apontar(pg, pg.get_by_text("O aparelho atende às suas necessidades?"))
    await pausa(pg, 1.0)
    await numero(pg, re.compile("Gastos previstos por ano"), "450")


async def cena_catalogo(pg, _senha: str) -> None:
    await mostrar(pg, pg.get_by_role("heading", name=re.compile("Encontrado no catálogo")), 1.5, 0.12)
    await pausa(pg, 2.5)
    await mostrar(pg, pg.get_by_text("Nota de adequação atual"), 1.5, 0.15)
    await pausa(pg, 2.5)
    await mostrar(pg, pg.get_by_text("Posição em relação ao mercado (catálogo)"), 1.5, 0.15)
    await pausa(pg, 2.0)


async def cena_simulacao(pg, _senha: str) -> None:
    await clicar(pg, pg.get_by_role("link", name=re.compile("Próximo: simular a troca")))
    await pg.get_by_role("heading", name=re.compile("Simulação")).wait_for(timeout=60_000)
    await pausa(pg, 1.5)
    await apontar(pg, pg.get_by_text("Pesos dos critérios"))
    await pausa(pg, 2.0)
    await mostrar(pg, pg.get_by_role("heading", name="Novo aparelho"), 1.2, 0.15)
    await escolher(pg, 0, "Galaxy S24", "Samsung Galaxy S24 5G")
    await numero(pg, "Preço à vista (R$)", "5400")
    await apontar(pg, pg.get_by_text("Horizonte de análise (anos)"))
    await pausa(pg, 1.0)


async def cena_resultado(pg, _senha: str) -> None:
    await rolar(pg, -5000, 1.5)
    await apontar(pg, pg.locator('[data-testid="stMetric"]').first)
    await pausa(pg, 5.0)
    await mostrar(pg, pg.locator(".js-plotly-plot").first, 1.5, 0.12)
    await pausa(pg, 3.5)
    await mostrar(pg, pg.locator(".js-plotly-plot").nth(1), 1.5, 0.12)
    await pausa(pg, 3.5)
    await mostrar(pg, pg.get_by_role("heading", name="Ranking", exact=True), 1.5, 0.12)
    await pausa(pg, 2.0)


async def cena_relatorio(pg, _senha: str) -> None:
    await clicar(pg, pg.get_by_role("link", name=re.compile("Ver relatório completo")))
    await pg.get_by_role("heading", name=re.compile("Relatório da decisão")).wait_for(timeout=60_000)
    await pausa(pg, 3.0)
    await mostrar(pg, pg.get_by_role("heading", name="Ranking", exact=True), 1.5, 0.12)
    await pausa(pg, 2.5)
    await clicar(pg, pg.get_by_text(re.compile("Ver relatório completo: ranking de todo o catálogo")))
    await pausa(pg, 3.0)
    await mostrar(pg, pg.get_by_role("heading", name="Comparativo por critério"), 2.0, 0.12)
    await pausa(pg, 2.0)


async def cena_decisao(pg, _senha: str) -> None:
    await mostrar(pg, pg.get_by_role("heading", name="Sua decisão"), 1.8, 0.12)
    await pausa(pg, 2.5)
    await clicar(pg, pg.get_by_text("Manter o aparelho atual", exact=True))
    await pausa(pg, 1.5)
    await apontar(pg, pg.get_by_role("button", name=re.compile("Baixar relatório")))
    await pausa(pg, 2.0)


CENAS = [
    (cena_decisao_apoiada,
     "Este é o TrocaCerta, um sistema de apoio à decisão. A decisão que ele apoia é uma só: vale a pena trocar "
     "o smartphone atual por um novo, ou é melhor manter o aparelho que já temos? É uma decisão semiestruturada: "
     "o cálculo financeiro é objetivo, mas o peso de cada critério depende de quem decide."),
    (cena_usuarios,
     "O sistema tem dois usuários principais. O consumidor, que é uma pessoa decidindo sobre o próprio aparelho. "
     "E o gestor de TI, que precisa planejar a renovação dos celulares de uma empresa, respeitando o orçamento. "
     "Há ainda um administrador, que mantém o catálogo e os parâmetros do modelo."),
    (cena_abertura,
     "Neste vídeo, vamos acompanhar o modo consumidor."),
    (cena_aparelho,
     "O primeiro passo é informar o aparelho que temos hoje. O catálogo tem mais de duzentos modelos. "
     "Vamos escolher um Galaxy A54, comprado por dois mil e duzentos reais, com dois anos de uso."),
    (cena_uso,
     "O sistema sugere um valor de revenda, estimado por uma regressão de depreciação, mas podemos ajustar. "
     "Informamos também a condição do aparelho, a saúde da bateria, se ele ainda atende às nossas "
     "necessidades e quanto esperamos gastar com ele por ano."),
    (cena_catalogo,
     "Com esses dados, o TrocaCerta localiza o aparelho no catálogo, calcula uma nota de adequação "
     "e mostra a posição dele em relação ao mercado."),
    (cena_simulacao,
     "Na simulação, definimos o peso de cada critério, como câmera, bateria e custo, e escolhemos o aparelho "
     "pretendido. Os pesos refletem o que mais importa para quem decide. Aqui, o pretendido é um Galaxy S24, "
     "por cinco mil e quatrocentos reais, em um horizonte de três anos."),
    (cena_resultado,
     "O resultado aparece na hora: o veredito com a justificativa, o saldo financeiro em reais, a evolução "
     "desse saldo ano a ano e o ranking das alternativas, calculado pelo método TOPSIS. "
     "Uma das alternativas é sempre manter o aparelho atual e, neste exemplo, é ela a recomendação."),
    (cena_relatorio,
     "Por fim, o relatório reúne tudo: o resumo em texto, os indicadores, o ranking e o comparativo "
     "critério a critério. Também é possível abrir o ranking com todos os aparelhos do catálogo."),
    (cena_decisao,
     "O sistema apoia, mas não decide. A decisão final é de quem usa, e pode ser registrada e baixada "
     "junto com o relatório. Esse é o TrocaCerta."),
]


# ------------------------------------------------------------------ áudio, app e montagem
def ffmpeg_exe() -> str:
    import imageio_ffmpeg
    return shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()


def duracao(arquivo: Path) -> float:
    saida = subprocess.run([ffmpeg_exe(), "-i", str(arquivo)], capture_output=True, text=True,
                           encoding="utf-8", errors="replace").stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", saida).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


async def gerar_falas(pasta: Path) -> list[tuple[Path, float]]:
    import edge_tts
    falas = []
    for i, (_, texto) in enumerate(CENAS):
        arq = pasta / f"fala_{i:02d}.mp3"
        await edge_tts.Communicate(texto, VOZ, rate=VELOCIDADE).save(str(arq))
        falas.append((arq, duracao(arq)))
        print(f"  fala {i + 1}/{len(CENAS)}: {falas[-1][1]:.1f} s")
    return falas


def subir_app() -> subprocess.Popen:
    proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", str(PORTA),
         "--server.headless", "true", "--browser.gatherUsageStats", "false",
         "--client.toolbarMode", "viewer", "--server.fileWatcherType", "none"],
        cwd=RAIZ, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(120):
        try:
            if urllib.request.urlopen(f"{URL}/_stcore/health", timeout=2).status == 200:
                return proc
        except OSError:
            time.sleep(0.5)
    proc.kill()
    raise RuntimeError("O Streamlit não respondeu.")


def tempo_srt(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3_600_000:02d}:{ms // 60_000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


async def gravar(pasta: Path, falas: list, senha: str, ensaio: bool) -> tuple[Path, float, list[float]]:
    """Percorre as cenas gravando a tela. Devolve (vídeo bruto, corte inicial, início de cada cena)."""
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        nav = await pw.chromium.launch()
        ctx = await nav.new_context(viewport={"width": LARGURA, "height": ALTURA}, locale="pt-BR",
                                    record_video_dir=str(pasta),
                                    record_video_size={"width": LARGURA, "height": ALTURA})
        await ctx.add_init_script(CURSOR_JS)
        # Aquecimento fora da gravação: o primeiro acesso carrega o catálogo e é bem mais lento.
        frio = await nav.new_context(viewport={"width": LARGURA, "height": ALTURA}, locale="pt-BR")
        pf = await frio.new_page()
        await pf.goto(URL)
        await pf.get_by_label("Usuário", exact=True).fill("consumidor")
        await pf.get_by_label("Senha", exact=True).fill(senha)
        await pf.get_by_role("button", name="Entrar").click()
        await pf.get_by_role("link", name=re.compile("Próximo: simular a troca")).wait_for(timeout=120_000)
        await pf.get_by_role("link", name=re.compile("Próximo: simular a troca")).click()
        await pf.get_by_role("link", name=re.compile("Ver relatório completo")).wait_for(timeout=120_000)
        await frio.close()
        t_video = time.monotonic()
        pg = await ctx.new_page()
        await pg.goto(URL)
        await pg.get_by_role("button", name="Entrar").wait_for(timeout=60_000)
        await pausa(pg, 1.0)
        t0 = time.monotonic()
        inicios = []
        for i, (acao, _) in enumerate(CENAS):
            inicio = time.monotonic() - t0
            inicios.append(inicio)
            print(f"  cena {i + 1}/{len(CENAS)}: {acao.__name__} (início em {inicio:.1f} s)")
            await acao(pg, senha)
            if ensaio:
                await pg.screenshot(path=str(SAIDA / f"ensaio_{i + 1:02d}_{acao.__name__}.png"))
            else:
                falta = inicio + falas[i][1] + FOLGA - (time.monotonic() - t0)
                if falta > 0:
                    await pausa(pg, falta)
        await pausa(pg, 1.0)
        video = pg.video
        await ctx.close()
        bruto = Path(await video.path())
        await nav.close()
    return bruto, t0 - t_video, inicios


def montar(bruto: Path, corte: float, inicios: list[float], falas: list, destino: Path) -> None:
    cmd = [ffmpeg_exe(), "-y", "-ss", f"{corte:.3f}", "-i", str(bruto)]
    filtros = []
    for i, (arq, _) in enumerate(falas):
        cmd += ["-i", str(arq)]
        filtros.append(f"[{i + 1}:a]adelay={int(inicios[i] * 1000)}:all=1[a{i}]")
    mistura = "".join(f"[a{i}]" for i in range(len(falas)))
    filtros.append(f"{mistura}amix=inputs={len(falas)}:normalize=0,apad[a]")
    cmd += ["-filter_complex", ";".join(filtros), "-map", "0:v", "-map", "[a]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(destino)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(r.stderr[-2000:])


async def principal(ensaio: bool) -> None:
    senha = tomllib.loads((RAIZ / ".streamlit" / "secrets.toml").read_text(encoding="utf-8"))[
        "usuarios"]["consumidor"]["senha"]
    SAIDA.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        pasta = Path(tmp)
        falas = []
        if not ensaio:
            print("Gerando a narração...")
            falas = await gerar_falas(pasta)
        print("Subindo o app...")
        app = subir_app()
        try:
            print("Gravando a tela...")
            bruto, corte, inicios = await gravar(pasta, falas, senha, ensaio)
        finally:
            app.kill()
        if ensaio:
            print(f"Ensaio concluído. Capturas em {SAIDA}")
            return
        print("Montando o vídeo...")
        destino = SAIDA / "trocacerta_apresentacao.mp4"
        montar(bruto, corte, inicios, falas, destino)
        legendas = "\n".join(
            f"{i + 1}\n{tempo_srt(inicios[i])} --> {tempo_srt(inicios[i] + falas[i][1])}\n{texto}\n"
            for i, (_, texto) in enumerate(CENAS))
        destino.with_suffix(".srt").write_text(legendas, encoding="utf-8")
        print(f"Pronto: {destino} ({duracao(destino):.0f} s)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ensaio", action="store_true", help="sem voz: percorre o fluxo e salva capturas")
    asyncio.run(principal(ap.parse_args().ensaio))
