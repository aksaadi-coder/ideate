"""A block raised beside another whose shape it overlaps (0.9.40): the shared corner is not a hole in it, no line or hidden
wall is left there, and blocks saved that way are put right. Pictures: $OUT."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8866); OUT = os.environ.get('OUT') or '/tmp/cv'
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
    open(os.path.join(SITE, 'nb.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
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
                await pg.goto(f'http://localhost:{PORT}/nb.html'); await pg.wait_for_timeout(1500); await ev('ensureManifold().then(() => 1)'); await ev('(() => {' + HELP + '})()')
            await start(); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1600)
            pen = lambda a, c: ev(f"__drag('pen', __at({a}), __at({c}))"); tap = lambda a, k='pen': ev(f"__tap('{k}', __at({a}))"); vol = lambda: ev('__v()'); act = lambda a, v=None: pg.click(f'#hp [data-act={a}]' + (f'[data-v={v}]' if v else ''))
            async def typed(d): await pg.evaluate(f"() => {{ const i = document.querySelector('#fpIn'); i.value = '{d}'; i.dispatchEvent(new Event('change')); }}"); await settle()
            V = 96 * 13.5
            async def fresh(l="[__mk('1', 0, 0, 12, 8, 3)]"): await ev(f"(() => {{ __set({l}); __cam(); }})()"); await settle()
            async def face(at): await tap(at, 'touch'); await settle(500); await tap(at, 'touch'); await settle(500)
            # 1. South side faces the camera at y = 8
            await fresh()
            data = open(os.path.join(HERE, 'fixtures', 'ak_shared_corner_2026-12-25.json')).read()
            # Ak's own file (2026-12-25): a big rectangle over one corner of a small turned block. The corner had been saved as a hole outside the big block
            load = lambda strip: ev("(async () => { const d = " + data + "; " + strip + " if (v3d) exit3D(); clearSel(); load(d); await enter3D(); build3D(); Object.assign(T.cam, { th: 3.75, ph: 0.95, d: 27, tx: -3.6, ty: 9.2, tz: 6, axo: false, elev: null, two: false }); placeCamera(); render3D(); })()")
            # Edges at the roof, and the walls: every one must stand on the outline itself
            STRAY = """(() => { const b = blocks()[1], P2 = b.pts.map(q => [q[0] / PXM, q[1] / PXM]), rings = [P2].concat((b.holes || []).map(h => h.map(q => [q[0] / PXM, q[1] / PXM]))), on = (x, y) => Math.min(...P2.map((a, i) => segDist([x, y], a, P2[(i + 1) % P2.length]))) < 0.02;
              let bad = 0, n = 0; for (const o of T.gBlocks.children) if (o.userData.bid === b.id && o.isLineSegments) { const p = o.geometry.attributes.position; for (let i = 0; i < p.count; i += 2) { n++; if (!on((p.getX(i) + p.getX(i + 1)) / 2, (p.getZ(i) + p.getZ(i + 1)) / 2)) bad++; } }
              return { bad, n, holes: (b.holes || []).length, m2: Math.round(regionArea(b) * 100) / 100 }; })()"""
            await load(''); await settle(1200); r = await ev(STRAY); await shot('nb-1-file'); check('the saved block is put right when opened: no hole, no line across the corner', r['bad'] == 0 and r['holes'] == 0, r)
            check('and its floor area is right again', abs(r['m2'] - 12.36) < 0.05, r)
            # The same block made again from the lines
            await load('d.blocks.length = 1;'); await settle(1000)
            r = await ev("shapeRegions(P.sheets[0]).filter(c => !c.wholeOnly && !c.parts).map(c => c.holes.length)"); check('three shapes side by side, none a hole of another', r == [0, 0, 0], r)
            await ev("(() => { const c = shapeRegions(P.sheets[0]).filter(c => !c.wholeOnly).sort((a, b) => regionArea(b) - regionArea(a))[0]; faceSel = Object.assign({ sheet: P.sheets[0].id }, c); blockFromFace(13.5); blkSel = null; build3D(); refreshPill(); })()"); await settle(900)
            r = await ev(STRAY); await shot('nb-2-new'); check('raised afresh: no line across the corner', r['bad'] == 0 and r['holes'] == 0, r)
            # A real courtyard is still one
            r = await ev("""(() => { const sh = P.sheets[0], R = (x0, y0, x1, y1) => atZ(preciseStroke({ type: 'rect', pts: [[x0 * PXM, y0 * PXM], [x1 * PXM, y1 * PXM]] }), 0); P.blocks = []; sh.strokes = [R(0, 0, 12, 10), R(4, 3, 8, 7)];
              const a = shapeRegions(sh).filter(c => !c.wholeOnly).map(c => [c.holes.length, Math.round(regionArea(c))]); const c = shapeRegions(sh).find(c => c.holes.length); faceSel = Object.assign({ sheet: sh.id }, c); blockFromFace(9); build3D(); return [a.sort((p, q) => p[0] - q[0]), blocks()[0].holes.length]; })()"""); check('a shape drawn inside another is still a hole', r == [[[0, 16], [1, 104]], 1], r)
            check('no page errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
