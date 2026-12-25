"""Carving blocks (0.9.36), driven through the screen as a hand would.
 1. The Pencil draws rectangles, circles and lines on a picked face; the arrow, a typed depth and "through" push or pull them.
 2. With "Only the Pencil draws" on, a finger on the face turns the model, and a tap still picks.
 3. A line across the face splits the block in two. Two picked blocks join, cut or keep their overlap.
 4. Undo takes each step back, and it is all there after a reload.
Pictures: OUT (default /tmp/cv)/*.png."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8846); OUT = os.environ.get('OUT') or '/tmp/cv'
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
    open(os.path.join(SITE, 'cv.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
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
                await pg.goto(f'http://localhost:{PORT}/cv.html'); await pg.wait_for_timeout(1500); await ev('ensureManifold().then(() => 1)'); await ev('(() => {' + HELP + '})()')
            await start(); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1600)
            pen = lambda a, c: ev(f"__drag('pen', __at({a}), __at({c}))"); tap = lambda a, k='pen': ev(f"__tap('{k}', __at({a}))"); vol = lambda: ev('__v()'); act = lambda a, v=None: pg.click(f'#hp [data-act={a}]' + (f'[data-v={v}]' if v else ''))
            async def typed(d): await pg.evaluate(f"() => {{ const i = document.querySelector('#fpIn'); i.value = '{d}'; i.dispatchEvent(new Event('change')); }}"); await settle()
            V = 96 * 13.5
            async def fresh(l="[__mk('1', 0, 0, 12, 8, 3)]"): await ev(f"(() => {{ __set({l}); __cam(); }})()"); await settle()
            async def face(at): await tap(at, 'touch'); await settle(500); await tap(at, 'touch'); await settle(500)
            # 1. South side faces the camera at y = 8
            await fresh(); await face('6, 8, 6.7'); check('a tapped wall opens the drawing tools', await pg.locator('#hp .ftool button').count() == 3 and await ev("faceEd && isWall()"))
            await act('fTool', 'rect'); await pen('2, 8, 5.5', '5, 8, 7.5'); await settle(); await shot('1-rect'); r = await ev("faceEd.regions.length && faceArea(faceEd.regions[faceEd.sel])"); check('the Pencil draws a 3 by 2 m rectangle', abs(r - 6) < 0.05, r)
            await typed(-1); check('typed: pushed in 1 m', near(await vol(), [V - 6]), await vol()); await shot('2-window')
            await pen('7, 8, 5.5', '10, 8, 7.5'); await settle(); q = await ev("(() => { const b = new T.THREE.Vector3(0, 0.55, 0); T.gGizmo.updateMatrixWorld(true); const c = project3(b.applyMatrix4(T.gGizmo.matrixWorld)), u = [faceCentre()], a = project3(toThree(T.THREE, faceAt(...u[0], 0))), d = project3(toThree(T.THREE, faceAt(...u[0], 2))); return [c[0], c[1], c[0] + d[0] - a[0], c[1] + d[1] - a[1]]; })()")
            await ev(f"__drag('pen', [{q[0]}, {q[1]}], [{q[2]}, {q[3]}])"); await settle(); v = (await vol())[0]; check('a second shape pulled out about 2 m by its arrow', 8 < v - (V - 6) < 16, v); await shot('3-bay')
            await act('fDone'); await settle()
            for _ in range(2): await ev('undo()')
            await settle(); check('undo takes both back', near(await vol(), [V]), await vol())
            await fresh(); await ev('__cam({ ph: 0.6, d: 48 })'); await face('6, 4, 13.5'); await act('fTool', 'circle'); await pen('6, 4, 13.5', '8, 4, 13.5'); await settle(); r = await ev("faceEd.regions.length && faceArea(faceEd.regions[faceEd.sel])"); check('a circle on the roof, 2 m radius', abs(r - 12.55) < 0.05, r)
            await act('fThrough'); await settle(); check('cut right through', near(await vol(), [V - 12.546 * 13.5]), await vol()); await act('fDone'); await settle(); await shot('4-shaft')
            t = await ev("(() => { const k = blocks()[0]; const t = performance.now(); for (let i = 0; i < 5; i++) { solidCache.delete(k.id); solidOf(k); } return (performance.now() - t) / 5; })()"); print('      round shaft worked out in', round(t), 'ms'); check('quick enough to drag', t < 150, t)
            # 0.9.37: the size of a drawn shape is typed, width and height each on its own
            await fresh(); await face('6, 8, 6.7'); await act('fTool', 'rect'); await pen('2, 8, 5.5', '5, 8, 7.5'); await settle(); dim = lambda: ev("(() => { const l = faceEd.regions[faceEd.sel].flat(), s = i => Math.max(...l.map(q => q[i])) - Math.min(...l.map(q => q[i])); return [s(0), s(1)].map(v => Math.round(v * 100) / 100); })()")
            async def key(k, txt):
                await pg.click(f'#fs-{k} input'); await settle(250); await pg.keyboard.type(txt); await pg.keyboard.press('Enter'); await settle()
            await shot('9-sizes'); r = await ev("['w', 'h', 'r'].map(k => { const e = document.querySelector('#fs-' + k); return e && e.style.display !== 'none' ? +e.firstChild.value : null; })"); check('both sizes show beside the shape', r == [3, 2, None], r)
            over = await ev("(() => { const R = q => { const r = document.querySelector(q).getBoundingClientRect(); return { x0: r.left, y0: r.top, x1: r.right, y1: r.bottom }; }, l = [R('#fs-w'), R('#fs-h'), R('#hp'), gizmoRect()], hit = (a, b) => a.x0 < b.x1 - 14 && b.x0 < a.x1 - 14 && a.y0 < b.y1 - 14 && b.y0 < a.y1 - 14; return l.some((a, i) => l.some((b, j) => j > i && hit(a, b))); })()"); check('they keep clear of each other, the arrow and the menu', not over)
            await key('w', '4.25'); check('width typed', await dim() == [4.25, 2], await dim()); await key('h', '1.6'); check('height typed', await dim() == [4.25, 1.6], await dim())
            await ev('undo()'); await settle(); check('undo takes the height back', await dim() == [4.25, 2], await dim())
            await typed(-1); await key('h', '3'); check('typed after pushing in: the opening follows', near(await vol(), [V - 12.75], 0.05), await vol()); await shot('10-typed')
            await ev('undo()'); await settle(); check('and undone, shape and opening together', near(await vol(), [V - 8.5], 0.05) and await dim() == [4.25, 2], (await vol(), await dim()))
            await key('w', '40'); check('wider than the wall: it stops at the edge', await ev("Math.max(...faceEd.regions[faceEd.sel].flat().map(q => q[0]))") <= 12.001)
            r = await ev("[+document.querySelector('#fs-w input').value, Math.max(...faceEd.regions[faceEd.sel].flat().map(q => q[0])) - Math.min(...faceEd.regions[faceEd.sel].flat().map(q => q[0]))]"); check('and the box says the width it was kept to', abs(r[0] - r[1]) < 0.011, r)
            await act('fDone'); await settle(); check('the sizes go when done', await ev("['w', 'h'].every(k => document.querySelector('#fs-' + k).style.display === 'none')"))
            await fresh(); await face('6, 8, 6.7'); await act('fTool', 'rect'); await pen('2, 8, 5.5', '5, 8, 7.5'); await settle();
            await ev("S.theme = 'dark'; applyTheme(); build3D()"); await settle(); await pg.click('#fs-h input'); await settle(300); await shot('11-pad'); await pg.keyboard.press('Escape'); await settle(300)
            await ev('exit3D()'); await settle(1800); check('and when going back to plan', await ev("['w', 'h'].every(k => document.querySelector('#fs-' + k).style.display === 'none')")); await ev("S.theme = 'light'; applyTheme(); enter3D()"); await settle(1800)
            await fresh(); await ev('__cam({ ph: 0.6, d: 48 })'); await face('6, 4, 13.5'); await act('fTool', 'circle'); await pen('6, 4, 13.5', '8, 4, 13.5'); await settle(); await key('r', '1.5'); r = await ev("faceArea(faceEd.regions[faceEd.sel])"); check('a circle takes a typed radius', abs(r - 7.057) < 0.02, r); await act('fDone')
            # 2. A finger on the face
            await fresh(); await ev('(() => { S.pencilOnly = true; })()'); await face('6, 8, 6.7'); th = await ev('T.cam.th'); await ev("__drag('touch', __at(4, 8, 6), (q => [q[0] + 120, q[1]])(__at(4, 8, 6)))"); await settle(); check('a finger on the face turns the model and draws nothing', abs(await ev('T.cam.th') - th) > 0.3 and await ev('faceEd && !faceEd.regions.some(r => r.band === undefined)'))
            await tap('6, 8, 2', 'touch'); await settle(); check('a finger tap still picks a floor', await ev('faceEd.regions[faceEd.sel].band') == 0)
            await ev('(() => { S.pencilOnly = false; __cam(); })()'); await ev("__drag('touch', __at(2, 8, 5.5), __at(5, 8, 7.5))"); await settle(); check('with that off, a finger draws', await ev('faceEd.regions.some(r => r.band === undefined)')); await ev('(() => { S.pencilOnly = true; })()'); await act('fDone')
            # 3. Split
            await fresh(); await face('6, 8, 6.7'); await act('fTool', 'line'); await pen('5, 8, 1', '5, 8, 12'); await settle(); await shot('5-line'); check('a line offers to split the block', await pg.locator('#hp [data-act=fSplit]').count() == 1)
            await act('fSplit'); await settle(); v = sorted(await vol()); check('split upright: 5 and 7 m wide', near(v, [40 * 13.5, 56 * 13.5]), v); n = await ev("blocks().map(b => b.name)"); check('each has its own name', len(set(n)) == 2, n)
            await ev("(() => { const b = blocks()[1]; P.blocks = blocks().map(k => k === b ? mapBlock(b, { a: 1, b: 0, c: 0, d: 1, e: 3 * PXM, f: 0 }) : k); build3D(); })()"); await settle(); await shot('6-split'); await ev('undo()'); await settle(); check('undo makes it one again', near(await vol(), [V]), await vol())
            await fresh(); await face('6, 8, 6.7'); await act('fTool', 'line'); await pen('2, 8, 4.6', '10, 8, 4.6'); await settle(); await act('fSplit'); await settle(); q = await ev("blocks().map(b => [floorsOf(b), b.h, zOf(b)])"); check('split level at the first floor line: 1 floor and 2 floors', q == [[1, 4.5, 0], [2, 9, 4.5]], q)
            # Join, cut, overlap from a selection
            pair = "[__mk('1', 0, 0, 12, 8, 3), __mk('2', 8, 4, 10, 9, 2)]"; I = 16 * 9; B = 90 * 9
            for how, want in [('join', [V + B - I]), ('cut', [V - I]), ('both', [I])]:
                await fresh(pair); await ev("(() => { sel = { sheet: P.sheets[0].id, ids: new Set(), blocks: new Set(['1', '2']), loop: [[0,0],[1,0],[1,1]], dx: 0, dy: 0, rot: 0 }; sel.pv = selCentre(); $('#selbar').classList.add('open'); renderSelbar(); build3D(); })()"); await settle()
                if how == 'join': await shot('7-pair')
                check(f'two blocks picked: "{how}" is offered', await pg.locator(f'#selbar [data-act=selJoin][data-v={how}]').count() == 1)
                await pg.evaluate(f"() => document.querySelector('#selbar [data-act=selJoin][data-v={how}]').click()"); await settle(500); check(how + ' gives the right volume', near(await vol(), want), (await vol(), want)); await shot('8-' + how)
                await ev('undo()'); await settle(); check(how + ' undone: both back', near(await vol(), [V, B]), await vol()); await ev('redo()'); await settle(); check(how + ' redone', near(await vol(), want), await vol())
            # 4. Saved
            v = await vol(); await ev('saveNow()'); await settle(800); await start(); check('still there after a reload', near(await vol(), v), (await vol(), v)); check('no page errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
