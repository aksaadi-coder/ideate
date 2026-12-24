"""Smart snapping (0.9.23): what is moved or drawn lines up with what is around it, and the magnet in the top bar turns that
on and off. Real drags in plan and 3D. Usage: ui_snap.py. Pictures: /tmp/sn_*.png."""
import asyncio, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8829
HOOK = """window.__scene = async (rects, o) => { o = o || {}; if (v3d) { exit3D(); camFromPlan(); } clearSel(); blkSel = faceSel = faceEd = null; P.sheets.length = 1; P.active = P.sheets[0].id; P.blocks = []; H.length = 0; F = []; V.z = 1.5; V.x = 60; V.y = 90; S.dims = false; S.gridSnap = false;
  const r = (o.turn || 0) * Math.PI / 180, c = Math.cos(r), s = Math.sin(r), T0 = q => [(q[0] * c - q[1] * s) * PXM, (q[0] * s + q[1] * c) * PXM], corners = ([x, y, w, h]) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]].map(T0);
  P.sheets[0].strokes = []; rects.forEach((k, i) => { const id = 'ABCDEFGH'[i] || 'X' + i;
    if (o.blocks) { P.blocks.push({ id, name: 'Block ' + (i + 1), sheet: P.sheets[0].id, pts: corners(k), h: k[4] || 6, tf: 3, gf: 3, z: 0, free: true }); return; }
    const st = o.loose ? corners(k).map((a, j, l) => preciseStroke({ type: 'line', pts: [a, l[(j + 1) % 4]] })) : [preciseStroke(r ? { type: 'poly', closed: true, pts: corners(k) } : { type: 'rect', pts: [T0([k[0], k[1]]), T0([k[0] + k[2], k[1] + k[3]])] })]; st.forEach((q, j) => { q.id = id + j; }); P.sheets[0].strokes.push(...st); });
  build3D(); viewChanged(); renderTop(); if (o.in3d) { await enter3D(); T.cam.th = .5; T.cam.ph = .8; placeCamera(); render3D(); } tool = 'cutter'; renderRail(); };
window.__pick = id => { const bl = P.blocks.some(b => b.id === id); sel = { sheet: P.active, ids: new Set(P.sheets[0].strokes.filter(s => s.id[0] === id).map(s => s.id)), blocks: new Set(bl ? [id] : []), dx: 0, dy: 0, rot: 0, loop: null, mode: 'inside', xf: true, lines: false }; sel.pv = selCentre(); renderSelbar(); renderRail(); if (T) build3D(); need(); };
window.__box = () => { const l = selStrokes().flatMap(ptsOfLine), x = l.map(q => q[0]), y = l.map(q => q[1]); return [Math.min(...x), Math.min(...y), Math.max(...x), Math.max(...y)].map((v, i) => (v + (i % 2 ? sel.dy : sel.dx)) / PXM); };
window.__along = (id, t) => { const a = t * Math.PI / 180, b = P.blocks.find(b => b.id === id), l = b.pts, u = l.map(q => (q[0] * Math.cos(a) + q[1] * Math.sin(a)) / PXM), v = l.map(q => (-q[0] * Math.sin(a) + q[1] * Math.cos(a)) / PXM); return [Math.min(...u), Math.min(...v), Math.max(...u), Math.max(...v)]; };
window.__scr = (x, y) => [x * PXM * V.z + V.x, y * PXM * V.z + V.y];
window.__at = (x, y, z) => project3(toV(T.THREE, x * PXM, y * PXM, z)).slice(0, 2);
window.__mark = k => { const m = gizMarks().find(q => q.kind === k); return m && m.c; };
window.__ways = () => gizWays().map(k => [k, dialDir(k)]);
window.__g = () => guides && { n: guides.lines.length, gaps: guides.gaps.map(g => +g[2].toFixed(4)), svg: document.querySelectorAll('#giz .gd').length, tags: [...document.querySelectorAll('#giz .gt')].map(t => t.textContent) };
window.__last = () => { const g = activeSheet().strokes.at(-1).g; return g.pts.map(q => q.map(v => v / PXM)); };
window.__draw = t => { S.mode = 'precise'; S.shape = t; tool = 'shape'; clearSel(); renderRail(); };
window.__S = () => S.smart; window.__GS = () => S.gridSnap; window.__H = () => H.length; window.__undo = () => undo(); window.__base = id => baseOf(P.blocks.find(b => b.id === id)); window.__three = () => v3d;
window.__cost = () => { smartStart(); const t = performance.now(); smart = smartStart(); const a = performance.now(); for (let i = 0; i < 100; i++) smartFit([.3 + i / 100, .2], .2, [true, true]); const b = performance.now(); smartEnd(); return [a - t, (b - a) / 100]; };
"""
near = lambda a, b, e=1e-6: abs(a - b) < e
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'; assert src.count(mk) == 1
    open(os.path.join(SITE, 'sn.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []; errs = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:600]), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1194, 'height': 834}, device_scale_factor=2); pg.on('pageerror', lambda e: errs.append(str(e))); m = pg.mouse; ev = pg.evaluate
            await pg.goto(f'http://localhost:{PORT}/sn.html'); await pg.wait_for_timeout(1500)
            async def drag(a, c, shot=None, up=True, n=14):
                await m.move(*a); await m.down()
                for i in range(1, n + 1): await m.move(a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n)
                await pg.wait_for_timeout(120)
                if shot: await pg.screenshot(path=f'/tmp/sn_{shot}.png')
                g = await ev('__g()')
                if up: await m.up(); await pg.wait_for_timeout(200)
                return g
            K = 36   # px on screen for a metre in the plan scenes
            async def hand(id, grab, dx, dy, shot=None):   # picks a shape and drags it by metres
                await ev('i => __pick(i)', id); await pg.wait_for_timeout(120); a = await ev('([x,y]) => __scr(x,y)', grab); return await drag(a, (a[0] + dx * K, a[1] + dy * K), shot)
            magnet = pg.locator('#top [data-k=snap]'); lit = lambda: ev("document.querySelector('#top [data-k=snap]').classList.contains('lit')"); shown = lambda k: pg.locator(k).is_visible()
            async def flip(act='smart'): await magnet.click(); await pg.click(f'#snapPop [data-act={act}]'); await magnet.click()
            check('the magnet is on to begin with', await lit() and await ev('__S()'))
            # ---- its menu, which also holds the grid's snapping
            await magnet.click(); check('a tap on the magnet opens its menu and changes nothing', await shown('#snapPop') and await ev('__S()')); r = await ev("[...document.querySelectorAll('#snapPop .tog')].map(t => t.dataset.act)"); check('the menu has both switches', r == ['smart', 'gridSnap'], r)
            await pg.wait_for_timeout(200); await pg.screenshot(path='/tmp/sn_menu.png')
            await pg.click('#snapPop [data-act=smart]'); check('smart snapping off: still lit for the grid', not await ev('__S()') and await lit()); await pg.click('#snapPop [data-act=gridSnap]'); check('both off: the magnet is grey', not await ev('__GS()') and not await lit())
            await pg.screenshot(path='/tmp/sn_menu_off.png'); await pg.click('#snapPop [data-act=gridSnap]'); check('the grid alone lights it', await ev('__GS()') and await lit())
            await pg.click('#top [data-k=grid]'); check('the grid button closes it, and no longer has the snapping switch', await shown('#gridPop') and not await shown('#snapPop') and await pg.locator('#gridPop [data-act=gridSnap]').count() == 0); await pg.screenshot(path='/tmp/sn_grid.png')
            await pg.click('#gridPop [data-v=none]'); check('with no grid there is nothing to light it', not await lit()); await pg.click('#gridPop [data-v=dots]'); await pg.click('#top [data-k=grid]')
            await flip(); check('and back on', await ev('__S()') and not await shown('#snapPop'))
            # ---- plan, by hand
            two = [[4, 3, 6, 4], [14, 8, 5, 3]]
            for loose in (False, True):
                w = 'four lines' if loose else 'a rectangle'
                await ev('([r,o]) => __scene(r,o)', [two, {'loose': loose}]); g = await hand('B', [14.1, 8.1], 1.03, -4.87, None if loose else 'plan_edge'); q = await ev('__box()')
                check(f'{w}: its top catches the other top exactly', near(q[1], 3), q); check(f'{w}: and it stays where it was put across', near(q[0], 15.03, 0.02), q)
                check(f'{w}: the line and the gap show', g and g['n'] >= 1 and g['svg'] == g['n'] and near(g['gaps'][0], q[0] - 10, 0.001), g)
                check(f'{w}: they go when it is let go, as one step', await ev('__g()') is None and await ev('__H()') == 1, await ev('__H()'))
                await ev('__undo()'); await pg.wait_for_timeout(100); await ev("__pick('B')"); q = await ev('__box()'); check(f'{w}: undo puts it back', near(q[0], 14) and near(q[1], 8), q)
            await ev('([r]) => __scene(r)', [two]); await hand('B', [14.1, 8.1], 3.0, -4.42); q = await ev('__box()'); check('middles line up', near((q[1] + q[3]) / 2, 5), q)
            await ev('([r]) => __scene(r)', [two]); await hand('B', [14.1, 8.1], -3.9, -2.0); q = await ev('__box()'); check('it butts up against the other side', near(q[0], 10), q)
            await ev('([r]) => __scene(r)', [two]); g = await hand('B', [14.1, 8.1], 3.0, 3.0); q = await ev('__box()'); check('far from everything it goes where it is put', g is None and near(q[0], 17, 0.02) and near(q[1], 11, 0.02), (g, q))
            row = [[2, 4, 4, 4], [8, 5, 4, 5], [16, 5.5, 3, 3]]
            await ev('([r]) => __scene(r)', [row]); g = await hand('C', [16.1, 5.6], -1.9, 0.02, 'plan_gap'); q = await ev('__box()'); check('the next in a row takes the same gap', near(q[0], 14) and g and g['gaps'].count(2) >= 2, (q, g))
            await ev('([r]) => __scene(r)', [[[2, 4, 4, 4], [16, 5, 4, 5], [8, 5.7, 3, 2]]]); g = await hand('C', [8.1, 5.8], 1.43, 0.0); q = await ev('__box()'); check('between two it finds the middle', near(q[0] - 6, 16 - q[2]) and g and len(g['gaps']) == 2, (q, g))
            # ---- magnet off
            await flip(); check('its switch turns it off', not await ev('__S()'))
            await ev('([r]) => __scene(r)', [two]); g = await hand('B', [14.1, 8.1], 1.03, -4.87); q = await ev('__box()'); check('off: nothing catches', g is None and near(q[1], 3.13, 0.02), (g, q))
            await pg.reload(); await pg.wait_for_timeout(1500); check('off is remembered', not await ev('__S()')); await flip()
            # ---- blocks standing at an angle line up along their own sides
            for t in (0, 7):
                await ev('([r,o]) => __scene(r,o)', [[[6, 3, 6, 4], [15, 5, 5, 3]], {'blocks': True, 'turn': t}]); await ev("__pick('B')"); await pg.wait_for_timeout(120); c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
                gx, gy = 15.1, 5.1; a = await ev('([x,y]) => __scr(x,y)', [gx * c - gy * s, gx * s + gy * c]); dx, dy = 1.0, -1.84; g = await drag(a, (a[0] + (dx * c - dy * s) * K, a[1] + (dx * s + dy * c) * K), f'plan_{t}'); A, B = await ev('t => [__along("A",t), __along("B",t)]', t)
                check(f'blocks turned {t} degrees: tops in line along their own sides', near(B[1], A[1]) and near(B[0], 16, 0.03), (A, B, g))
            # ---- 3D: arrow, square, height
            sc = [[4, 4, 6, 5, 9], [14, 7, 5, 4, 6]]
            async def three(kind, want, off=(0, 0), shot=None):   # drags a mark of the control by want metres (x, y, z) seen from its place
                await ev('([r,o]) => __scene(r,o)', [sc, {'blocks': True, 'in3d': True}]); await pg.wait_for_timeout(900); await ev("__pick('B')"); await pg.wait_for_timeout(300)
                k = None
                for _ in range(40):   # until the camera has settled, however busy the machine
                    was, k = k, await ev('k => __mark(k)', kind)
                    if was and k and math.dist(was, k) < 0.05: break
                    await pg.wait_for_timeout(150)
                p0 = await ev('([x,y,z]) => __at(x,y,z)', [16.5, 9, 3]); p1 = await ev('([x,y,z]) => __at(x,y,z)', [16.5 + want[0], 9 + want[1], 3 + want[2]]); return await drag(k, (k[0] + p1[0] - p0[0], k[1] + p1[1] - p0[1]), shot)
            await ev('([r,o]) => __scene(r,o)', [sc, {'blocks': True, 'in3d': True}]); await pg.wait_for_timeout(900); await ev("__pick('B')"); await pg.wait_for_timeout(300); ways = await ev('__ways()'); ky = next(k for k, d in ways if abs(d[1]) > .9); kx = next(k for k, d in ways if abs(d[0]) > .9)
            g = await three(ky, (0, -3.1, 0), shot='3d_arrow'); B = await ev('__along("B",0)'); check('3D: an arrow stops in line with the other block', (near(B[1], 4) or near(B[3], 9) or near((B[1] + B[3]) / 2, 6.5)) and near(B[0], 14) and g and g['svg'] >= 1, (B, g))
            g = await three('free', (1.0, -3.0, 0), shot='3d_square'); B = await ev('__along("B",0)'); check('3D: the square lines up too', (near(B[1], 4) or near(B[3], 9) or near((B[1] + B[3]) / 2, 6.5)) and g and g['svg'] >= 1, (B, g))
            await three('z', (0, 0, 9.75)); z = await ev('__base("B")'); check('3D: the height still catches the other roof', near(z, 9), z)
            await flip(); g = await three(ky, (0, -3.1, 0)); B = await ev('__along("B",0)'); check('3D, off: the arrow does not catch', g is None and not near(B[1], 4, 0.004), (B, g)); await flip()
            # ---- drawing
            await ev('([r]) => __scene(r)', [[[4, 3, 6, 4]]]); await ev("__draw('rect')"); a, c = await ev('[__scr(13, 3.12), __scr(17, 6.9)]'); await drag(a, c, 'draw'); q = await ev('__last()'); check('a rectangle drawn beside another takes its top and bottom', near(q[0][1], 3) and near(q[1][1], 7), q)
            await flip(); await ev('([r]) => __scene(r)', [[[4, 3, 6, 4]]]); await ev("__draw('rect')"); await drag(a, c); q = await ev('__last()'); check('off: it is drawn where the Pencil goes', near(q[0][1], 3.12, 0.02) and near(q[1][1], 6.9, 0.02), q); await flip()
            # ---- speed in a full drawing
            many = [[2 + (i % 16) * 1.9, 2 + (i // 16) * 1.0, 1.2, 0.6] for i in range(300)]; await ev('([r]) => __scene(r)', [many]); await ev("__pick('A')"); t = await ev('__cost()'); print('      300 shapes: first', round(t[0], 1), 'ms, then', round(t[1], 2), 'ms a frame'); check('quick with 300 shapes', t[0] < 250 and t[1] < 6, t)
            # ---- the bar, on each iPad
            for size in [(1194, 834), (834, 1194), (744, 1133), (820, 1180), (1024, 1366), (694, 834)]:
                await pg.set_viewport_size({'width': size[0], 'height': size[1]}); await pg.wait_for_timeout(200)
                for in3d in (False, True):
                    if (await ev('__three()')) != in3d: await pg.click('#planBtn'); await pg.wait_for_timeout(900)
                    r = await ev("['tl','top','tr'].map(i => { const q = document.getElementById(i).getBoundingClientRect(); return [q.left, q.right]; })"); check(f'{size[0]} wide, {"3D" if in3d else "plan"}: the bar clears the corners', r[0][1] + 4 <= r[1][0] and r[1][1] + 4 <= r[2][0], r)
                await pg.screenshot(path=f'/tmp/sn_bar_{size[0]}.png', clip={'x': 0, 'y': 0, 'width': size[0], 'height': 90})
            check('no errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
