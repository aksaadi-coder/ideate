"""Interface check for picking two blocks to join, cut or overlap (0.9.38): the lasso takes blocks with their outlines,
and the tools are offered once: in the bar with two blocks picked, faint in the menu until then. Pictures: $OUT."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8856); OUT = os.environ.get('OUT') or '/tmp/cv'
HELP = r"""
window.__drag = (type, a, b, n = 12) => { const c = T.c, go = (t, q) => c.dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerType: type, pointerId: 21, isPrimary: true, button: t === 'pointermove' ? -1 : 0, buttons: 1, clientX: q[0], clientY: q[1], pressure: 0.5 }));
  go('pointerdown', a); for (let i = 1; i <= n; i++) go('pointermove', [a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n]); go('pointerup', b); };
window.__tap = (type, a) => __drag(type, a, a, 0);
window.__at = (x, y, z) => project3(toThree(T.THREE, [x, y, z])).slice(0, 2);
window.__mk = (id, x, y, w, d, n) => withFloors({ id, sheet: P.sheets[0].id, src: 't' + id, free: true, pts: [[x, y], [x + w, y], [x + w, y + d], [x, y + d]].map(q => q.map(v => v * PXM)), clean: true, fit: true, h: 0.1, name: 'Block ' + id }, n);
window.__set = l => { faceEd = null; blkSel = null; P.blocks = l; H.length = 0; F.length = 0; clearSel(); build3D(); refreshPill(); };
window.__cam = o => { Object.assign(T.cam, { th: 0.5, ph: 1.05, d: 42, tx: 6, ty: 5, tz: 4, axo: false, elev: null, two: false }, o || {}); placeCamera(); render3D(); refreshPill(); };
window.__v = () => blocks().map(b => Math.round(volumeOf(b) * 100) / 100);
"""
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src
    open(os.path.join(SITE, 'pk.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    near = lambda a, b, t=0.6: len(a) == len(b) and all(abs(x - y) < t for x, y in zip(a, b))
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1204, 'height': 1000}, has_touch=True); pg = await ctx.new_page(); pg.set_default_timeout(4000); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            ev = lambda s: pg.evaluate('s => __in(s)', s); settle = lambda ms=350: pg.wait_for_timeout(ms); shot = lambda n: pg.screenshot(path=f'{OUT}/{n}.png')
            async def start():
                await pg.goto(f'http://localhost:{PORT}/pk.html'); await pg.wait_for_timeout(1500); await ev('ensureManifold().then(() => 1)'); await ev('(() => {' + HELP + '})()')
            await start(); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1600)
            pen = lambda a, c: ev(f"__drag('pen', __at({a}), __at({c}))"); tap = lambda a, k='pen': ev(f"__tap('{k}', __at({a}))"); vol = lambda: ev('__v()'); act = lambda a, v=None: pg.click(f'#hp [data-act={a}]' + (f'[data-v={v}]' if v else ''))
            async def typed(d): await pg.evaluate(f"() => {{ const i = document.querySelector('#fpIn'); i.value = '{d}'; i.dispatchEvent(new Event('change')); }}"); await settle()
            V = 96 * 13.5
            async def fresh(l="[__mk('1', 0, 0, 12, 8, 3)]"): await ev(f"(() => {{ __set({l}); __cam(); }})()"); await settle()
            async def face(at): await tap(at, 'touch'); await settle(500); await tap(at, 'touch'); await settle(500)
            # 1. South side faces the camera at y = 8
            await fresh()
            await ev("(() => { clearSel(); if (v3d) exit3D(); })()"); await settle(1500)
            LAY = '''(() => { clearSel(); const sh = P.sheets[0], R = (x0, y0, x1, y1) => { const s = atZ(preciseStroke({ type: 'rect', pts: [[x0 * PXM, y0 * PXM], [x1 * PXM, y1 * PXM]] }), 0); return s; }; sh.strokes = [R(0, 6, 12, 11), R(10, 0, 16, 15)]; P.blocks = [];
              const add = (id, s, h) => { const c = closedShapes(sh).find(c => Math.abs(polyArea(c.pts) - polyArea(s.p)) < PXM); P.blocks = P.blocks.concat([Object.assign({}, __mk(id, 0, 0, 1, 1, h), { free: undefined, pts: s.g.pts.length ? [[s.g.pts[0][0], s.g.pts[0][1]], [s.g.pts[1][0], s.g.pts[0][1]], [s.g.pts[1][0], s.g.pts[1][1]], [s.g.pts[0][0], s.g.pts[1][1]]] : c.pts, src: c ? c.src : id })]); };
              add('1', sh.strokes[0], 2); add('2', sh.strokes[1], 2); tool = 'cutter'; V.z = 24 / PXM; V.x = 300; V.y = 260; need(); return P.blocks.map(b => !!b.src); })()'''
            loops = {'round both, clockwise': [(-1, -1), (17, -1), (17, 16), (-1, 16), (-1, -.8)], 'round both, the other way': [(-1, -1), (-1, 16), (17, 16), (17, -1), (-.8, -1)],
                     'through both, the other way': [(4, 3), (4, 13), (14, 13), (14, 3), (4.2, 3)], 'a stroke across both': [(-1, 8), (5, 8.05), (17, 8)]}
            for name, q in loops.items():
                await ev(LAY); await settle(500); await ev("finishCut(" + str([list(a) for a in q]) + ".map(a => [a[0] * PXM, a[1] * PXM])); need()"); await settle(600)
                r = await ev("[sel ? sel.ids.size : 0, sel && sel.blocks ? sel.blocks.size : 0, document.querySelectorAll('#selbar [data-act=selJoin]').length]"); check('lasso ' + name + ': two outlines, two blocks, join offered', r == [2, 2, 3], r)
            await pg.click('#selbar [data-act=selMore]'); await settle(300); check('with them in the bar, the menu does not repeat them', await pg.locator('#selPop [data-act=selJoin]').count() == 0 and await pg.locator('#selbar [data-act=selJoin]').count() == 3); await shot('12-menu')
            sz = pg.viewport_size
            HID = "(() => [...document.querySelectorAll('#selbar button, #selPop button, #areas')].filter(e => { const r = e.getBoundingClientRect(); if (!r.width) return false; return [[0.1, 0.5], [0.5, 0.15], [0.5, 0.5], [0.5, 0.85], [0.9, 0.5]].some(([x, y]) => { const h = document.elementFromPoint(r.left + r.width * x, r.top + r.height * y); return !h || !(e.contains(h)); }); }).map(e => e.getAttribute('aria-label') || e.textContent.trim() || e.id))()"
            for w, h in [(1010, 846), (1180, 820), (834, 1194), (1366, 1024)]:
                await pg.set_viewport_size({'width': w, 'height': h}); await settle(400)
                if await ev("$('#selPop').classList.contains('open')"): await ev("$('#selPop').classList.remove('open')")
                hid = await ev(HID)
                check(f'{w} x {h}: nothing in the bar is covered', hid == [], hid)
                await pg.click('#selbar [data-act=selMore]'); await settle(200); hid = await ev(HID); check(f'{w} x {h}: nor in the menu', hid == [], hid); await shot(f'13-{w}')
            await pg.set_viewport_size(sz); await settle(500)
            await pg.click('#selbar [data-act=selJoin][data-v=join]'); await settle(900); check('join from the bar, in plan', await ev('blocks().length') == 1 and near(await vol(), [(60 + 90 - 10) * 9], 0.5), await vol()); await shot('14-joined'); await ev('undo()'); await settle()
            await ev(LAY); await settle(400); await ev("finishCut([[-1, 5], [13, 5], [13, 12], [-1, 12], [-1, 5.2]].map(a => [a[0] * PXM, a[1] * PXM])); need()"); await settle(500); check('a loop round one block picks that one alone', await ev("[...sel.blocks].join()") == '1', await ev("[...sel.blocks].join()"))
            await pg.click('#selbar [data-act=selMore]'); await settle(300); check('with one block they wait in the menu alone', await pg.locator('#selPop [data-act=selJoin].na').count() == 3 and await pg.locator('#selbar [data-act=selJoin]').count() == 0); await shot('15-one'); await pg.click('#selPop [data-act=selJoin][data-v=join]', force=True); await settle(200); check('with one block, the menu says what to do', 'two blocks' in await ev("document.querySelector('#toast').textContent") and await ev('blocks().length') == 2)
            await ev("(() => { clearSel(); undo(); })()"); await settle(300)
            check('no page errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
