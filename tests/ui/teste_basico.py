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

async def testar_face3d(pg,saida):
    await pg.click("#dOpen")
    await pg.wait_for_selector("#dView")
    await pg.wait_for_timeout(400)
    async def marcar(tipo):
        await pg.click(f'[data-dtool="{tipo}"]')
        b=await pg.locator("#dView").bounding_box()
        x,y=b["x"]+.5*b["width"],b["y"]+.5*b["height"]
        if tipo=="ponto":
            await pg.mouse.click(x,y)
        else:
            await pg.mouse.move(x-60,y-100)
            await pg.mouse.down()
            await pg.mouse.move(x+45,y-98,steps=12)
            await pg.mouse.up()
    await marcar("ponto")
    await pg.fill("#dLabel","Referência")
    await marcar("linha")
    confere(await pg.inner_text("#dCount")=="2 marcações","ponto e traçado na superfície 3D")
    await pg.click("#dRight")
    await pg.wait_for_function("document.querySelector('#dAngle').textContent.startsWith('30°')")
    await pg.select_option("#dStyle","relevo")
    for nome,w,h in [("pc",1366,1000),("cel",390,844)]:
        await pg.set_viewport_size({"width":w,"height":h})
        await pg.wait_for_timeout(450)
        confere(await pg.locator("#d3").evaluate("d=>d.scrollWidth<=d.clientWidth+1"),nome+" • Face 3D sem rolagem lateral")
        await pg.locator("#d3").screenshot(path=os.path.join(saida,"face3d_"+nome+".png"))
    await pg.select_option("#dStyle","rede")
    confere(await pg.is_visible("#dWire"),"controle da malha")
    await pg.fill("#dWire","0")
    await pg.select_option("#dStyle","porcelana")
    await pg.fill("#dLight","65")
    await pg.fill("#dPower","80")
    await pg.click('[data-pose="-45"]')
    await pg.wait_for_function("document.querySelector('#dAngle').textContent.startsWith('-45°')")
    confere(await pg.is_hidden("#dWire") and await pg.is_visible("#dLight"),"iluminação da porcelana")
    await pg.click('[data-pose="90"]')
    await pg.wait_for_function("document.querySelector('#dAngle').textContent.startsWith('90°')")
    await pg.click("#dFront")
    await pg.select_option("#dStyle","titanio")
    await pg.select_option("#dBg","noite")
    await pg.click("#dFull")
    confere(await pg.is_hidden("#dStyle") and await pg.is_visible("#dView"),"tela cheia")
    await pg.click("#dAuto")
    await pg.wait_for_timeout(650)
    await pg.click("#dAuto")
    confere(not (await pg.inner_text("#dAngle")).startswith("0°"),"rotação automática")
    await pg.click("#dFull")
    await pg.click("#dFront")
    await pg.wait_for_timeout(300)
    cdp = await pg.context.new_cdp_session(pg)
    b = await pg.locator("#dView").bounding_box()
    cx,cy=b["x"]+b["width"]/2,b["y"]+b["height"]/2
    for tipo,dist in [("touchStart",35),("touchMove",55),("touchEnd",0)]:
        pts=[{"x":cx+dist*i,"y":cy,"id":j} for j,i in enumerate([-1,1])] if dist else []
        await cdp.send("Input.dispatchTouchEvent",{"type":tipo,"touchPoints":pts})
    await cdp.detach()
    confere(int(await pg.input_value("#dScale"))>110 and await pg.inner_text("#dCount")=="2 marcações","pinça amplia sem criar marcações")
    await pg.click("#dFront")
    await pg.click("#dRight")
    async with pg.expect_download(timeout=30000) as evento:
        await pg.click("#dExport")
    png=await (await evento.value).path()
    with open(png,"rb") as f:
        cab=f.read(24)
    confere(cab[:4]==b"\x89PNG" and max(int.from_bytes(cab[i:i+4],"big") for i in (16,20))==2560,"PNG com 2560 pixels no maior lado")
    for _ in range(5): await pg.click("#dRight")
    await pg.wait_for_function("document.querySelector('#dAngle').textContent.includes('sem foto')")
    await marcar("ponto")
    confere(await pg.inner_text("#dCount")=="2 marcações","verso sem textura impede marcações")
    await pg.click("#dFront")
    await pg.click("#dRemove")
    await pg.click("#dUndo")
    await pg.click("#dOK")
    await pg.set_viewport_size({"width":1366,"height":1000})
    await pg.click("#dOpen")
    await pg.select_option("#dList","0")
    confere(await pg.input_value("#dLabel")=="Referência","descrição 3D preservada")
    await pg.click("#dClose")

async def testar_pelos(pg, saida):
    async def pintar(tool, pontos):
        await pg.click(f'[data-h="{tool}"]')
        b = await pg.locator("#hCanvas").bounding_box()
        for i,(x,y) in enumerate(pontos):
            await pg.mouse.move(b['x']+x*b['width'], b['y']+y*b['height'],steps=5 if i else 1)
            if not i: await pg.mouse.down()
        await pg.mouse.up()

    await pg.click("#hOpen")
    await pg.wait_for_selector("#hCanvas")
    inicial = await pg.inner_text("#hStats")
    antes = await pg.text_content("#ztab")
    for nome,w,h in [("cel",390,844),("pc",1366,1000)]:
        await pg.set_viewport_size({"width":w,"height":h})
        await pg.wait_for_timeout(250)
        confere(await pg.locator("#hDlg").evaluate("d=>d.scrollWidth<=d.clientWidth+1 && d.scrollHeight<=d.clientHeight+1"), nome+" • editor de pelos cabe na tela")
        await pg.locator("#hDlg").screenshot(path=os.path.join(saida,"pelos_"+nome+".png"),mask=[pg.locator("#hCanvas")],mask_color="#193f44")
    await pg.click("#hZoom")
    confere(await pg.inner_text("#hZoom")=="2×","zoom da revisão de pelos")
    await pg.click("#hZoom")
    await pg.click("#hZoom")
    linha=[(.21,.67),(.36,.72),(.50,.83),(.68,.72),(.79,.67)]
    await pintar("pincel",linha)
    pintada=await pg.inner_text("#hStats")
    confere(pintada!=inicial,"pincel muda a área excluída")
    await pintar("borracha",linha)
    confere(await pg.inner_text("#hStats")!=pintada,"borracha recupera área")
    await pg.click("#hUndo")
    confere(await pg.inner_text("#hStats")==pintada,"desfazer recupera a máscara")
    await pg.click("#hReset")
    confere(await pg.inner_text("#hStats")==inicial,"restaura automática")
    await pintar("pincel",linha)
    await pg.click("#hCancel")
    await pg.click("#hOpen")
    confere(await pg.inner_text("#hStats")==inicial,"cancelamento descarta edição")
    await pintar("laco",[(.15,.58),(.85,.58),(.78,.88),(.5,.94),(.22,.88)])
    nova=await pg.inner_text("#hStats")
    confere(nova!=inicial,"laço exclui parte inferior")
    await pg.click("#hApply")
    await pg.wait_for_selector("#hDlg",state="hidden",timeout=45000)
    confere(antes != await pg.text_content("#ztab"),"recálculo atualiza a tabela por zona")
    confere(nova in await pg.inner_text("#status"),"recálculo confirma área aplicada")
    confere("1 traçado" in await pg.inner_text("#rugOpen"),"recálculo preserva a revisão de rugas")
    await pg.click("#hOpen")
    confere(await pg.inner_text("#hStats")==nova,"máscara reaplicada ao abrir")
    await pg.click("#hCancel")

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
    await pg.wait_for_function("document.querySelector('img#pMesh')?.naturalWidth > 0")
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

SEMEAR_LEGADO = """async()=>{const c=document.createElement('canvas');c.width=8;c.height=8;
  const b=await new Promise(r=>c.toBlob(r,'image/jpeg'));
  const d=await new Promise((res,rej)=>{const r=indexedDB.open('mapa-da-pele',1);r.onupgradeneeded=()=>{const x=r.result;
    x.createObjectStore('participants',{keyPath:'code'});x.createObjectStore('sessions',{keyPath:'id'}).createIndex('code','code')};
    r.onsuccess=()=>res(r.result);r.onerror=()=>rej(r.error)});
  const G={wr:10,red:20,pg:30,tex:40,sh:5};
  await new Promise((res,rej)=>{const t=d.transaction(['participants','sessions'],'readwrite');
    t.objectStore('participants').put({code:'ANT01',criadoEm:'2026-10-01T10:00:00Z'});
    t.objectStore('participants').put({code:'T001',criadoEm:'2026-10-01T10:00:00Z'});
    for(const [id,code,data] of [['ant-1','ANT01','2026-10-01'],['ant-2','ANT01','2026-11-01'],['ant-3','T001','2026-10-05']])
      t.objectStore('sessions').put({id,code,data,rotulo:'Antiga',versao:'0.7.0',deteccao:'classic',calibracao:'branco dos olhos',
        W:8,H:8,pxmm:10,ita:40,hayG:0,G,counts:{acne:0,spots:0,scars:0},zones:[],qual:[],lm:[],img:b,mk:b,criadoEm:data+'T10:00:00Z'});
    t.oncomplete=res;t.onerror=()=>rej(t.error)});d.close();return true}"""

async def testar_legado(nav, url):
    """Base antiga (antes da 1.1): aviso, confirmação obrigatória, códigos em conflito preservados e base original intacta."""
    ctx = await nav.new_context(viewport={"width": 390, "height": 844})
    pg = await ctx.new_page(); erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    await pg.goto(url + "?modo=comercial"); await pg.wait_for_timeout(500)
    await pg.evaluate(SEMEAR_LEGADO)
    await entrar(pg, url)
    await pg.wait_for_selector("#legadoP:not([hidden])", timeout=8000)
    texto = await pg.inner_text("#legadoP")
    confere("3 sessões" in texto and "2 pacientes" in texto, "aviso das avaliações antigas com totais")
    # a conta já tem um paciente T001: a sessão antiga com esse código não pode ser misturada
    await pg.evaluate("""async()=>{const n=(await indexedDB.databases()).map(d=>d.name).find(x=>x.startsWith('mapa-da-pele-pro-'));
      const d=await new Promise(r=>{const q=indexedDB.open(n);q.onsuccess=()=>r(q.result)});
      await new Promise(r=>{const t=d.transaction('participants','readwrite');t.objectStore('participants').put({code:'T001',criadoEm:'2026-12-01'});t.oncomplete=r});d.close()}""")
    await pg.reload(); await entrar(pg, url)
    await pg.wait_for_selector("#legadoP:not([hidden])", timeout=8000)
    texto = await pg.inner_text("#legadoP")
    confere("2 sessões" in texto and "T001" in texto and "não serão trazidos" in texto, "código em conflito fica de fora")
    confere(await pg.is_disabled("#legadoP .legGo"), "trazer exige confirmação")
    await pg.check("#legadoP .legOk"); await pg.click("#legadoP .legGo"); await pg.wait_for_timeout(1500)
    confere(await pg.is_hidden("#legadoP"), "aviso some depois de trazer")
    confere((await pg.inner_text("#pCount")).strip() == "2", "sessões antigas aparecem no painel")
    restam = await pg.evaluate("""()=>new Promise(r=>{const q=indexedDB.open('mapa-da-pele');q.onsuccess=()=>{const t=q.result.transaction('sessions').objectStore('sessions').count();t.onsuccess=()=>{q.result.close();r(t.result)}}})""")
    confere(restam == 3, "base antiga continua intacta")
    await pg.reload(); await entrar(pg, url); await pg.wait_for_timeout(800)
    confere(await pg.is_hidden("#legadoP"), "aviso não volta depois de trazer")
    await pg.screenshot(path=os.path.join(tempfile.gettempdir(), "mdp-legado.png"))
    confere(not erros, "sem erros de JavaScript na importação antiga" + ("" if not erros else ": " + erros[0]))
    await ctx.close()

def fotos_captura(foto, pasta):
    """Variantes da foto de teste para a conferência da captura (PRO 1.2). A 'adequada' é ampliada e recebe
    textura fina para ter nitidez e resolução; as outras derivam dela. O arquivo original não é alterado."""
    from PIL import Image, ImageEnhance, ImageFilter
    import numpy as np
    im = Image.open(foto).convert("RGB")
    big = np.asarray(im.resize((2048, 2048), Image.LANCZOS)).astype(np.float32)
    tex = np.random.default_rng(1).normal(0, 9, (2048, 2048, 1))
    ok = Image.fromarray(np.clip(big + tex, 0, 255).astype(np.uint8))
    caminhos = {}
    for nome, img in [("adequada", ok), ("escura", ImageEnhance.Brightness(ok).enhance(0.33)),
                      ("escura_sem_foco", ImageEnhance.Brightness(ok.filter(ImageFilter.GaussianBlur(10))).enhance(0.33)),
                      ("inclinada", ok.rotate(24, resample=Image.BICUBIC, fillcolor=(200, 200, 200))),
                      ("desfocada", ok.filter(ImageFilter.GaussianBlur(14)))]:
        caminhos[nome] = os.path.join(pasta, f"captura_{nome}.jpg"); img.save(caminhos[nome], quality=95)
    return caminhos

async def estados_conferencia(pg):
    out = {}
    for li in await pg.locator("#confcap li").all():
        t = (await li.inner_text()).split("\n")
        out[t[0].strip()] = t[1].strip() if len(t) > 1 else ""
    return out

async def testar_captura(nav, url, foto, saida):
    """PRO 1.2: conferência (pose, luz, distância, foco), técnico × clínico, repetir ou registrar a limitação,
    comparação com a avaliação anterior e câmera negada oferecendo arquivo."""
    import hashlib
    fotos = fotos_captura(foto, saida)
    hashes = {k: hashlib.md5(open(v, "rb").read()).hexdigest() for k, v in fotos.items()}
    ctx = await nav.new_context(viewport={"width": 1366, "height": 1000})
    pg = await ctx.new_page(); erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    await pg.goto(url + "?modo=pesquisa"); await pg.wait_for_timeout(400)
    await entrar(pg, url); await pg.evaluate("localStorage.setItem('mdp-ia-auto','0')")
    esperado = {"adequada": {"Pose": "Adequada", "Distância": "Adequada", "Foco": "Adequada"},
                "escura": {"Luz": "Repetir"},  # A redução de brilho pode preservar a nitidez.
                "escura_sem_foco": {"Luz": "Repetir", "Foco": "Atenção"},
                "inclinada": {"Pose": "Repetir", "Foco": "Adequada"},
                "desfocada": {"Foco": "Repetir", "Pose": "Adequada"}}
    for nome in ["adequada", "inclinada", "escura", "escura_sem_foco", "desfocada"]:
        st = await analisar(pg, fotos[nome])
        est = await estados_conferencia(pg)
        confere(all(est.get(k) == v for k, v in esperado[nome].items()), f"conferência da foto {nome}: {est}")
        tem_rep = "Repetir" in est.values()
        confere(("Limita o resultado" in await pg.inner_text("#confcap")) == any(v != "Adequada" for v in est.values()), f"limitação clínica separada do aviso técnico ({nome})")
        await pg.locator("#confcap").screenshot(path=os.path.join(saida, f"conferencia_{nome}.png"))
        await pg.click("#bSave"); await pg.wait_for_timeout(400)
        if await pg.is_visible("#svNew"): await pg.fill("#svNew", "C900")
        else: await pg.select_option("#svP", "C900")
        await pg.wait_for_timeout(400)
        confere(await pg.is_visible("#svLimOk") == tem_rep, f"salvar pede decisão só quando há o que repetir ({nome})")
        if nome == "inclinada":
            caixa = await pg.inner_text("#svCap")
            confere("Comparado com a última avaliação" in caixa and "Posição da cabeça" in caixa, "comparação com a avaliação anterior aponta a pose")
            await pg.locator("#savebox").screenshot(path=os.path.join(saida, "salvar_inclinada.png"))
            await pg.fill("#svR", "Reavaliação"); await pg.click("#svOk"); await pg.wait_for_timeout(500)
            confere("problemas de captura" in await pg.inner_text("#msg"), "não salva sem decidir repetir ou registrar")
            async with pg.expect_file_chooser() as fc:
                await pg.click("#svRepArq")
            confere(fc is not None, "repetir abre a escolha de outra foto")
            continue
        if nome in ("adequada", "desfocada"):
            if tem_rep: await pg.check("#svLimOk")
            await pg.fill("#svR", "Linha de base" if nome == "adequada" else "Reavaliação")
            await pg.click("#svOk"); await pg.wait_for_selector("#expSeq", timeout=30000)
        else:
            await pg.click("#svX")
    sess = await pg.evaluate("""async()=>{const n=(await indexedDB.databases()).map(d=>d.name).find(x=>x.startsWith('mapa-da-pele-pro-'));
      const d=await new Promise(r=>{const q=indexedDB.open(n);q.onsuccess=()=>r(q.result)});
      const all=await new Promise(r=>{const q=d.transaction('sessions').objectStore('sessions').getAll();q.onsuccess=()=>r(q.result)});d.close();
      return all.filter(s=>s.code==='C900').map(s=>({rotulo:s.rotulo,cap:s.captura}))}""")
    base = [x for x in sess if x["rotulo"] == "Linha de base"]; rea = [x for x in sess if x["rotulo"] == "Reavaliação"]
    confere(len(sess) == 2 and base and rea, "salvou só as fotos decididas (adequada e desfocada com limitação)")
    if base and rea:
        confere(base[0]["cap"]["versao"] and not base[0]["cap"]["salvaComProblema"], "sessão adequada com parâmetros versionados")
        confere(rea[0]["cap"]["salvaComProblema"] and any(l.startswith("Foco") for l in rea[0]["cap"]["limitacoes"]), "limitação registrada na sessão salva com problema")
        confere(rea[0]["cap"]["comparacao"] and "Nitidez" in rea[0]["cap"]["comparacao"]["diferencas"], "diferença de condição registrada")
    await pg.click("#side [data-go=acomp]"); await pg.wait_for_timeout(1500)
    if not await pg.is_visible("#cmpcv"):
        for c in await pg.locator("[data-sel]").all(): await c.check(); await pg.wait_for_timeout(300)
    await pg.wait_for_timeout(1200)
    confere("Condições de captura diferentes" in await pg.inner_text("#trk"), "comparação entre sessões avisa condições diferentes")
    confere(all(hashlib.md5(open(v, "rb").read()).hexdigest() == hashes[k] for k, v in fotos.items()), "arquivos originais preservados")
    await ctx.close()
    # câmera negada: explica e oferece enviar foto do aparelho
    ctx = await nav.new_context(viewport={"width": 390, "height": 844})
    pg = await ctx.new_page(); pg.on("pageerror", lambda e: erros.append(str(e)))
    await pg.add_init_script("navigator.mediaDevices.getUserMedia=()=>Promise.reject(new DOMException('negado','NotAllowedError'))")
    await pg.goto(url + "?modo=comercial"); await pg.wait_for_timeout(400); await entrar(pg, url)
    await pg.click("#pCamera"); await pg.wait_for_timeout(1500)
    texto = await pg.inner_text("#msg")
    confere("acesso à câmera foi negado" in texto and await pg.is_visible("#camArq"), "câmera negada explica e oferece arquivo")
    await pg.screenshot(path=os.path.join(saida, "camera_negada.png"))
    async with pg.expect_file_chooser() as fc:
        await pg.click("#camArq")
    confere(fc is not None, "botão abre a escolha de foto do aparelho")
    confere(not erros, "sem erros de JavaScript na captura" + ("" if not erros else ": " + erros[0]))
    await ctx.close()

async def testar_retorno(nav, url, saida):
    """Banco simulado. O navegador do e-mail não compartilha a conta da aba original."""
    for modo, outro in [('comercial','pesquisa'), ('pesquisa','comercial')]:
        ctx = await nav.new_context(viewport={"width": 390, "height": 844}, has_touch=True)
        pg = await ctx.new_page()
        esperado = f"{url}?modo={modo}"
        await pg.goto(esperado + "&origem=teste#temporario")
        await pg.wait_for_selector("#lgE")
        if modo == 'comercial':
            confere("cadastrados no estudo" not in await pg.inner_text("#contaBody"), "entrada profissional")
            await pg.screenshot(path=os.path.join(saida, "entrada_cel.png"))
        await pg.fill("#lgE", "exemplo@example.org")
        await pg.tap("#lgRe")
        await pg.wait_for_function("window.__auth.some(a=>a[0]==='reset')")
        await pg.tap("#lgModo")
        await pg.fill("#lgE", "exemplo@example.org")
        await pg.fill("#lgS", SENHA)
        await pg.fill("#lgS2", SENHA)
        await pg.tap("#lgOk")
        await pg.wait_for_selector("#lgVolta")
        await pg.evaluate("document.fonts.ready.then(() => true)")
        links = await pg.evaluate("window.__auth.filter(a=>['signUp','reset'].includes(a[0])).map(a=>a[2].emailRedirectTo || a[2].redirectTo)")
        confere(links == [esperado, esperado], f"{modo} • cadastro e recuperação sem parâmetros extras")
        await ctx.close()
        for tipo, link in zip(['recovery','signup'], links):
            novo = await nav.new_context(viewport={"width": 1366, "height": 1000})
            volta = await novo.new_page()
            if tipo == 'recovery':
                await volta.goto(url + "?modo=" + outro)
                await volta.wait_for_load_state("networkidle")
                await volta.wait_for_selector("#lgE")
            await volta.goto(link + "#type=" + tipo)
            await volta.wait_for_selector("#lgE")
            await volta.evaluate("document.fonts.ready.then(() => true)")
            confere(await volta.get_attribute("body", "data-modo") == modo and volta.url == url,
                    f"{modo} • retorno {tipo} e limpeza do endereço")
            await volta.reload()
            await volta.wait_for_selector("#lgE")
            await volta.evaluate("document.fonts.ready.then(() => true)")
            confere(await volta.get_attribute("body","data-modo") == modo, f"{modo} • mantém modo após recarregar")
            if tipo == 'signup' and modo == 'comercial':
                await volta.screenshot(path=os.path.join(saida, "entrada_pc.png"))
            await novo.close()

async def testar_expressoes(nav, url, foto, saida):
    ctx = await nav.new_context(viewport={"width":1366,"height":1000})
    pg = await ctx.new_page()
    erros = []
    pg.on("pageerror",lambda e: erros.append(str(e)))
    await entrar(pg,url+"?modo=comercial")
    await pg.click("#navAna")
    etapas = ["repouso","elevacao","franzimento","sorriso","projecao"]
    for i,k in enumerate(etapas):
        if not i:
            await analisar(pg,foto)
            await pg.select_option("#expAtual",k)
        else:
            await pg.click(f'[data-exp="{k}"]')
            async with pg.expect_file_chooser() as fc:
                await pg.click("#expFile")
            await (await fc.value).set_files(foto)
            await pg.wait_for_function("k=>document.querySelector('#expAtual').value===k",arg=k)
        await pg.click("#rugOpen")
        await pg.wait_for_selector("#rugCanvas")
        confere("0 traçado" in await pg.inner_text("#rugTotals"), k+" começa sem traçados anteriores")
        b=await pg.locator("#rugCanvas").bounding_box()
        x,y=b["x"]+b["width"]/2,b["y"]+b["height"]/2
        await pg.mouse.move(x-30,y)
        await pg.mouse.down()
        await pg.mouse.move(x+30,y+i,steps=8)
        await pg.mouse.up()
        await pg.select_option("#rugSide","Direito")
        await pg.fill("#rugNote",k)
        await pg.locator("#rugNote").blur()
        await pg.click("#rugOk")
        await pg.click("#bSave")
        await pg.wait_for_selector("#svExp")
        confere(await pg.input_value("#svExp")==k, k+" identificada ao salvar")
        if not i: await pg.fill("#svNew","EXP13")
        await pg.wait_for_timeout(450)
        if await pg.is_visible("#svLimOk"): await pg.check("#svLimOk")
        await pg.click("#svOk")
        await pg.wait_for_selector("#expSeq")
        await pg.wait_for_function("n=>document.querySelectorAll('[data-exp]').length===5 && document.querySelector('#expSeq').innerText.includes(n+' de 5')",arg=i+1)
    await pg.reload()
    await entrar(pg,url+"?modo=comercial")
    await pg.wait_for_function("document.querySelector('#pCount').textContent==='5'")
    confere(await pg.inner_text("#pReturn")=="0","cinco expressões no dia sem reavaliação artificial")
    await pg.click("#side [data-go=acomp]")
    await pg.wait_for_selector("#expSeq")
    confere(await pg.locator("[data-sel]:checked").count()==0 and not await pg.is_visible("#trend") and not await pg.is_visible("#evo"),"sem seleção automática de poses diferentes")
    await pg.locator("[data-sel]").first.check()
    await pg.locator("[data-sel]").last.check()
    confere(await pg.is_visible("#cmpbox .warn") and not await pg.is_visible("#cmpcv") and not await pg.is_visible("#trend") and not await pg.is_visible("#evo"),"expressões distintas sem comparação ou gráfico conjunto")
    for k in etapas:
        await pg.click(f'[data-exp="{k}"]')
        await pg.click("#expOpen")
        await pg.wait_for_selector("#rugCanvas")
        await pg.select_option("#rugList","0")
        confere(await pg.input_value("#rugNote")==k and await pg.input_value("#rugSide")=="Direito",k+" mantém traçado e lado após reabertura")
        await pg.click("#rugCancel")
    for n,w,h in [("pc",1366,1000),("cel",390,844)]:
        await pg.set_viewport_size({"width":w,"height":h})
        await pg.wait_for_timeout(300)
        confere(await pg.locator("#expSeq").evaluate("el=>el.getBoundingClientRect().right<=innerWidth && el.scrollWidth<=el.clientWidth+1"),n+" • sequência cabe na tela")
        await pg.locator("#expSeq").evaluate("el=>el.scrollIntoView({block: \"center\", behavior: \"instant\"})")
        await pg.locator("#expSeq").screenshot(path=os.path.join(saida,"expressoes_"+n+".png"))
    confere(not erros,"sequência sem erros de JavaScript "+str(erros[:1]))
    await ctx.close()

GOOGLE_FALSO = """localStorage.setItem('mdp-gdrive-client','teste.apps.googleusercontent.com');
window.google={accounts:{oauth2:{
  initTokenClient:c=>({requestAccessToken:()=>setTimeout(()=>c.callback({access_token:'token-teste',expires_in:3600,scope:c.scope}),20)}),
  hasGrantedAllScopes:()=>true,revoke:(t,cb)=>cb&&cb()}}};"""

class DriveFalso:
    """Google Drive simulado (API v3) para o teste do backup: pastas, envio multipart, listagem, lixeira e download."""
    def __init__(self): self.arq = {}; self.n = 0; self.pedidos = 0
    def _q(self, q):
        import re
        out = []
        for i, f in self.arq.items():
            ok = True
            for nome in re.findall(r"name='([^']*)'", q): ok &= f["name"] == nome
            for pai in re.findall(r"'([^']*)' in parents", q): ok &= pai in f["parents"]
            for mt in re.findall(r"mimeType='([^']*)'", q): ok &= f["mimeType"] == mt
            for c in re.findall(r"name contains '([^']*)'", q): ok &= c in f["name"]
            if "trashed=false" in q: ok &= not f["trashed"]
            if ok: out.append({"id": i, "name": f["name"], "size": str(len(f["conteudo"])), "modifiedTime": "2026-12-16T12:00:00Z"})
        return sorted(out, key=lambda x: x["name"], reverse=True)
    async def rota(self, route):
        import json, re
        from urllib.parse import urlparse, parse_qs
        req = route.request; u = urlparse(req.url); qs = parse_qs(u.query); self.pedidos += 1
        if req.headers.get("authorization") != "Bearer token-teste":
            return await route.fulfill(status=401, body="{}")
        corpo = req.post_data_buffer or b""
        m = re.match(r"/(upload/)?drive/v3/files(?:/([^/?]+))?$", u.path)
        if not m: return await route.fulfill(status=404, body="{}")
        up, fid = m.group(1), m.group(2)
        resp = lambda d, st=200: route.fulfill(status=st, content_type="application/json", body=json.dumps(d))
        if up:
            b = req.headers["content-type"].split("boundary=")[1]
            partes = corpo.split(("--" + b).encode())
            meta = json.loads(partes[1].split(b"\r\n\r\n", 1)[1].strip() or b"{}")
            dados = partes[2].split(b"\r\n\r\n", 1)[1].rsplit(b"\r\n", 1)[0]
            if req.method == "POST":
                self.n += 1; fid = f"f{self.n}"
                self.arq[fid] = {"name": meta["name"], "parents": meta.get("parents", []), "mimeType": meta.get("mimeType", ""), "trashed": False, "conteudo": dados}
            else: self.arq[fid]["conteudo"] = dados
            return await resp({"id": fid})
        if req.method == "POST":
            meta = json.loads(corpo); self.n += 1; fid = f"f{self.n}"
            self.arq[fid] = {"name": meta["name"], "parents": meta.get("parents", []), "mimeType": meta.get("mimeType", ""), "trashed": False, "conteudo": b""}
            return await resp({"id": fid})
        if req.method == "PATCH":
            self.arq[fid].update(json.loads(corpo)); return await resp({"id": fid})
        if fid:
            f = self.arq.get(fid)
            if not f: return await resp({}, 404)
            if qs.get("alt") == ["media"]: return await route.fulfill(status=200, content_type="application/json", body=f["conteudo"])
            return await resp({"id": fid, "trashed": f["trashed"]})
        return await resp({"files": self._q(qs.get("q", [""])[0])})

async def preparar_google(ctx, drive):
    await ctx.add_init_script(GOOGLE_FALSO)
    await ctx.route("https://accounts.google.com/**", lambda r: r.fulfill(status=200, content_type="text/javascript", body=""))
    await ctx.route("https://www.googleapis.com/**", drive.rota)

async def testar_backup_drive(nav, url, foto, saida):
    """Backup no Google Drive (drive.file): sem rede antes de conectar, envio manual e após salvar,
    um arquivo por dia, restauração em outro aparelho e desconexão."""
    drive = DriveFalso(); erros = []
    ctx = await nav.new_context(viewport={"width": 390, "height": 844}); await preparar_google(ctx, drive)
    pg = await ctx.new_page(); pg.on("pageerror", lambda e: erros.append(str(e)))
    await pg.goto(url + "?modo=pesquisa"); await pg.wait_for_timeout(400); await entrar(pg, url)
    await pg.evaluate("localStorage.setItem('mdp-ia-auto','0')")
    await analisar(pg, foto)
    async def salvar(data, rot):
        await pg.click("#bSave"); await pg.wait_for_timeout(400)
        if await pg.is_visible("#svNew"): await pg.fill("#svNew", "BKP01")
        else: await pg.select_option("#svP", "BKP01")
        await pg.fill("#svD", data); await pg.fill("#svR", rot)
        if await pg.is_visible("#svLimOk"): await pg.check("#svLimOk")
        await pg.click("#svOk"); await pg.wait_for_timeout(1500)
    await salvar("2026-11-01", "Linha de base")
    confere(drive.pedidos == 0, "nenhum acesso ao Drive antes de conectar")
    await pg.click("#bConta"); await pg.wait_for_timeout(600)
    confere(await pg.is_visible("#gdBox"), "bloco do backup no Drive na conta")
    await pg.click("#gdAgora"); await pg.wait_for_timeout(1500)
    vivos = [f for f in drive.arq.values() if not f["trashed"]]
    pastas = [f for f in vivos if f["mimeType"] == "application/vnd.google-apps.folder"]
    backups = [f for f in vivos if f["name"].startswith("mapa-da-pele-backup-")]
    confere(len(pastas) == 1 and len(backups) == 1, "backup manual cria a pasta e um arquivo")
    confere("Último backup" in await pg.inner_text("#gdEstado"), "estado mostra o último backup")
    await pg.locator("#gdBox").screenshot(path=os.path.join(saida, "backup_drive.png"))
    await pg.click("[data-go=analise]") if await pg.is_visible("[data-go=analise]") else await pg.click("#side [data-go=analise]")
    await salvar("2026-12-01", "Reavaliação")
    confere("backup enviado" in await pg.inner_text("#status"), "envio automático depois de salvar")
    backups = [f for f in drive.arq.values() if f["name"].startswith("mapa-da-pele-backup-") and not f["trashed"]]
    import json as _j
    confere(len(backups) == 1 and len(_j.loads(backups[0]["conteudo"])["sessions"]) == 2, "mesmo dia atualiza o arquivo, com as 2 sessões")
    await ctx.close()
    # outro aparelho: navegador vazio, mesma conta do Google
    ctx = await nav.new_context(viewport={"width": 1366, "height": 900}); await preparar_google(ctx, drive)
    pg = await ctx.new_page(); pg.on("pageerror", lambda e: erros.append(str(e)))
    await pg.goto(url + "?modo=pesquisa"); await pg.wait_for_timeout(400); await entrar(pg, url)
    await pg.click("#bConta"); await pg.wait_for_timeout(600)
    await pg.click("#gdRest"); await pg.wait_for_timeout(1200)
    confere(await pg.locator("#gdLista [data-gd]").count() == 1, "lista os backups do Drive")
    await pg.click("#gdLista [data-gd]"); await pg.wait_for_timeout(2000)
    confere("Backup restaurado: 2 sessões" in await pg.inner_text("#gdEstado"), "restaura as 2 sessões em outro aparelho")
    await pg.click("#gdSair"); await pg.wait_for_timeout(500)
    confere("Não conectado" in await pg.inner_text("#gdEstado"), "desconectar volta ao estado inicial")
    confere(not erros, "sem erros de JavaScript no backup do Drive" + ("" if not erros else ": " + erros[0]))

async def testar_evolucao(nav, url, foto, saida):
    """PRO 1.4: série conhecida com lacuna, base zero, versão e correção de cor diferentes e procedimentos na ficha."""
    erros = []
    ctx = await nav.new_context(viewport={"width": 1366, "height": 1000})
    pg = await ctx.new_page(); pg.on("pageerror", lambda e: erros.append(str(e)))
    await entrar(pg, url + "?modo=comercial")
    await pg.click("#side [data-go=analise]")
    st = await analisar(pg, foto); confere("pronta" in st, f"evolução: análise base ({st})")
    await pg.click("#bSave"); await pg.wait_for_timeout(400)
    if await pg.is_visible("#svNew"): await pg.fill("#svNew", "EVO01")
    await pg.fill("#svD", "2026-01-10"); await pg.fill("#svR", "Linha de base")
    if await pg.is_visible("#svLimOk"): await pg.check("#svLimOk")
    await pg.click("#svOk"); await pg.wait_for_timeout(1500)
    # série com valores conhecidos (mesma foto, números controlados)
    await pg.evaluate("""async()=>{const n=(await indexedDB.databases()).map(d=>d.name).find(x=>x.startsWith('mapa-da-pele-pro-'));
      const d=await new Promise(r=>{const q=indexedDB.open(n);q.onsuccess=()=>r(q.result)});
      const st=m=>d.transaction('sessions',m).objectStore('sessions');
      const all=await new Promise(r=>{const q=st('readonly').getAll();q.onsuccess=()=>r(q.result)});
      const b=all.find(s=>s.code==='EVO01');
      const z1=(s,v)=>{s.zones=s.zones.filter(z=>z.i!==1);if(v!=null)s.zones.push({...b.zones.find(z=>z.i===1)||{i:1,n:500,acne:0,spots:0,scars:0},i:1,wr:v})};
      const mk=(id,data,wr,testa,acne,extra)=>{const s={...structuredClone({...b,img:null,mk:null,wrMask:null}),img:b.img,mk:b.mk,wrMask:b.wrMask,id,data,criadoEm:data+'T10:00:00Z',G:{...b.G,wr},counts:{...b.counts,acne},...extra};z1(s,testa);return s};
      const ss=[mk('evo1','2026-01-10',40,30,0,{}),mk('evo2','2026-02-10',35,null,2,{}),mk('evo3','2026-03-10',30,24,3,{versao:'0.7.0'}),mk('evo4','2026-04-10',28,21,4,{calibracao:'teste-outra'})];
      await new Promise(r=>{const t=d.transaction('sessions','readwrite'),o=t.objectStore('sessions');o.delete(b.id);ss.forEach(s=>o.put(s));t.oncomplete=r});d.close();
      localStorage.setItem('mdp-mdc-'+b.versao+':u1',JSON.stringify({wr:5,red:5,pg:5,tex:5,sh:5,pares:30}));
      __T.mdp_participantes.push({id:'pe1',codigo:'EVO01',profissional_id:'u1',situacao:'ativo'});
      __T.mdp_procedimentos.push({id:'pr1',participante_id:'pe1',tipo:'toxina_botulinica',data:'2026-02-20',data_aproximada:false,regioes:['testa']},
        {id:'pr2',participante_id:'pe1',tipo:'peeling_quimico',data:'2026-03-15',data_aproximada:true,regioes:['malar']},{id:'pr3',participante_id:'pe1',tipo:'outro',data:null,data_aproximada:false,regioes:[]})}""")
    await pg.click("#side [data-go=acomp]"); await pg.wait_for_timeout(800)
    await pg.click('#plist [data-c="EVO01"]'); await pg.wait_for_selector("#evoTab tbody tr")
    await pg.wait_for_function("document.querySelectorAll('#evoFotos canvas').length===4")
    linha = lambda nome: pg.locator(f'#evoTab tr[data-linha="{nome}"] td').all_inner_texts()
    r = await linha("Linhas e rugas")
    confere(r[1].startswith("40") and r[2].startswith("28") and r[3] == "−12" and r[4] == "−30%", f"par conhecido no rosto inteiro: {r}")
    av = await pg.inner_text("#evoAv")
    confere("Acima do erro de medida" in r[6] and "correção de cor diferente" in av, f"MDC validado aplicado e diferença de cor sinalizada: {r[6]} | {av}")
    a = await linha("Pontos de acne (n)")
    confere(a[1].startswith("0") and "base zero" in a[4] and "%" not in a[4], f"base zero sem percentual: {a}")
    leg = await pg.inner_text("#evoLeg")
    confere("Toxina botulínica" in leg and "Peeling químico" in leg and "data aproximada" in leg and "Outro" not in leg, f"procedimentos com data no gráfico: {leg}")
    confere("Ponto vazado" in leg, "sessão com versão diferente marcada no gráfico")
    confere(await pg.locator("#evoG line[stroke-dasharray]").count() == 2, "duas marcas de procedimento")
    fotos = await pg.inner_text("#evoFotos")
    confere("após 1 procedimento" in fotos, "foto indica procedimento antes dela")
    await pg.select_option("#evoMet", "wr")
    t = await linha("Testa")
    confere(t[1].startswith("30") and t[2].startswith("21") and t[3] == "−9" and "3 de 4" in t[5] and "lacunas" in t[5], f"lacuna na região conta só sessões com dado: {t}")
    confere("erro de medida" not in t[6], "MDC não aplicado a região não validada")
    await pg.select_option("#evoReg", "1")
    confere("sem dado" in await pg.inner_html("#evoG"), "lacuna marcada no gráfico")
    leg = await pg.inner_text("#evoLeg")
    confere("Toxina botulínica" in leg and "Peeling" not in leg, "procedimentos filtrados pela região")
    txt = (await pg.inner_text("#evo")).lower()
    confere(not any(p in txt for p in ["graças", "causou", "efeito do procedimento", "resultado do tratamento", "melhorou", "piorou"]), "sem atribuição causal")
    confere("contexto" in txt and "outras causas" in txt, "datas de procedimento descritas como contexto")
    await pg.locator("#evo").screenshot(path=os.path.join(saida, "evolucao_pc.png"))
    # duas fotos escolhidas pela linha do tempo
    await pg.click('[data-evofoto="evo2"]'); await pg.wait_for_timeout(600)
    await pg.wait_for_selector("#evoFotos")
    sel = await pg.eval_on_selector_all('#evoFotos [aria-pressed="true"]', "l=>l.map(b=>b.dataset.evofoto)")
    confere(len(sel) == 2 and "evo2" in sel, f"foto da linha do tempo entra na comparação: {sel}")
    confere(await pg.is_visible("#cmpcv"), "comparação com controle deslizante abaixo")
    await pg.click("#evoApr"); await pg.wait_for_selector("#evStage[open]")
    ap = await pg.inner_text("#evStage")
    confere("EVO01" not in ap and "Evolução" in ap and "não são um diagnóstico" in ap.lower(), "apresentação ao paciente sem código")
    await pg.locator("#evSplit").fill("20")
    await pg.screenshot(path=os.path.join(saida, "evolucao_apresentacao_pc.png"))
    await pg.click("#evExit"); confere(not await pg.is_visible("#evStage"), "sair da apresentação")
    await pg.click("#cmpPdf"); await baixar_pdf(pg, saida, "evolucao_14")
    for nome, w, h in [("cel", 390, 844)]:
        await pg.set_viewport_size({"width": w, "height": h}); await pg.wait_for_timeout(400)
        confere(await pg.locator("#evo").evaluate("el=>el.getBoundingClientRect().right<=innerWidth+1 && el.scrollWidth<=el.clientWidth+1"), f"{nome} • painel de evolução cabe na tela")
        await pg.locator("#evo").screenshot(path=os.path.join(saida, f"evolucao_{nome}.png"))
        await pg.click("#evoApr"); await pg.wait_for_selector("#evStage[open]")
        confere(await pg.locator("#evStage").evaluate("el=>el.scrollWidth<=el.clientWidth+1"), f"{nome} • apresentação cabe na tela")
        await pg.screenshot(path=os.path.join(saida, f"evolucao_apresentacao_{nome}.png"))
        await pg.click("#evExit")
    # modo pesquisa: mesmo painel, sem apresentação ao paciente
    await pg.set_viewport_size({"width": 1366, "height": 1000})
    await pg.goto(url + "?modo=pesquisa"); await pg.wait_for_timeout(600); await entrar(pg, url)
    await pg.click("#side [data-go=acomp]"); await pg.wait_for_timeout(800)
    await pg.click('#plist [data-c="EVO01"]'); await pg.wait_for_selector("#evoTab tbody tr")
    confere(await pg.is_visible("#evo") and not await pg.is_visible("#evoApr"), "pesquisa: painel sem botão de apresentação")
    confere(not erros, "evolução sem erros de JavaScript " + str(erros[:2]))
    await ctx.close()

async def main(a):
    os.makedirs(a.saida, exist_ok=True)
    pasta = montar_pasta(); srv, url = servir(pasta)
    erros = []
    async with async_playwright() as p:
        nav = await p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"])
        await testar_retorno(nav, url, a.saida)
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
                        await testar_face3d(pg,a.saida)
                        await testar_pelos(pg, a.saida)
                        await pg.click("#bPdf"); await baixar_pdf(pg, a.saida, "avaliacao")
                        for data, rot in [("2026-01-01", "Linha de base"), ("2026-02-01", "Reavaliação")]:
                            await pg.click("#side [data-go=analise]"); await pg.click("#bSave"); await pg.wait_for_timeout(300)
                            if await pg.is_visible("#svNew"):
                                await pg.fill("#svNew", "T001")
                            if rot=='Reavaliação':
                                confere(await pg.input_value('#svP')=='T001' and await pg.is_disabled('#svP'),'foto vinculada ao código salvo')
                                await pg.fill('#jNext','2030-01-01')
                                await pg.fill('#jProc','Teste local')
                            await pg.fill("#svD", data); await pg.fill("#svR", rot)
                            if await pg.is_visible("#svLimOk"): await pg.check("#svLimOk")  # foto de teste com problemas de captura
                            await pg.click("#svOk"); await pg.wait_for_selector("#expSeq", timeout=30000)
                        await pg.click("#side [data-go=acomp]"); await pg.wait_for_timeout(1500)
                        confere(await pg.is_visible("#cmpcv"), "comparação aparece com duas sessões")
                        await pg.locator("#cmpbox").screenshot(path=os.path.join(a.saida, "comparacao.png"))
                        await pg.locator("[data-face3d]").first.click()
                        await pg.wait_for_selector("#d3[open]")
                        confere(await pg.inner_text("#dCount")=="2 marcações","sessão 3D após recálculo de pelos")
                        await pg.click("#dRemove")
                        await pg.click("#dOK")
                        await pg.wait_for_selector("#d3",state="hidden")
                        await pg.locator("[data-face3d]").last.click()
                        await pg.wait_for_selector("#d3[open]")
                        confere(await pg.inner_text("#dCount")=="2 marcações","segunda sessão independente")
                        await pg.click("#dClose")
                        await pg.locator("[data-face3d]").first.click()
                        await pg.wait_for_selector("#d3[open]")
                        confere(await pg.inner_text("#dCount")=="1 marcação","revisão 3D salva na primeira sessão")
                        await pg.click("#dClose")
                        await pg.locator("[data-rugas]").first.click()
                        confere("1 traçado" in await pg.inner_text("#rugTotals"), "reabertura da sessão com traçado")
                        await pg.select_option("#rugLayer","pelos")
                        confere(await pg.input_value("#rugLayer")=="pelos" and not await pg.is_disabled("#hSaved"), "camada de pelos reaberta na sessão")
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
        await testar_legado(nav, url)
        if a.foto: await testar_captura(nav, url, a.foto, a.saida)
        if a.foto: await testar_backup_drive(nav, url, a.foto, a.saida)
        if a.foto: await testar_expressoes(nav, url, a.foto, a.saida)
        if a.foto: await testar_evolucao(nav, url, a.foto, a.saida)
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
