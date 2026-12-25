"""Shapes drawn over one another (0.9.41): a tap picks the whole of a shape and a second tap the part under it, in plan and in 3D;
lines that divide a shape, rooms and courtyards still work as before. Pictures: $OUT."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8886); OUT = os.environ.get('OUT') or '/tmp/cv'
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
    open(os.path.join(SITE, 'ov.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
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
                await pg.goto(f'http://localhost:{PORT}/ov.html'); await pg.wait_for_timeout(1500); await ev('ensureManifold().then(() => 1)'); await ev('(() => {' + HELP + '})()')
            await start(); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1600)
            pen = lambda a, c: ev(f"__drag('pen', __at({a}), __at({c}))"); tap = lambda a, k='pen': ev(f"__tap('{k}', __at({a}))"); vol = lambda: ev('__v()'); act = lambda a, v=None: pg.click(f'#hp [data-act={a}]' + (f'[data-v={v}]' if v else ''))
            async def typed(d): await pg.evaluate(f"() => {{ const i = document.querySelector('#fpIn'); i.value = '{d}'; i.dispatchEvent(new Event('change')); }}"); await settle()
            V = 96 * 13.5
            async def fresh(l="[__mk('1', 0, 0, 12, 8, 3)]"): await ev(f"(() => {{ __set({l}); __cam(); }})()"); await settle()
            async def face(at): await tap(at, 'touch'); await settle(500); await tap(at, 'touch'); await settle(500)
            # 1. South side faces the camera at y = 8
            await fresh()
            data = open(os.path.join(HERE, 'fixtures', 'ak_shared_corner_2026-12-25.json')).read()
            await ev("""(() => { window.__R = (x0, y0, x1, y1) => atZ(preciseStroke({ type: 'rect', pts: [[x0 * PXM, y0 * PXM], [x1 * PXM, y1 * PXM]] }), 0);
              window.__C = (x, y, r) => atZ(preciseStroke({ type: 'circle', c: [x * PXM, y * PXM], r: r * PXM }), 0); window.__L = (x0, y0, x1, y1) => atZ(preciseStroke({ type: 'line', pts: [[x0 * PXM, y0 * PXM], [x1 * PXM, y1 * PXM]] }), 0);
              window.__F = (x, y, r) => ({ id: uid(), t: 'pencil', c: '#000', w: 2, o: 1, k: 'line', p: Array.from({ length: 41 }, (_, i) => { const t = i / 40 * Math.PI * 2; return [(x + r * Math.cos(t) * 1.1) * PXM, (y + r * Math.sin(t)) * PXM, 0.5]; }) });
              window.__draw = l => { clearSel(); P.blocks = []; faceSel = blkSel = null; H.length = 0; F.length = 0; P.sheets[0].strokes = l; build3D(); need(); };
              window.__pick = (x, y, twice) => { clearSel(); lastSelTap = null; tapSelect([x * PXM, y * PXM], true); if (twice) tapSelect([x * PXM, y * PXM], true); return sel ? Math.round(selExtent().reduce((t, v, i) => t + (i < 2 ? -v : v), 0) / PXM * 10) / 10 : null; };
              window.__areas = () => tapRegions(P.sheets[0]).filter(c => !c.part).map(c => Math.round(regionArea(c) * 10) / 10).sort((a, b) => a - b); })()""")
            load = lambda strip: ev("(async () => { const d = " + data + "; " + strip + " if (v3d) exit3D(); clearSel(); load(d); await enter3D(); build3D(); Object.assign(T.cam, { th: 3.75, ph: 0.8, d: 27, tx: -3.6, ty: 5, tz: 9, axo: false, elev: null, two: false }); placeCamera(); render3D(); })()")
            BIG = 99.32 * 84.8 / 576
            # 1. Ak's shapes: the small block stands, the big rectangle over its corner is picked and raised in 3D
            await load('d.blocks.length = 1;'); await settle(1000)
            await tap('-2, 9.5, 0', 'touch'); await settle(500); r = await ev("faceSel && [regionArea(faceSel), faceSel.holes.length]"); check('3D: a tap picks the whole rectangle', r and abs(r[0] - BIG) < 0.02 and r[1] == 0, r); await shot('ov-1-picked')
            small = await ev("JSON.stringify(blocks()[0].pts)")
            await ev("(() => { const b0 = blocks().slice(); blockFromFace(10.1); recordBlocks(b0); blkSel = null; build3D(); refreshPill(); renderAreas(); })()"); await settle(900)
            r = await ev("[blocks().length, blocks()[1].pts.length, regionArea(blocks()[1])]"); check('raised: one whole block with four corners', r[0] == 2 and r[1] == 4 and abs(r[2] - BIG) < 0.02, r); check('the small block is left as it was', await ev("JSON.stringify(blocks()[0].pts)") == small); await shot('ov-2-raised')
            r = await ev("T.gCand.children.filter(o => o.userData.kind).length"); check('nothing is left to raise under the two blocks', r == 0, r)
            await load('d.blocks.length = 1;'); await settle(1000); await ev("(() => { const q = __at(-2, 9.5, 0); __tap('touch', q); __tap('touch', q); })()"); await settle(500); r = await ev("faceSel && regionArea(faceSel)"); check('3D: a double tap picks only the part', r and abs(r - 12.36) < 0.05, r); await shot('ov-3-part')
            await settle(500); await tap('-2, 9.5, 0', 'touch'); await settle(500); r = await ev("faceSel && regionArea(faceSel)"); check('and one tap later, the whole again', r and abs(r - BIG) < 0.02, r)
            # 2. A block already raised from a part stays as it is, and can still be picked in plan
            await load(''); await settle(900); r = await ev("regionArea(blocks()[1])"); check('a block saved with the notch keeps it', abs(r - 12.36) < 0.05, r)
            await ev("(() => { exit3D(); lastSelTap = null; tapSelect([-2 * PXM, 9.5 * PXM], true); })()"); await settle(900); r = await ev("sel && [...sel.blocks]"); check('and a tap in plan still picks it', r and r == [await ev("blocks()[1].id")], r)
            # 3. Which shapes are whole, and which stay divided
            async def areas(name, draw, want): await ev(f"__draw([{draw}])"); r = await ev('__areas()'); check(name, len(r) == len(want) and all(abs(a - b) < 0.15 for a, b in zip(r, want)), (r, want))
            await areas('two rectangles over one another: two wholes', '__R(0, 0, 10, 8), __R(7, 5, 15, 12)', [56, 80])
            await areas('three in a chain: three wholes', '__R(0, 0, 10, 8), __R(7, 5, 15, 12), __R(13, 10, 20, 15)', [35, 56, 80])
            await areas('a small overlap is no different', '__R(0, 0, 10, 8), __R(9, 7, 15, 12)', [30, 80])
            await areas('two circles', '__C(5, 5, 4), __C(10, 5, 3)', [28.3, 50.3])
            await areas('two loops drawn by hand', '__F(5, 5, 4), __F(11, 5, 3)', [30.7, 54.9])
            await areas('a line across a rectangle still divides it', '__R(0, 0, 10, 8), __L(4, -1, 4, 9)', [32, 48])
            await areas('and still does with another shape over one side', '__R(0, 0, 10, 8), __L(4, -1, 4, 9), __R(8, 6, 14, 11)', [30, 32, 48])
            await areas('a room drawn in the corner still leaves the rest', '__R(0, 0, 10, 8), __R(0, 0, 4, 3)', [12, 68])
            await areas('a courtyard is still a hole', '__R(0, 0, 10, 8), __R(3, 3, 6, 6)', [9, 71])
            await areas('side by side, sharing a wall', '__R(0, 0, 10, 8), __R(10, 0, 15, 8)', [40, 80])
            await areas('a courtyard in a rectangle that another lies over', '__R(0, 0, 10, 8), __R(2, 2, 5, 5), __R(8, 6, 14, 11)', [9, 30, 71])
            await areas('four crossing lines over a rectangle', '__R(0, 0, 10, 8), __L(7, 5, 15, 5), __L(14, 4, 14, 12), __L(15, 11, 7, 11), __L(8, 12, 8, 4)', [36, 80])
            # 4. Plan taps
            await ev('__draw([__R(0, 0, 10, 8), __R(7, 5, 15, 12)])'); r = await ev("[__pick(2, 2), sel.ids.size]"); check('plan: a tap picks the whole rectangle and its line', r == [18, 1], r)
            r = await ev("(() => { __pick(8, 6); return [...sel.ids][0] === P.sheets[0].strokes[1].id; })()"); check('plan: where they overlap, the smaller shape', r, r)
            # 5. A block keeps to its shape when another is drawn over it, and when it is moved over another
            r = await ev("""(() => { __draw([__R(0, 0, 10, 8)]); const up = (x, y) => { faceSel = Object.assign({ sheet: P.sheets[0].id }, tapRegions(P.sheets[0]).filter(c => !c.part && inPoly([x * PXM, y * PXM], c.pts))[0]); blockFromFace(4.5); };
              up(2, 2); P.sheets[0].strokes = P.sheets[0].strokes.concat([__R(7, 5, 15, 12)]); build3D(); up(13, 11); build3D(); const a = blocks().map(b => regionArea(b));
              clearSel(); lastSelTap = null; tapSelect([13 * PXM, 11 * PXM], true); const n = [sel.ids.size, sel.blocks.size]; sel.dx = 20 * PXM; commitMove(); build3D(); const b1 = blocks().map(b => [regionArea(b), !!b.free]);
              sel.dx = -21 * PXM; commitMove(); build3D(); return { a, n, b1, b2: blocks().map(b => [regionArea(b), !!b.free, tapRegions(P.sheets[0]).some(c => c.src === b.src)]) }; })()""")
            ok = lambda l: abs(l[0] - 80) < 0.05 and abs(l[1] - 56) < 0.05
            check('raised one after the other: both whole', ok(r['a']), r); check('picked in plan with its line, moved away and back over: both still whole, tied to their lines', r['n'] == [1, 1] and ok([b[0] for b in r['b1']]) and ok([b[0] for b in r['b2']]) and not any(b[1] for b in r['b1'] + r['b2']) and all(b[2] for b in r['b2']), r)
            # 6. A busy sheet
            r = await ev("""(() => { const l = []; for (let i = 0; i < 12; i++) for (let j = 0; j < 12; j++) l.push(__R(i * 5, j * 5, i * 5 + 6, j * 5 + 6)); for (let i = 0; i < 60; i++) l.push(__F(100 + (i % 15) * 6, Math.floor(i / 15) * 6, 2)); P.blocks = []; P.sheets[0].strokes = l; const t0 = performance.now(); closedShapes(P.sheets[0]); const t1 = performance.now(); const n = wholeShapes(P.sheets[0]).length, t2 = performance.now(); return [Math.round(t1 - t0), Math.round(t2 - t1), n]; })()"""); print('      busy sheet: shapes', r[0], 'ms, wholes', r[1], 'ms'); check('204 shapes on a sheet: worked out quickly', r[2] == 144 and r[1] < 600, r)
            check('no page errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
