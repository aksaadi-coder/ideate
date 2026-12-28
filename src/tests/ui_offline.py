"""The website works with no internet after one visit, and a new release still arrives (0.9.57).
 1. One visit keeps every file. With the server gone Ideate opens, has its font, keeps its project, draws, joins blocks,
    brings in a PDF and writes a Rhino file.
 2. A release: opens by itself when nothing has been touched, otherwise says so and waits; only changed files are fetched; projects stay.
 3. A release that is half out, or a first visit cut short, never leaves a mixed or broken copy, and is finished later.
 4. The repo root is a whole release (index.html, sw.js and every file it lists belong together).
Needs pip install pymupdf rhino3dm. Pictures: OUT (default /tmp/off)/*.png."""
import asyncio, hashlib, http.server, json, os, re, shutil, sys, threading
import pymupdf as fitz, rhino3dm
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); ROOT = os.path.join(HERE, '..', '..')
PORT = int(os.environ.get('PORT') or 8960); OUT = os.environ.get('OUT') or '/tmp/off'; WWW = OUT + '/www'; URL = f'http://localhost:{PORT}/ideate/'
MARK = '/* ---------- Start ---------- */'; VER = re.compile(r'0\.\d+\.\d+ web'); fails = []
files = lambda d: json.loads(re.search(r'const FILES = (\{.*?\});', open(d + '/sw.js').read(), re.S)[1])
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]
def check(name, ok, got=''):
    print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)

class Web:   # the site as GitHub Pages serves it; it can be switched off, or lose single files
    def __init__(self): self.srv = None; self.log = []; self.broken = set()
    def up(self):
        web = self
        class H(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **k): super().__init__(*a, directory=WWW, **k)
            def log_message(self, *a): pass
            def do_GET(self):
                f = self.path.split('?')[0].replace('/ideate/', '', 1) or 'index.html'; web.log.append(f)
                if f in web.broken: return self.send_error(503)
                self.path = '/' + f; super().do_GET()
        self.srv = http.server.ThreadingHTTPServer(('localhost', PORT), H); threading.Thread(target=self.srv.serve_forever, daemon=True).start()
    def down(self): self.srv.shutdown(); self.srv.server_close(); self.srv = None
def release(v, sw=True):
    """The built site with version v in it, and a way in for the test."""
    os.makedirs(WWW, exist_ok=True); fs = files(SITE)
    for f in list(fs) + ['sw.js']: shutil.copy(f'{SITE}/{f}', WWW)
    s = open(SITE + '/index.html').read(); assert s.count(MARK) == 1; s = VER.sub(v + ' web', s).replace(MARK, 'window.__in = s => eval(s);\n' + MARK)
    open(WWW + '/index.html', 'w').write(s)
    if sw: t = open(WWW + '/sw.js').read(); open(WWW + '/sw.js', 'w').write(t.replace(fs['index.html'], sha(WWW + '/index.html')))

async def main():
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT); web = Web(); fs = files(SITE)
    check('every file listed is there, with the right hash', all(sha(f'{SITE}/{f}') == h for f, h in fs.items()))
    if '--release' in sys.argv:
        r = files(ROOT); check('the repo root is this build, whole', r == fs and all(sha(f'{ROOT}/{f}') == h for f, h in r.items()) and sha(ROOT + '/sw.js') == sha(SITE + '/sw.js'), [f for f in fs if r.get(f) != fs[f] or sha(f'{ROOT}/{f}') != fs[f]])
    pdf = fitz.open(); pdf.new_page(width=842, height=595).insert_text((100, 100), 'Site plan'); pdf.save(OUT + '/plan.pdf')
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
        errs = []
        async def visitor(): return await b.new_context(viewport={'width': 1204, 'height': 1000}, has_touch=True, accept_downloads=True)
        async def opened(cx, wait=1500):
            pg = await cx.new_page(); pg.set_default_timeout(15000); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.goto(URL); await pg.wait_for_timeout(wait); return pg
        async def until(pg, s, n=100):
            for _ in range(n):
                try:
                    if await pg.evaluate('s => __in(s)', s): return True
                except Exception: pass   # between two pages
                await pg.wait_for_timeout(150)
            return False
        ev = lambda pg, s: pg.evaluate('s => __in(s)', s)
        async def about(pg): await ev(pg, 'openSettings()'); await pg.wait_for_timeout(300); t = await pg.inner_text('#setBody'); return re.search(r'(0\.\d+\.\d+) web', t)[1], ' '.join(t.split('About')[-1].split())
        later = lambda pg: ev(pg, '(OFF.asked = 0, offCheck(), 1)')   # as when Ideate comes back to the front after a while
        cached = lambda pg: pg.evaluate("caches.open('ideate-app').then(c => c.keys()).then(l => l.map(r => r.url.split('/').pop()).sort())")

        print('-- one visit, then no internet'); release('0.1.1'); web.up(); cx = await visitor(); pg = await opened(cx, 300)
        check('it says when it is ready', await until(pg, "OFF.ready && document.querySelector('#toast').textContent === 'Ideate now works offline'")); await pg.screenshot(path=OUT + '/1-ready.png')
        now = {**fs, 'index.html': sha(WWW + '/index.html')}; check('every file is kept', await cached(pg) == sorted(f'{f}?h={h}' for f, h in now.items()), await cached(pg))
        check('nothing is asked of another site', await pg.evaluate("performance.getEntriesByType('resource').every(r => r.name.startsWith(location.origin))"))
        await ev(pg, "(P.name = 'House by the sea', saveNow())"); await pg.close(); web.down(); web.log.clear()
        pg = await opened(cx); check('it opens with the server gone', await ev(pg, "P.name") == 'House by the sea'); v, t = await about(pg); check('Settings says it works offline', v == '0.1.1' and 'Works offline Ready' in t, t)
        await pg.locator('#offRow').scroll_into_view_if_needed(); await pg.screenshot(path=OUT + '/2-settings.png'); await ev(pg, '(closeModals(), 1)')
        check('in its own font', await pg.evaluate("document.fonts.load('600 14px Inter', 'Aé').then(l => l.length > 0 && l.every(f => f.status === 'loaded'))"))
        await pg.click('[data-act=plan]'); check('3D opens', await until(pg, 'v3d && !!T'))
        n = await ev(pg, """(async () => { await ensureManifold(); const m = PXM, B = (i, x, y) => ({ id: 'b' + i, sheet: P.active, src: 'x', free: true, clean: true, fit: true, h: 3, name: 'Block ' + i, pts: [[x, y], [x + 6, y], [x + 6, y + 4], [x, y + 4]].map(q => [q[0] * m, q[1] * m]) });
          P.blocks = [B(1, 0, 0), B(2, 4, 2)]; build3D(); const s = blocks().map(b => solidOf(b) || prismOf(b)); return s[0].add(s[1]).volume(); })()"""); check('blocks join: 72 + 72 - 12 cubic metres', abs(n - 132) < 0.01, n)
        async def export(act, name):
            await ev(pg, '(closePops(), 1)'); await pg.click('[data-act=top][data-k=export]'); await pg.wait_for_timeout(200)
            async with pg.expect_download() as d:
                await pg.click(f'[data-act={act}]')
                for _ in range(60):
                    if await pg.is_visible('#dialog.open [data-dlg=ok]'): await pg.click('#dialog.open [data-dlg=ok]'); break
                    await pg.wait_for_timeout(100)
                    if await ev(pg, '!exporting') and not await pg.is_visible('#dialog.open'): break
            await (await d.value).save_as(f'{OUT}/{name}')
        await export('ex3dm', 'off.3dm'); m = rhino3dm.File3dm.Read(OUT + '/off.3dm'); check('a Rhino file is written', m is not None and len(m.Objects) == 2, m and len(m.Objects)); await pg.screenshot(path=OUT + '/3-offline-3d.png')
        await pg.set_input_files('#siteIn', OUT + '/plan.pdf'); check('a PDF site plan comes in', await until(pg, "!!st && st.mode === 'scale' && P.site.length === 1")); await pg.screenshot(path=OUT + '/4-offline-pdf.png')
        check('all of that without one request', not web.log and not errs, (web.log, errs)); await ev(pg, 'saveNow()'); await pg.close()

        print('-- a release'); release('0.1.2'); web.up(); web.log.clear(); pg = await opened(cx, 300)
        check('untouched: the new version opens by itself', await until(pg, "document.documentElement.innerHTML.includes('0.1.2 web')") and (await about(pg))[0] == '0.1.2'); await pg.wait_for_timeout(500)
        check('the project is still there', await ev(pg, "P.name === 'House by the sea' && blocks().length === 2")); check('only what changed was fetched', set(web.log) == {'sw.js', 'index.html'}, web.log); check('the old page is cleared away', len(await cached(pg)) == len(fs))
        await ev(pg, '(closeModals(), 1)'); await pg.mouse.click(600, 500); release('0.1.3'); await later(pg)
        check('touched: it says so and leaves the page alone', await until(pg, "document.querySelector('#toast').textContent.startsWith('A new version is ready') && OFF.fresh")); await pg.screenshot(path=OUT + '/5-new-version.png'); v, t = await about(pg); check('the old version goes on, with a button for the new one', v == '0.1.2' and 'Update now' in t, t)
        await pg.locator('#offRow').scroll_into_view_if_needed(); await pg.screenshot(path=OUT + '/6-update-now.png'); await pg.click('[data-act=useNew]'); check('Update now opens it', await until(pg, "document.documentElement.innerHTML.includes('0.1.3 web')")); await pg.wait_for_timeout(800)
        await pg.mouse.click(600, 500); release('0.1.4'); await later(pg); check('touched again', await until(pg, 'OFF.fresh')); await pg.close(); web.down()
        pg = await opened(cx, 2500); check('closed and opened, even with no internet: the new version', (await about(pg))[0] == '0.1.4'); web.up()

        print('-- half out'); release('0.1.5'); open(WWW + '/index.html', 'w').write(open(WWW + '/index.html').read().replace('0.1.5 web', '0.1.4 web')); await pg.close(); pg = await opened(cx, 2500)
        check('the page of one version with the list of another: stays on the old one', (await about(pg))[0] == '0.1.4' and await ev(pg, 'OFF.ready && !OFF.fresh')); await pg.close(); release('0.1.5'); pg = await opened(cx, 300)
        check('and moves on once it is whole', await until(pg, "document.documentElement.innerHTML.includes('0.1.5 web')")); await cx.close()

        print('-- a first visit cut short'); web.broken = {'rhino3dm.wasm'}; cx = await visitor(); pg = await opened(cx, 2500); v, t = await about(pg); check('Settings says not ready', 'Not ready yet' in t, t); check('Ideate works meanwhile', await ev(pg, '!!P'))
        web.broken = set(); web.log.clear(); await later(pg); check('finished at the next try', await until(pg, 'OFF.ready')); check('only the missing file is fetched', set(web.log) - {'sw.js'} == {'rhino3dm.wasm'}, web.log); check('Settings follows', 'Works offline Ready' in ' '.join((await pg.inner_text('#setBody')).split()))
        check('no errors', not errs, errs); await b.close(); web.down()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
