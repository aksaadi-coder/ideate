"""A radius typed for the protractor (0.9.33).
 1. The bar shows the radius in metres; the number pad takes a new one, with sums and units.
 2. A circle drawn round the rim has exactly that radius, at any zoom, and the typed size holds as the view zooms.
 3. Resizing by hand shows the new figure and lets go of the typed one. Sizes out of view zoom the view to fit.
Pictures: OUT (default /tmp/pr)/*.png."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from ui_marker import HELP
SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8855); OUT = os.environ.get('OUT') or '/tmp/pr'
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src
    open(os.path.join(SITE, 'pr.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1106, 'height': 830}, has_touch=True, device_scale_factor=2); pg = await ctx.new_page(); pg.set_default_timeout(5000); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/pr.html'); await pg.wait_for_timeout(1800); ev = lambda s: pg.evaluate('s => __in(s)', s); await pg.evaluate('() => {' + HELP + '}')
            async def keys(*ks):
                for k in ks: await pg.tap(f'#numpad [data-np="{k}"]'); await pg.wait_for_timeout(50)
            async def typed(*ks): await pg.tap('#protN'); await keys(*ks, 'ok'); await pg.wait_for_timeout(120)
            metres = lambda: ev("protR() / (PXM * V.z)"); shown = lambda: pg.input_value('#protN'); near = lambda a, c, e=1e-6: abs(a - c) < e
            await ev("(() => { S.theme = 'dark'; applyTheme(); tool = 'fineliner'; setGuide('protractor'); G.protractor.x = 560; G.protractor.y = 470; renderGuides(); })()")
            if not await pg.locator('#protN').count(): check('the radius can be typed', False, 'no field'); return 1
            check('the bar shows the radius it has', near(float(await shown()), await metres(), 0.001), (await shown(), await metres()))
            await pg.tap('#protN'); check('a tap opens the number pad, with metres, cm and mm', await pg.is_visible('#numpad') and await ev("[...document.querySelectorAll('#npU .u')].filter(b => !b.hidden).map(b => b.dataset.np).join()") == 'mm,cm,m'); await pg.screenshot(path=f'{OUT}/pad.png')
            await keys('5', '.', '2', '5', 'ok'); check('5.25 gives 5.25 m', near(await metres(), 5.25) and await shown() == '5.25', (await metres(), await shown())); await pg.wait_for_timeout(300); await pg.screenshot(path=f'{OUT}/typed.png')
            await typed('6', '0', '0', '0', 'mm', '/', '2'); check('6000 mm ÷ 2 gives 3 m', near(await metres(), 3) and await shown() == '3', await metres())
            rim = """(() => { const g = G.protractor, r = protR(), n = activeSheet().strokes.length; const q = Array.from({ length: 120 }, (_, i) => { const a = -i / 119 * 6.2; return [g.x + (r + 6 * Math.sin(i)) * Math.cos(a), g.y + (r + 6 * Math.sin(i)) * Math.sin(a), 0.5]; }); __pen(q); const s = activeSheet().strokes[n], c = toWorld(g.x, g.y), d = s.p.map(p => D(p[0] - c[0], p[1] - c[1]) / PXM); return [Math.min(...d), Math.max(...d)]; })()"""
            q = await ev(rim); check('drawn round the rim: a circle of 3 m', all(near(v, 3, 0.006) for v in q), q)
            await ev("(() => { zoomAt(560, 470, 1.6); viewChanged(); })()"); check('zoomed in, it is still 3 m on the drawing', near(await metres(), 3) and await shown() == '3', await metres())
            q = await ev(rim); check('and so is a circle drawn now', all(near(v, 3, 0.006) for v in q), q)
            await typed('5', '0'); vis = await ev("[protR(), Math.min(W, Hh)]"); check('50 m is too big to see here: the view zooms out to it', near(await metres(), 50) and vis[0] < vis[1] / 2, vis); await pg.screenshot(path=f'{OUT}/fit.png')
            await typed('2', '5', 'cm'); vis = await ev("protR()"); check('25 cm: the view zooms in to it', near(await metres(), 0.25) and vis > 36, vis)
            await typed('9', '0', '0'); check('900 stops at 100 m', near(await metres(), 100) and await shown() == '100', await shown())
            await ev("(() => { centreView(); viewChanged(); })()"); await typed('4'); await pg.tap('#gbar [data-act=protK][data-v="0.5"]'); check('squashed to the 30° view it keeps its 4 m width', near(await metres(), 4) and await ev("G.protractor.k") == 0.5 and await shown() == '4')
            await pg.tap('#gbar [data-act=protK][data-v="1"]')
            await ev("""(() => { const g = G.protractor, h = protHandles()[0][0], go = (t, x) => document.querySelector('#stage').dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerType: 'touch', pointerId: 21, isPrimary: true, button: 0, buttons: 1, clientX: x, clientY: h[1] })); go('pointerdown', h[0]); for (let i = 1; i <= 10; i++) go('pointermove', h[0] + i * 6); go('pointerup', h[0] + 60); })()"""); m = await metres(); check('dragging a side handle resizes it and shows the figure', m > 5 and near(float(await shown()), m, 0.001), (m, await shown()))
            await typed('4'); await pg.tap('#gbar [data-act=gReset]'); check('Reset goes back to the usual size', near(await ev("protR()"), 190) and near(float(await shown()), await metres(), 0.001), await shown())
            await pg.tap('#gbar [data-act=guide][data-v=setsquare]'); check('the other guides have no radius', not await pg.locator('#protN').count())
            await ev("setGuide('protractor')"); r = await pg.locator('#gbar').bounding_box(); check('the bar fits the iPad', r['x'] >= 0 and r['x'] + r['width'] <= 1106, r)
            await pg.set_viewport_size({'width': 1024, 'height': 768}); await pg.wait_for_timeout(200); q = await ev("(() => { const r = document.querySelector('#gbar').getBoundingClientRect(), u = document.querySelector('[data-act=redo]').getBoundingClientRect(); return r.left - u.right; })()"); check('on a smaller iPad it leaves undo and redo clear', q >= 0, q)
            await pg.set_viewport_size({'width': 694, 'height': 834}); await pg.wait_for_timeout(200); r = await pg.locator('#gbar').bounding_box(); check('and a narrow window', r['x'] >= 0 and r['x'] + r['width'] <= 694, r); await pg.screenshot(path=f'{OUT}/narrow.png')
            check('no page errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
