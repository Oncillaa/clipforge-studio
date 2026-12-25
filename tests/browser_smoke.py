"""Optional acceptance tests. Install Python Playwright, then `playwright install chromium`.
Run: python tests/browser_smoke.py [--screenshots]
Set CHROMIUM_PATH to an installed Chromium binary to use it instead.
No external URL, network dependency, or media file is used by these scenarios.
"""
import argparse
from contextlib import contextmanager
import re
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import tempfile
import threading
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
APP = "/apps/clipforge-studio/"
TYPES = {".mjs": "text/javascript", ".js":"text/javascript", ".html":"text/html", ".css":"text/css", ".svg":"image/svg+xml"}
# Explicitly mount this project below a subpath, as on shared Pages sites.
class Static(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        if not path.startswith(APP): return self.send_error(404)
        item = path[len(APP):] or "index.html"
        target = (ROOT / item).resolve()
        if ROOT not in target.parents or not target.is_file() or target.suffix not in TYPES:
            return self.send_error(404)
        data = target.read_bytes()
        self.send_response(200); self.send_header("Content-Type", TYPES[target.suffix] + "; charset=utf-8"); self.send_header("Content-Length", str(len(data))); self.end_headers(); self.wfile.write(data)
    def log_message(self, *_): pass

@contextmanager
def served():
    server = ThreadingHTTPServer(("127.0.0.1",0), Static)
    thr = threading.Thread(target=server.serve_forever, daemon=True); thr.start()
    try: yield f"http://127.0.0.1:{server.server_port}" + APP
    finally: server.shutdown(); server.server_close(); thr.join(timeout=3)

TWO = """1
00:00:00,000 --> 00:00:03,000
Фонарь горит над станцией.

2
00:00:03,500 --> 00:00:05,000
До утра.
"""
def put_file(pg, text, name="test.srt"):
    pg.locator("#subtitle-file").set_input_files({"name":name,"mimeType":"text/plain","buffer":text.encode("utf-8")})
def wait_rows(pg,n):
    expect(pg.locator(".cue-row")).to_have_count(n)
def seek(pg,ms):
    pg.locator("#seek").fill(str(ms)); pg.locator("#seek").dispatch_event("input")
def download(pg,ext):
    pg.locator("#export").click()
    with pg.expect_download() as e: pg.get_by_role("button",name=("Скачать ."+ext.upper()),exact=True).click()
    d=e.value; assert d.suggested_filename.endswith("."+ext)
    return Path(d.path()).read_text(encoding="utf-8")
def flow(pg,url,mobile,shots):
    errors=[]; extern=[]
    pg.on("pageerror", lambda e: errors.append(str(e)))
    origin=urlsplit(url)
    pg.on("request", lambda r: extern.append(r.url) if urlsplit(r.url).netloc and urlsplit(r.url).netloc!=origin.netloc else None)
    pg.goto(url); wait_rows(pg,6)
    assert pg.locator("#caption").inner_text()=="В кабине осталась синяя лампа."
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert pg.locator("#text").input_value()=="В кабине осталась синяя лампа."
    if shots: pg.screenshot(path=str(ROOT/"docs"/("mobile.png" if mobile else "desktop.png")),full_page=True)

    # Real help and playback through the entry point; no external media.
    pg.get_by_role("button",name="Справка",exact=True).click(); assert pg.locator("dialog").is_visible()
    pg.keyboard.press("Escape"); assert not pg.locator("dialog").is_visible()
    pg.locator("#play").click(); pg.wait_for_function("document.querySelector('#play').getAttribute('aria-label')==='Пауза'"); pg.wait_for_timeout(160)
    pg.locator("#play").click(); assert int(pg.locator("#seek").input_value())>4700
    pg.locator("#next").click(); assert pg.locator("#cue-index").inner_text()=="CUE 03"

    # File picker can be opened from toolbar; import preserves literal user strings.
    with pg.expect_file_chooser() as picker: pg.locator("#import").click()
    picker.value.set_files({"name":"test.srt","mimeType":"text/plain","buffer":TWO.encode("utf-8")})
    wait_rows(pg,2); assert pg.locator("#project-name").inner_text()=="test.srt"
    pg.locator("#text").fill("Лампа <test> & стекло"); pg.locator("#apply").click(); assert pg.locator("#caption").inner_text()=="Лампа <test> & стекло"; assert pg.locator("#caption test").count()==0
    pg.locator("#end").fill("00:00:00.000"); pg.locator("#apply").click(); assert pg.locator("#issue").is_visible()
    pg.locator("#end").fill("00:00:04.000"); pg.locator("#apply").click()
    assert "Пересечение" in pg.locator("#issue").inner_text(); assert "Проверить" in pg.locator("#summary").inner_text()
    pg.locator("#undo").click(); assert "00:00:03.000"==pg.locator("#end").input_value()

    seek(pg,1300); pg.locator("#split").click(); wait_rows(pg,3)
    pg.locator(".cue-row").nth(0).click(); pg.locator("#merge").click(); wait_rows(pg,2)
    assert "Лампа" in pg.locator("#text").input_value() and "\n" in pg.locator("#text").input_value()
    pg.locator("#shift").click(); pg.locator("#offset").fill("-1"); pg.get_by_role("button",name="Сдвинуть",exact=True).click()
    assert pg.locator(".modal-error").inner_text(); pg.locator("#offset").fill("500"); pg.get_by_role("button",name="Сдвинуть",exact=True).click()
    assert pg.locator("#start").input_value()=="00:00:00.500"
    pg.locator("#add").click(); wait_rows(pg,3); pg.locator("#del").click(); wait_rows(pg,2); pg.locator("#undo").click(); wait_rows(pg,3)
    pg.locator("#undo").click(); wait_rows(pg,2)
    pg.locator("#redo").click(); wait_rows(pg,3); pg.locator("#undo").click();wait_rows(pg,2)
    pg.locator("#find").fill("ЛАМПА");wait_rows(pg,1);pg.locator("#find").fill("не бывает");wait_rows(pg,0)
    pg.locator("#find").fill("");wait_rows(pg,2);pg.locator("#warn-filter").click();wait_rows(pg,0);pg.locator("#warn-filter").click();wait_rows(pg,2)
    srt=download(pg,"srt"); assert "00:00:00,500 --> 00:00:03,500" in srt and "<test>" in srt
    vtt=download(pg,"vtt"); assert vtt.startswith("WEBVTT") and "&lt;test&gt;" in vtt and "&amp;" in vtt
    put_file(pg,vtt,"again.vtt"); pg.wait_for_function("document.querySelector('#project-name').textContent==='again.vtt'")
    assert "<test>" in pg.locator("#text").input_value()
    put_file(pg,"WEBVTT\n\n00:00.000 --> 00:01.000 align:middle\nx","bad.vtt")
    pg.wait_for_function("document.querySelector('dialog').open"); assert pg.locator("#modal-title").inner_text()=="Файл не импортирован"
    pg.get_by_role("button",name="Понятно").click(); assert pg.locator("#project-name").inner_text()=="again.vtt"
    pg.locator("#media-file").set_input_files({"name":"not-a-movie.txt","mimeType":"text/plain","buffer":b"plain text"})
    pg.wait_for_function("document.querySelector('dialog').open"); assert pg.locator("#modal-title").inner_text()=="Неизвестный контейнер"
    pg.get_by_role("button",name="Понятно").click()
    assert not errors,errors; assert not extern,extern
    assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert pg.evaluate("localStorage.length + sessionStorage.length") == 0
    print(("mobile" if mobile else "desktop")+": demo / entry buttons / play / navigation / file import / edit / validation / split / merge / shift / undo / SRT and VTT download / re-import / malformed input / unsupported media / layout / storage / same-origin OK")

def english_flow(pg,url):
    pg.goto(url+"?lang=en"); wait_rows(pg,6)
    assert pg.locator("html").get_attribute("lang")=="en"
    assert pg.get_by_role("heading",name="Subtitle desk.").count()==1
    assert pg.get_by_role("button",name="Export",exact=True).is_visible()
    assert "blue light" in pg.locator("#text").input_value()
    # User edits are not translated or lost when switching interface language.
    dirty="Экспорт: тест <x>"
    pg.locator("#text").fill(dirty);pg.locator("#lang").click();assert pg.locator("#text").input_value()==dirty
    pg.locator("#lang").click();assert pg.locator("#text").input_value()==dirty
    pg.locator("#apply").click();assert pg.locator("#caption").inner_text()==dirty
    pg.get_by_role("button",name="Help",exact=True).click()
    assert pg.locator("#modal-title").inner_text()=="Using the subtitle desk"
    assert not __import__("re").search("[А-Яа-яЁё]",pg.locator("#modal-body").inner_text())
    pg.get_by_role("button",name="Got it").click()
    put_file(pg,"WEBVTT\n\n00:00.000 --> 00:01.000 align:middle\nx","bad.vtt")
    pg.wait_for_function("document.querySelector('dialog').open")
    assert pg.locator("#modal-title").inner_text()=="Import failed"
    assert "Block 1: check the timecodes" in pg.locator("#modal-body").inner_text()
    assert "current track is unchanged" in pg.locator("#modal-body").inner_text()
    pg.get_by_role("button",name="Got it").click()
    pg.locator("#export").click();assert pg.get_by_role("button",name="Download .VTT",exact=True).is_visible()
    print("English: localized interface / shortcuts / parser errors / language toggle preserving draft and user text OK")

def offline_flow(ctx,url):
    pg=ctx.new_page();pg.goto(url);wait_rows(pg,6)
    assert pg.evaluate("caches.keys()")==[]
    pg.locator("#help").click();pg.locator("#enable-offline").click()
    expect(pg.locator("#enable-offline")).to_have_text(re.compile("доступно без сети"), timeout=20000)
    deadline=time.monotonic()+10
    while not pg.evaluate("Boolean(navigator.serviceWorker.controller)"):
        assert time.monotonic()<deadline, "Offline registration did not take control"
        time.sleep(.05)
    keys=pg.evaluate("async()=>{const l=await caches.keys();return (await Promise.all(l.map(async n=>(await (await caches.open(n)).keys()).map(q=>new URL(q.url).pathname)))).flat()}")
    expected={"index.html","style.css","src/app.mjs","src/core.mjs","src/i18n.mjs","assets/favicon.svg","assets/icons.svg","assets/night-shift.svg"}
    assert set(keys)=={APP+f for f in expected},keys
    ctx.set_offline(True)
    try:
        pg.goto(url+"?lang=en");wait_rows(pg,6);assert pg.locator("html").get_attribute("lang")=="en"
        pg.locator("#text").fill("Private marker 128");pg.locator("#apply").click();assert "Private marker" in pg.locator("#caption").inner_text()
        assert pg.evaluate("""async()=>{for(const n of await caches.keys()){const cache=await caches.open(n);for(const q of await cache.keys()){if((await (await cache.match(q)).text()).includes('Private marker 128'))return false}}return true}""")
    finally:ctx.set_offline(False)
    print("Explicit offline opt-in / exact static allowlist / offline nested-route reload / edit without private data in cache OK")

# Header labels are different widths in Russian and English. Exercise both
# sides of the compact breakpoint rather than testing only a 390px screenshot.
HEADER_WIDTHS = (320, 340, 360, 361, 375, 379, 380, 381, 385, 386, 390, 400, 413, 414, 415,
                 425, 450, 500, 670, 671, 768, 1440)
HEADER_GEOMETRY = """() => {
    const head = document.querySelector('.head');
    const actions = document.querySelector('.head-actions');
    const brand = document.querySelector('.brand');
    const css = getComputedStyle(head);
    const rect = head.getBoundingClientRect();
    const box = el => {
        const r = el.getBoundingClientRect();
        return {left:r.left, right:r.right, top:r.top, bottom:r.bottom,
                width:r.width, height:r.height};
    };
    const limits = {left:rect.left + parseFloat(css.paddingLeft),
                    right:rect.right - parseFloat(css.paddingRight)};
    const btns = [...actions.querySelectorAll('button')].map(btn => {
        const r = box(btn);
        const hit = document.elementFromPoint((r.left+r.right)/2,
                                              (r.top+r.bottom)/2);
        return {...r, id:btn.id, hittable:hit instanceof Node && btn.contains(hit),
                label:btn.getAttribute('aria-label') || btn.textContent.trim()};
    });
    return {window:innerWidth, client:document.documentElement.clientWidth,
            scroll:document.documentElement.scrollWidth,
            visual:visualViewport.width, limits, head:box(head),
            brand:box(brand), actions:box(actions), btns,
            lang:document.documentElement.lang};
}"""

def responsive_header(browser, url):
    failures=[]
    count=0
    for lang in ('ru','en'):
        for width in HEADER_WIDTHS:
            ctx=browser.new_context(viewport={"width":width,"height":920},
                device_scale_factor=1,locale="ru-RU" if lang=="ru" else "en-US",
                is_mobile=width<=670,has_touch=width<=670)
            try:
                pg=ctx.new_page()
                errors=[]; extern=[]
                origin=urlsplit(url)
                pg.on("pageerror",lambda e: errors.append(str(e)))
                pg.on("request",lambda r: extern.append(r.url) if
                    urlsplit(r.url).netloc and urlsplit(r.url).netloc!=origin.netloc
                    else None)
                pg.goto(url+"?lang="+lang); wait_rows(pg,6)
                pg.evaluate("document.fonts.ready")
                g=pg.evaluate(HEADER_GEOMETRY)
                eps=0.75
                problems=[]
                if g["lang"]!=lang: problems.append("language mismatch")
                if g["client"]!=width or g["scroll"]>width or g["window"]>width or g["visual"]>width+eps:
                    problems.append("horizontal page overflow")
                if g["brand"]["left"]<g["limits"]["left"]-eps or g["actions"]["right"]>g["limits"]["right"]+eps:
                    problems.append("toolbar exceeds shell padding")
                if g["brand"]["right"]>g["actions"]["left"]+eps:
                    problems.append("brand/action overlap")
                if [b["id"] for b in g["btns"]] != ["lang","help","import","export"]:
                    problems.append("missing or reordered toolbar buttons")
                prev=None
                for b in g["btns"]:
                    if b["left"]<g["limits"]["left"]-eps or b["right"]>g["limits"]["right"]+eps or b["top"]<g["head"]["top"]-eps or b["bottom"]>g["head"]["bottom"]+eps:
                        problems.append("button outside toolbar:"+b["id"])
                    if b["width"]<20 or b["height"]<20 or not b["hittable"] or not b["label"]:
                        problems.append("button not usable:"+b["id"])
                    if prev is not None and b["left"]<prev["right"]-eps:
                        problems.append("button overlap:"+prev["id"]+"/"+b["id"])
                    prev=b
                if errors or extern: problems.append("runtime errors or external requests")
                label=f"{lang.upper()} {width}px"
                right=g["actions"]["right"]; limit=g["limits"]["right"]
                print(f"{label}: scroll={g['scroll']} action right={right:.1f} (limit={limit:.1f}) "+("FAIL "+", ".join(problems) if problems else "OK"))
                if problems: failures.append(label+": "+", ".join(problems))
                count+=1
            finally: ctx.close()
    assert not failures, "; ".join(failures)
    print(f"{count}/{count} localized header geometry checks passed")

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--screenshots",action="store_true");parser.add_argument("--header-only",action="store_true");args=parser.parse_args()
    with served() as url, sync_playwright() as p:
        launch={"args":["--disable-dev-shm-usage"]};binary=os.environ.get("CHROMIUM_PATH")
        if binary:launch["executable_path"]=binary
        browser=p.chromium.launch(**launch)
        try:
            responsive_header(browser,url)
            if args.header_only: return
            for name,w,h in [("desktop",1440,1000),("mobile",390,844)]:
                ctx=browser.new_context(viewport={"width":w,"height":h},device_scale_factor=1,locale="ru-RU",is_mobile=name=="mobile",has_touch=name=="mobile",accept_downloads=True)
                try:
                    flow(ctx.new_page(),url,name=="mobile",args.screenshots)
                    english_flow(ctx.new_page(),url)
                    offline_flow(ctx,url)
                finally:ctx.close()
        finally:browser.close()
if __name__=="__main__":main()
