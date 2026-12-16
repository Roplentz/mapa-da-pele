#!/usr/bin/env python3
"""Teste de interface do Mapa da Pele com banco simulado (sem internet e sem Supabase).

Monta uma pasta temporária com app/ e troca app/supabase.js por tests/ui/mock_supabase.js,
sobe um servidor local e confere, no computador e no celular:
  - entrar e completar o cadastro de profissional (conta simulada do coordenador);
  - modo comercial (?modo=comercial): selo visível, controles de IA escondidos;
  - modo pesquisa: controles de IA visíveis;
  - marca do relatório salva na tela Conta;
  - com --foto CAMINHO (foto frontal de rosto com autorização de uso): análise, PDF da
    avaliação, duas sessões salvas, comparação lado a lado e PDF de evolução.

Uso:
  python3 tools/build_app.py          # gera os arquivos do app (sem --ai basta para o modo comercial)
  pip install playwright && python3 -m playwright install chromium
  python3 tests/ui/teste_basico.py [--foto rosto.jpg] [--saida /tmp/mdp-teste]

Senha da conta simulada: a que está em mock_supabase.js (só existe no banco simulado).
Sai com código 1 se algo falhar. Capturas de tela e PDFs ficam na pasta de saída.
"""
import argparse, asyncio, base64, functools, http.server, os, shutil, sys, tempfile, threading
from playwright.async_api import async_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
APP = os.path.join(RAIZ, "app")
EMAIL, SENHA = "plentz.rodrigo@gmail.com", "senha12345"
falhas = []

def confere(cond, texto):
    print(("ok   " if cond else "FALHA") + " " + texto)
    if not cond:
        falhas.append(texto)

def montar_pasta():
    if not os.path.exists(os.path.join(APP, "vision_bundle.js")):
        sys.exit("Rode antes: python3 tools/build_app.py")
    d = tempfile.mkdtemp(prefix="mdp-ui-")
    for nome in os.listdir(APP):
        if nome != "supabase.js":
            os.symlink(os.path.join(APP, nome), os.path.join(d, nome))
    shutil.copy(os.path.join(RAIZ, "tests", "ui", "mock_supabase.js"), os.path.join(d, "supabase.js"))
    return d

def servir(pasta):
    class Silencioso(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Silencioso, directory=pasta)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/index.html"

async def entrar(pg, url):
    await pg.goto(url); await pg.wait_for_timeout(800)
    await pg.fill("#lgE", EMAIL); await pg.fill("#lgS", SENHA); await pg.click("#lgOk"); await pg.wait_for_timeout(500)
    if await pg.is_visible("#pfN"):
        await pg.fill("#pfN", "Profissional Teste"); await pg.fill("#pfR", "12345-F"); await pg.click("#pfOk"); await pg.wait_for_timeout(500)

async def analisar(pg, foto):
    await pg.set_input_files("#file", foto)
    st = ""
    for _ in range(120):
        await pg.wait_for_timeout(1000); st = await pg.inner_text("#status")
        if "pronta" in st or "Erro" in st or "Nenhum" in st:
            break
    return st

async def baixar_pdf(pg, saida, nome):
    await pg.wait_for_selector("#pdfdlg:not([hidden])")
    await pg.fill("#pdfNome", "Cliente Teste"); await pg.click("#pdfOk")
    for _ in range(80):
        await pg.wait_for_timeout(500)
        if await pg.evaluate("document.getElementById('pdfdlg').hidden"):
            break
    b64 = await pg.evaluate("""(async()=>{const b=window.__ultimoPDF;if(!b)return null;const u=new Uint8Array(await b.arrayBuffer());
      let s='';for(let i=0;i<u.length;i+=32768)s+=String.fromCharCode.apply(null,u.subarray(i,i+32768));return btoa(s)})()""")
    confere(b64 is not None, f"PDF {nome} gerado")
    if b64:
        dados = base64.b64decode(b64)
        confere(dados.startswith(b"%PDF-") and dados.rstrip().endswith(b"%%EOF"), f"PDF {nome} com cabeçalho e fim válidos")
        open(os.path.join(saida, nome + ".pdf"), "wb").write(dados)

async def conferir_acompanhamento(pg, nome, modo, saida):
    await pg.click("#bTrk")
    await pg.wait_for_selector("#plist > *")
    # Sessão local com imagem sintética para testar o botão dinâmico sem --foto.
    await pg.evaluate("""async () => {
        const img = await new Promise(resolve => document.createElement('canvas').toBlob(resolve));
        await new Promise((resolve, reject) => {
            const r = indexedDB.open('mapa-da-pele-pro-u1');
            r.onerror = () => reject(r.error);
            r.onsuccess = () => {
                const db = r.result, code = 'TESTE21';
                const tx = db.transaction(['participants', 'sessions'], 'readwrite');
                tx.oncomplete = () => { db.close(); resolve(); };
                tx.onabort = () => reject(tx.error);
                tx.objectStore('participants').put({code});
                tx.objectStore('sessions').put({code, id:'teste21', data:'2026-01-01',
                    rotulo:'Teste', G:{}, counts:{acne:0}, ita:0, img, mk:img, W:300, H:150});
            };
        });
    }""")
    await pg.click("#bTrk")
    await pg.click('#plist [data-c="TESTE21"]')
    await pg.wait_for_selector('[data-pdf="teste21"]')
    pesquisa = modo == "pesquisa"
    for seletor in ["#bLes", "#bVal", '[data-ann="teste21"]']:
        item = pg.locator(seletor)
        confere(await item.count() == 1 and await item.is_visible() == pesquisa,
                f"[{nome}/{modo}] visibilidade de {seletor}")
    await pg.screenshot(path=os.path.join(saida, f"acomp_{nome}_{modo}.png"), full_page=True)
    # Abre inclusive pelo DOM para verificar a proteção da seção de forma independente.
    await pg.dispatch_event('[data-ann="teste21"]', "click")
    await pg.wait_for_selector("#annsec:not([hidden])", state="attached")
    confere(await pg.is_visible("#annsec") == pesquisa, f"[{nome}/{modo}] seção de anotação")

async def testar_rugas(pg):
    await pg.click("#rugOpen")
    await pg.wait_for_selector("#rugCanvas")
    async def traco(tool):
        await pg.click(f'[data-rtool="{tool}"]')
        b = await pg.locator("#rugCanvas").bounding_box()
        x,y = b["x"]+b["width"]/2,b["y"]+b["height"]/2
        await pg.mouse.move(x-32,y)
        await pg.mouse.down()
        await pg.mouse.move(x+32,y+4,steps=10)
        await pg.mouse.up()
    await traco("linha")
    confere("1 traçado" in await pg.inner_text("#rugTotals"), "traçado de ruga")
    await pg.select_option("#rugGrade","2")
    await pg.fill("#rugWidth","0.60")
    await pg.locator("#rugWidth").blur()
    confere("mm²" in await pg.inner_text("#rugArea"), "área aparente com largura informada")
    await pg.select_option("#rugType","Estática")
    await pg.fill("#rugNote","Teste de revisão")
    await pg.locator("#rugNote").blur()
    await pg.click("#rugPlus")
    await traco("regua")
    confere(await pg.is_hidden("#rugFields"), "régua independente")
    await traco("apagar")
    await pg.click("#rugUndo")
    await pg.click("#rugFit")
    for camada in ["auto","manual","foto","mix"]:
        await pg.select_option("#rugLayer",camada)
    await pg.select_option("#rugList","0")
    confere(await pg.input_value("#rugGrade")=="2" and await pg.input_value("#rugNote")=="Teste de revisão", "classificação e observação")
    await pg.click("#rugDelete")
    await pg.click("#rugUndo")
    confere("1 traçado" in await pg.inner_text("#rugTotals"), "desfazer exclusão")
    await pg.click("#rugOk")

async def painel_pro(pg, nome, modo, saida):
    if modo == "pesquisa":
        confere(await pg.is_hidden("#pHome") and await pg.is_hidden("#pro"), "pesquisa preservada")
        return
    await pg.wait_for_function("document.querySelector('#pCount').textContent==='0'")
    confere(await pg.is_visible("#pro") and await pg.is_hidden("#pResume"), "painel inicial vazio")
    confere(await pg.evaluate("document.documentElement.scrollWidth<=innerWidth"), "painel sem rolagem horizontal")
    await pg.wait_for_selector("#pMesh polygon",state="attached")
    await pg.screenshot(path=os.path.join(saida, f"painel_{nome}.png"))
    if nome == "pc":
        await pg.click("#pFold")
        confere(await pg.get_attribute("#pFold","aria-expanded")=="false","menu compacto")
        await pg.click("#pFold")
    async with pg.expect_file_chooser():
        await pg.click("#pNew")
    confere(True, "seletor de foto em um toque")
    await pg.click("#navAna")

async def jornada_pro(pg, url, nome, saida):
    await pg.click('#pHome')
    await pg.wait_for_selector('#jList button')
    for codigo in ['PAC11','PAC12']:
        await pg.click('#jNew')
        await pg.fill('#idCod',codigo)
        await pg.fill('#idNome','Pessoa Fictícia')
        await pg.fill('#idNasc','1990-01-01')
        await pg.select_option('#idSexo','F')
        await pg.click('#idOk')
        await pg.wait_for_selector('#jFlow:not([hidden])')
        confere(codigo in await pg.inner_text('#jCode'), 'ficha ativa '+codigo)
        await pg.click('#pHome')
        await pg.wait_for_selector('#jList button')
    confere('Pessoa Fictícia' not in await pg.inner_text('#pro'), 'painel sem nome de paciente')
    await pg.fill('#jFind','PAC12')
    await pg.click('#jList button')
    confere(await pg.input_value('#idCod')=='PAC12', 'homônimos separados por código')
    async with pg.expect_file_chooser():
        await pg.click('#jUpload')
    confere('PAC12' in await pg.inner_text('#jCode'),'cancelar seleção mantém a ficha correta')
    await pg.click('#jEnd')
    await pg.click('#jTheme')
    confere(await pg.get_attribute('#jTheme','aria-pressed')=='true','tema escuro')
    await pg.wait_for_selector('#jList button')
    await pg.evaluate("window.dispatchEvent(new Event('resize'))")
    confere(await pg.is_visible('#pro') and await pg.is_hidden('#trk'),'redimensionar preserva painel')
    await pg.screenshot(path=os.path.join(saida, f"jornada_{nome}.png"),full_page=True)
    await pg.click('#bConta')
    await pg.click('#pfSair')
    await pg.wait_for_selector('#lgOk')
    await pg.fill('#lgE','outro@example.org')
    await pg.fill('#lgS',SENHA)
    await pg.click('#lgOk')
    await pg.fill('#pfN','Segundo Profissional')
    await pg.fill('#pfR','98765-F')
    await pg.click('#pfOk')
    await pg.wait_for_function("document.querySelector('#pCount').textContent==='0'")
    confere(await pg.locator('#jList button').count()==0 and await pg.locator('#pRows button').count()==0,'segunda conta sem registros da primeira')
    confere('Clínica Teste' not in await pg.inner_text('#pro'),'marca isolada por conta')
    await entrar(pg,url+'?modo=comercial')
    await pg.wait_for_selector('#jList button')
    confere('PAC11' in await pg.inner_text('#jList') and 'PAC12' in await pg.inner_text('#jList'),'retorno à primeira conta preserva o histórico')

async def main(a):
    os.makedirs(a.saida, exist_ok=True)
    pasta = montar_pasta(); srv, url = servir(pasta)
    erros = []
    async with async_playwright() as p:
        nav = await p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"])
        for nome, tela in [("pc", (1366, 1000)), ("cel", (390, 844))]:
            for modo in ["comercial", "pesquisa"]:
                ctx = await nav.new_context(viewport={"width": tela[0], "height": tela[1]})
                pg = await ctx.new_page(); pg.on("pageerror", lambda e: erros.append(str(e)))
                await entrar(pg, f"{url}?modo={modo}")
                confere(await pg.evaluate("document.body.dataset.modo") == modo, f"[{nome}] modo {modo} aplicado")
                confere("modo=" not in pg.url, f"[{nome}] parâmetro ?modo= retirado do endereço")
                await painel_pro(pg, nome, modo, a.saida)
                confere(await pg.is_visible(".pillmodo") == (modo == "comercial"), f"[{nome}] selo comercial só no modo comercial")
                confere((await pg.text_content("#brandVer")).startswith(modo.capitalize()), f"[{nome}] identificação de {modo}")
                ia = await pg.evaluate("getComputedStyle(document.getElementById('srcs')).display!='none'")
                confere(ia == (modo == "pesquisa"), f"[{nome}] controles de IA só no modo pesquisa")
                if nome == "pc" and modo == "comercial":
                    await pg.click("#bConta"); await pg.wait_for_timeout(600)
                    confere(await pg.is_visible("#modoSeg"), "coordenador vê a troca de modo")
                    await pg.fill("#mkC", "Clínica Teste"); await pg.fill("#mkT", "(51) 0000-0000"); await pg.click("#mkOk")
                    marca = await pg.evaluate("JSON.parse(localStorage.getItem('mdp-marca:u1')||'{}')")
                    confere(marca.get("clinica") == "Clínica Teste", "marca salva no navegador")
                    await pg.screenshot(path=os.path.join(a.saida, "conta.png"), full_page=True)
                    if a.foto:
                        await pg.click("#side [data-go=analise]")
                        st = await analisar(pg, a.foto)
                        confere("pronta" in st, f"análise concluída ({st})")
                        await pg.click("#revisao summary")
                        for tipo in ["acne", "spots", "scars", "pelos"]:
                            await pg.select_option("#tipoPonto", tipo)
                            confere(bool(await pg.inner_text("#numPonto")), f"revisão de {tipo}")
                        confere("Revisar pontos" in await pg.inner_text("#cards"), "triagem comercial sem grau automático")
                        await pg.click("#pHome")
                        await pg.click("#pResume")
                        await pg.click("#pShow")
                        confere(await pg.is_visible("#pStage") and await pg.locator("#pValues p").count()==5, "apresentação da foto atual")
                        confere("Clínica Teste" in await pg.inner_text("#pName") and await pg.locator("#pStage textarea").count()==0, "marca sem notas internas")
                        await pg.keyboard.press("Escape")
                        confere(await pg.is_visible("#cv") and await pg.is_hidden("#pStage"), "sair preserva a análise")
                        await testar_rugas(pg)
                        await pg.click("#bPdf"); await baixar_pdf(pg, a.saida, "avaliacao")
                        for data, rot in [("2026-01-01", "Linha de base"), ("2026-02-01", "Reavaliação")]:
                            await pg.click("#side [data-go=analise]"); await pg.click("#bSave"); await pg.wait_for_timeout(300)
                            if await pg.is_visible("#svNew"):
                                await pg.fill("#svNew", "T001")
                            if rot=='Reavaliação':
                                confere(await pg.input_value('#svP')=='T001' and await pg.is_disabled('#svP'),'foto vinculada ao código salvo')
                                await pg.fill('#jNext','2030-01-01')
                                await pg.fill('#jProc','Teste local')
                            await pg.fill("#svD", data); await pg.fill("#svR", rot); await pg.click("#svOk"); await pg.wait_for_timeout(1500)
                        await pg.click("#side [data-go=acomp]"); await pg.wait_for_timeout(1500)
                        confere(await pg.is_visible("#cmpcv"), "comparação aparece com duas sessões")
                        await pg.locator("#cmpbox").screenshot(path=os.path.join(a.saida, "comparacao.png"))
                        await pg.locator("[data-rugas]").first.click()
                        confere("1 traçado" in await pg.inner_text("#rugTotals"), "reabertura da sessão com traçado")
                        await pg.click("#rugCancel")
                        confere("Traçados manuais" in await pg.inner_text("#cmpbox"), "comparação manual")
                        await pg.click("#cmpPdf"); await baixar_pdf(pg, a.saida, "evolucao")
                await pg.screenshot(path=os.path.join(a.saida, f"{nome}_{modo}.png"))
                await conferir_acompanhamento(pg, nome, modo, a.saida)
                if modo == "comercial":
                    await pg.click("#pHome")
                    await pg.wait_for_selector("#pRows button")
                    esperado = ["2","3","1"] if nome == "pc" and a.foto else ["1","1","0"]
                    confere(await pg.locator(".pStats b").all_text_contents()==esperado, "totais locais com histórico")
                    if nome=='pc' and a.foto:
                        confere('T001' in await pg.inner_text('#jAgenda'), 'retorno agendado')
                    await pg.click("#pResume")
                    confere(await pg.is_visible("#pdetail"),"retoma acompanhamento")
                    await pg.locator("[data-apresentar]").first.click()
                    await pg.wait_for_selector("#pStage")
                    confere("TESTE21" not in await pg.inner_text("#pStage"),"sem código no modo de apresentação")
                    await pg.click("#pExit")
                    confere(await pg.is_visible("#pdetail"),"retorno ao histórico")
                    await jornada_pro(pg,url,nome,a.saida)
                await ctx.close()
        await nav.close()
    srv.shutdown(); shutil.rmtree(pasta, ignore_errors=True)
    confere(not erros, "sem erros de JavaScript" + ("" if not erros else ": " + " | ".join(erros[:5])))
    print(f"\n{len(falhas)} falha(s). Arquivos em {a.saida}")
    sys.exit(1 if falhas else 0)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--foto", help="foto frontal de rosto (com autorização de uso)")
    ap.add_argument("--saida", default=os.path.join(tempfile.gettempdir(), "mdp-teste"))
    asyncio.run(main(ap.parse_args()))
