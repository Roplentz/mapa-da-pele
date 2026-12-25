"""Teste isolado do piloto fictício: não altera a versão de pesquisa."""
from pathlib import Path
import subprocess
import sys
import tempfile
import os
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
def main():
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "documental"
        subprocess.run([sys.executable, str(ROOT/"tools/build_documental.py"), "--output", str(output)], check=True)
        assert [x.name for x in output.iterdir()] == ["index.html"]
        with sync_playwright() as p:
            executable = os.environ.get("CHROMIUM_EXECUTABLE")
            profiles = [("chromium-390", "chromium", {"viewport":{"width":390,"height":844}}),
                        ("chromium-desktop", "chromium", {"viewport":{"width":1366,"height":1000}})]
            if os.environ.get("MULTI_BROWSER") == "1":
                profiles += [("android-pixel7", "chromium", p.devices["Pixel 7"]),
                             ("ios-iphone13", "webkit", p.devices["iPhone 13"])]
            for label, engine, options in profiles:
                browser_type = getattr(p, engine)
                browser = browser_type.launch(headless=True, **({"executable_path": executable} if executable and engine=="chromium" else {}))
                context = browser.new_context(**options)
                page = context.new_page()
                errors=[]; network=[]
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("request", lambda request: network.append(request.url) if request.url.startswith(("http:","https:")) else None)
                page.goto((output/"index.html").as_uri())
                assert page.get_by_role("heading", name="Acompanhamento visual").is_visible()
                assert page.locator("#start").is_disabled()
                assert page.locator("#prepare").is_hidden()
                for check in page.locator("#checklist input").all(): check.check()
                page.locator("#start").click()
                assert page.locator("#mark").is_visible()
                page.get_by_role("button", name="Testa", exact=True).click()
                assert "Testa" in page.locator("#marklist").inner_text()
                page.get_by_role("button",name="Retorno", exact=True).click()
                assert "Nenhuma" in page.locator("#marklist").inner_text()
                page.get_by_role("button",name="Queixo",exact=True).click()
                page.get_by_role("button",name="Desfazer",exact=True).click()
                assert "Nenhuma" in page.locator("#marklist").inner_text()
                page.get_by_role("button",name="Bochecha E",exact=True).click()
                canvas = page.locator("#markcanvas")
                if options.get("has_touch"):
                    canvas.tap(position={"x":100,"y":150})
                else:
                    canvas.click(position={"x":100,"y":150})
                page.locator("#note").fill("<img src=x onerror=alert(1)> Registro fictício")
                page.locator("#prepare").click()
                assert "Testa" in page.locator("#reportMarks0").inner_text()
                assert "Bochecha E" in page.locator("#reportMarks1").inner_text()
                assert "Ponto livre" in page.locator("#reportMarks1").inner_text()
                assert "Registro fictício" in page.locator("#reportNote").inner_text()
                assert page.locator("#reportNote img").count()==0
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                # Sem persistência ou rede. A impressão exige ação explícita.
                page.evaluate("window.print = () => {window.__printCalled = true}")
                page.locator("#print").click()
                assert page.evaluate("window.__printCalled === true")
                dest=os.environ.get("EVIDENCE_DIR")
                if dest:
                    Path(dest).mkdir(parents=True,exist_ok=True)
                    page.screenshot(path=str(Path(dest)/f"documental-{label}.png"),full_page=True)
                    if engine == "chromium":
                        page.pdf(path=str(Path(dest)/f"documental-{label}.pdf"),format="A4",print_background=True)
                assert page.locator("#report").is_visible()
                page.locator("#edit").click()
                page.locator("#clear").click()
                assert "Nenhuma" in page.locator("#marklist").inner_text()
                page.locator("#prepare").click()
                page.locator("#reset").click()
                assert page.locator("#start").is_disabled()
                assert page.locator("[data-step=mark]").is_disabled()
                assert page.locator("#note").input_value()==""
                page.reload()
                assert page.locator("#start").is_disabled()
                assert not errors,errors
                assert not network,network
                context.close()
                browser.close()
                print(f"OK {label}: fluxo, isolamento, acionamento da impressão, reset, zero rede e erros. PDF em Chromium; WebKit sem exportação headless.")
if __name__=="__main__": main()
