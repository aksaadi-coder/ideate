"""The sketch and the blocks stay together when the window changes size (0.9.40), even when iPadOS sends no resize signal
(split view, turning the iPad). Pictures: $OUT."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8876); OUT = os.environ.get('OUT') or '/tmp/cv'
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
    open(os.path.join(SITE, 'wn.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    near = lambda a, b, t=0.6: len(a) == len(b) and all(abs(x - y) < t for x, y in zip(a, b))
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1204, 'height': 1000}, has_touch=True); pg = await ctx.new_page(); await pg.add_init_script("window.__deaf = false; addEventListener('resize', e => { if (window.__deaf) e.stopImmediatePropagation(); }, true); window.__RO = window.ResizeObserver; window.ResizeObserver = class { constructor(f) { this.o = new __RO(() => { if (!window.__deaf) f(); }); } observe(e) { this.o.observe(e); } disconnect() { this.o.disconnect(); } };"); pg.set_default_timeout(4000); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            ev = lambda s: pg.evaluate('s => __in(s)', s); settle = lambda ms=350: pg.wait_for_timeout(ms); shot = lambda n: pg.screenshot(path=f'{OUT}/{n}.png')
            async def start():
                await pg.goto(f'http://localhost:{PORT}/wn.html'); await pg.wait_for_timeout(1500); await ev('ensureManifold().then(() => 1)'); await ev('(() => {' + HELP + '})()')
            await start(); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1600)
            pen = lambda a, c: ev(f"__drag('pen', __at({a}), __at({c}))"); tap = lambda a, k='pen': ev(f"__tap('{k}', __at({a}))"); vol = lambda: ev('__v()'); act = lambda a, v=None: pg.click(f'#hp [data-act={a}]' + (f'[data-v={v}]' if v else ''))
            async def typed(d): await pg.evaluate(f"() => {{ const i = document.querySelector('#fpIn'); i.value = '{d}'; i.dispatchEvent(new Event('change')); }}"); await settle()
            V = 96 * 13.5
            async def fresh(l="[__mk('1', 0, 0, 12, 8, 3)]"): await ev(f"(() => {{ __set({l}); __cam(); }})()"); await settle()
            async def face(at): await tap(at, 'touch'); await settle(500); await tap(at, 'touch'); await settle(500)
            # 1. South side faces the camera at y = 8
            await fresh()
            data = open(os.path.join(HERE, 'fixtures', 'ak_shared_corner_2026-12-25.json')).read()
            await ev("(async () => { if (v3d) exit3D(); clearSel(); load(" + data + "); need(); })()"); await settle(1500)
            # Where a corner of the big block is on screen, as the sketch draws it and as the blocks do; and the sketch's sharpness both ways
            WHERE = """(() => { const w = [-16.9, 264.3], r = cv.getBoundingClientRect(), kx = r.width / (cv.width / DPR), ky = r.height / (cv.height / DPR), p = project3(toV(T.THREE, w[0], w[1], 0));
              return { sketch: [(w[0] * V.z + V.x) * kx, (w[1] * V.z + V.y) * ky], block: [p[0], p[1]], k: [kx, ky] }; })()"""
            same = lambda r: abs(r['k'][0] - 1) < 0.005 and abs(r['k'][1] - 1) < 0.005 and abs(r['sketch'][0] - r['block'][0]) < 1.5 and abs(r['sketch'][1] - r['block'][1]) < 1.5
            for deaf in (False, True):
                how = 'with no resize signal' if deaf else 'with the resize signal'
                for name, w, h in [('narrow', 830, 830), ('wide', 1106, 830), ('upright', 830, 1106)]:
                    await ev(f"window.__deaf = {str(deaf).lower()}"); await pg.set_viewport_size({'width': w, 'height': h}); await settle(300); await ev('need()'); await settle(700)
                    r = await ev(WHERE); await shot(f"wn-{name}-{'deaf' if deaf else 'told'}"); check(f'{name} window, {how}: the sketch lies on the blocks', same(r), r)
            await ev('window.__deaf = false'); await ev('enter3D()'); await settle(1500); await ev('window.__deaf = true'); await pg.set_viewport_size({'width': 1106, 'height': 830}); await settle(200); await ev('need()'); await settle(500)
            r = await ev("[T.c.width / T.r.getPixelRatio(), T.c.height / T.r.getPixelRatio(), innerWidth, innerHeight]"); check('in 3D the picture has the size of the window too', abs(r[0] - r[2]) < 2 and abs(r[1] - r[3]) < 2, r)
            await ev('exit3D()'); await settle(1800); r = await ev(WHERE); check('and back in plan the two still match', same(r), r)
            check('no page errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
