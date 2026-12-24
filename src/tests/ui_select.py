"""Interface check for picking 2D shapes with the selection tool, on AK's own project (two trace sheets, L1 active):
 1. a tap inside a closed shape picks its lines and the block on it, with the dial beside it, clear of the panels;
 2. a loop around nothing selects nothing (no empty selection, no dial);
 3. a loop around a shape on the other sheet picks it there, even with its lines drawn past the corners;
 4. dragging the square moves the lines and the block together.
Pictures: /tmp/sel*.png."""
import asyncio, json, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8798
FIX = os.path.join(HERE, 'fixtures', 'ak_two_sheets_2026-12-22.json')
HOOK = """window.__S = () => ({ sel: sel && { n: sel.ids.size, nb: sel.blocks ? sel.blocks.size : 0, sheet: sel.sheet }, active: P.active, V: [V.x, V.y, V.z],
  ui: (() => { const r = dialRect(); return r ? [...document.querySelectorAll('.panel, #vcube')].filter(el => el.id !== 'numpad' && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden' && getComputedStyle(el).opacity !== '0').filter(el => { const q = el.getBoundingClientRect(); return q.width > 10 && !(q.right <= r.x0 || q.left >= r.x1 || q.bottom <= r.y0 || q.top >= r.y1); }).length : -1; })(),
  blk: Object.fromEntries(blocks().map(b => [b.id, b.pts[0].slice()])) });
window.__load = p => load(p);
window.__h = () => { const k = gizMarks(), f = n => k.find(q => q.kind === n); return k.length ? { c: f('free').c, a0: f('a0').c } : null; };
"""
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'
    open(os.path.join(SITE, 'sl.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got))); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1106, 'height': 830}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/sl.html'); await pg.wait_for_timeout(1500); m = pg.mouse
            await pg.evaluate(f"__load({open(FIX).read()})"); await pg.wait_for_timeout(800)
            V = (await pg.evaluate("__S()"))['V']; S = lambda x, y: (x * V[2] + V[0], y * V[2] + V[1])
            async def loop(x0, y0, x1, y1):
                pts = [S(x0, y0), S(x1, y0), S(x1, y1), S(x0, y1), S(x0, y0 + 2)]
                await m.move(*pts[0]); await m.down()
                for a, c in zip(pts, pts[1:]):
                    for k in range(1, 11): await m.move(a[0] + (c[0] - a[0]) * k / 10, a[1] + (c[1] - a[1]) * k / 10)
                await m.up(); await pg.wait_for_timeout(500)
            async def done():
                if await pg.is_visible('[data-act=selDone]'): await pg.click('[data-act=selDone]'); await pg.wait_for_timeout(300)
            await pg.click('[data-act=quick][data-v=cutter]'); await pg.wait_for_timeout(200)
            # 1. Tap inside the rectangle on L1
            await m.click(*S(-466, 407)); await pg.wait_for_timeout(600)
            st = await pg.evaluate("__S()")
            check('a tap inside the L1 rectangle picks its 4 lines and its block', st['sel'] and st['sel']['n'] == 4 and st['sel']['nb'] == 1, st['sel'])
            check('the control shows, clear of the panels and view cube', bool(await pg.evaluate("__h()")) and st['ui'] == 0, st['ui'])
            await pg.screenshot(path='/tmp/sel1.png')
            # 4. Drag the dial: lines and block move together
            h = await pg.evaluate("__h()"); b0 = st['blk']['em0krhu4zmw0']
            if h:
                await m.move(*h['c']); await m.down()
                for i in range(1, 17): await m.move(h['c'][0] + i * 6, h['c'][1] + i * 4); await asyncio.sleep(0.01)
                await m.up(); await pg.wait_for_timeout(600)
            st = await pg.evaluate("__S()"); b1 = st['blk']['em0krhu4zmw0']
            check('dragging the square moves the block with its lines', bool(h) and abs(b1[0] - b0[0]) > 5 and st['sel'] and st['sel']['n'] == 4, (b0, b1, st['sel']))
            await pg.screenshot(path='/tmp/sel2.png')
            await done()
            # 2. A loop around nothing
            await loop(-1100, 300, -950, 450)
            st = await pg.evaluate("__S()"); check('a loop around nothing selects nothing (no control)', st['sel'] is None and not await pg.evaluate("!!__h()"), st['sel'])
            # 3. A loop around the block on Ground (L1 still active), lines drawn past the corners
            await loop(-400, 420, -150, 530)
            st = await pg.evaluate("__S()")
            check('a loop around a shape on Ground picks it there, lines and block', st['sel'] and st['sel']['n'] == 4 and st['sel']['nb'] == 1 and st['active'] == '8se18gfpxy9z', st)
            await pg.screenshot(path='/tmp/sel3.png')
            check('no errors', not errs, errs)
            await b.close()
    finally:
        srv.terminate()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
