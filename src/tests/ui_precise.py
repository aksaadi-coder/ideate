"""Interface check for precise drawing (0.9): the Sketch / Precise switch, the shape tools, snapping, the size label
and typed sizes, and that precise shapes work with the rest of the app (blocks, moving, the eraser).
Pictures: /tmp/pr*.png."""
import asyncio, json, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8799
HOOK = """window.__P = () => ({ tool, mode: S.mode, shape: S.shape, V: [V.x, V.y, V.z], PXM,
  strokes: activeSheet().strokes.map(s => ({ id: s.id, g: s.g || null, n: s.p.length, p0: s.p[0], crisp: !!s.crisp })), draft: draft && draft.type,
  chip: (() => { const e = document.getElementById('shapeChip'); return e && e.style.display !== 'none' ? { t: e.textContent, r: e.getBoundingClientRect().toJSON() } : null; })(),
  cands: (() => { const used = new Set(blocks().map(b => b.src)); return closedShapes(activeSheet()).filter(c => !used.has(c.src)).length; })() });
window.__clear = () => { activeSheet().strokes = []; P.blocks = []; H.length = 0; lastShape = null; draft = null; need(); };
window.__3d = on => on ? enter3D() : exit3D();
window.__grid = on => { S.gridSnap = on; };
window.__dbg = () => { const s = activeSheet().strokes.slice(-1)[0]; return { g: s.g, tool, cs: closedShapes(activeSheet()).map(c => [Math.round(c.pts[0][0]/PXM*10)/10, Math.round(c.pts[0][1]/PXM*10)/10, c.pts.length]) }; };
window.__dbg2 = (x, y) => { const sh = activeSheet(), w = [x * PXM, y * PXM], c = closedShapes(sh).filter(c => inPoly(w, c.pts)).sort((a, b) => polyArea(a.pts) - polyArea(b.pts))[0]; const bb = q => { const xs = q.map(p => p[0]), ys = q.map(p => p[1]); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; };
  const st = sh.strokes.filter(s => s.g && s.g.type === 'circle').map(s => ({ bb: bb(geoPoints(s.g)), a: polyArea(geoPoints(s.g)) })); return { c: c && { bb: bb(c.pts), a: polyArea(c.pts), n: c.pts.length }, st }; };
window.__blockAt = (x, y) => { const sh = activeSheet(), w = [x * PXM, y * PXM], c = closedShapes(sh).filter(c => inPoly(w, c.pts)).sort((a, b) => polyArea(a.pts) - polyArea(b.pts))[0]; if (!c) return null; faceSel = { sheet: sh.id, src: c.src, pts: c.pts }; const b = blockFromFace(3); return { n: b.pts.length, a: polyAreaM2(b.pts) }; };
window.__h = () => { const k = gizMarks().find(q => q.kind === 'a0'); return k && { X: k.c }; };
"""
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'
    open(os.path.join(SITE, 'pr.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got))); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1366, 'height': 1024}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/pr.html'); await pg.wait_for_timeout(1500); m = pg.mouse
            await pg.evaluate("__clear()")
            st = await pg.evaluate("__P()"); V = st['V']; PX = st['PXM']
            W = lambda x, y: (x * PX * V[2] + V[0], y * PX * V[2] + V[1])   # metres to screen
            async def drag(a, c, n=14, hold=0):
                await m.move(*a); await m.down()
                for k in range(1, n + 1): await m.move(a[0] + (c[0] - a[0]) * k / n, a[1] + (c[1] - a[1]) * k / n)
                if hold: await pg.wait_for_timeout(hold)
                await m.up(); await pg.wait_for_timeout(250)
            async def tap(a): await m.move(*a); await m.down(); await m.up(); await pg.wait_for_timeout(250)
            async def shape(k):
                for _ in range(2):
                    if not await pg.is_visible(f'[data-act=shape][data-v={k}]'): await pg.click('[data-act=shapeBtn]'); await pg.wait_for_timeout(200)
                await pg.click(f'[data-act=shape][data-v={k}]'); await pg.wait_for_timeout(150)
                if await pg.is_visible('#rp.open'): await pg.click('[data-act=shapeBtn]'); await pg.wait_for_timeout(150)
            # The switch
            check('the rail has the Sketch / Precise switch', await pg.is_visible('[data-act=drawMode][data-v=precise]'))
            await pg.click('[data-act=drawMode][data-v=precise]'); await pg.wait_for_timeout(200)
            st = await pg.evaluate("__P()"); check('Precise turns on the shape tools', st['tool'] == 'shape' and st['mode'] == 'precise', st['tool'])
            await pg.click('[data-act=shapeBtn]'); await pg.wait_for_timeout(200)
            check('the shapes pop-out lists all six', await pg.locator('#rp [data-act=shape]').count() == 6)
            await pg.screenshot(path='/tmp/pr1.png')
            await pg.click('[data-act=shape][data-v=rect]'); await pg.wait_for_timeout(150)
            # Rectangle, snapped to the grid, with the size label while drawing
            a, c = W(2.02, 2.03), W(7.97, 6.97)
            await m.move(*a); await m.down()
            for k in range(1, 15): await m.move(a[0] + (c[0] - a[0]) * k / 14, a[1] + (c[1] - a[1]) * k / 14)
            await pg.wait_for_timeout(200); await pg.screenshot(path='/tmp/pr2.png'); await m.up(); await pg.wait_for_timeout(300)
            st = await pg.evaluate("__P()"); r = st['strokes'][-1] if st['strokes'] else None
            if errs: print('ERRS', errs)
            ok = r and r['g'] and r['g']['type'] == 'rect'
            check('a rectangle is drawn as an exact shape', ok, r)
            if ok:
                (x0, y0), (x1, y1) = r['g']['pts']; w_, h_ = abs(x1 - x0) / PX, abs(y1 - y0) / PX
                check('its corners snap to the grid (6 × 5 m)', abs(w_ - 6) < 1e-6 and abs(h_ - 5) < 1e-6, (w_, h_))
            check('the size chip shows under it', st['chip'] and '×' in st['chip']['t'], st['chip'])
            # Type the size: 8 × 5
            await pg.click('#shapeChip [data-k=w]'); await pg.wait_for_timeout(300)
            check('tapping the width opens the number pad for the width', await pg.is_visible('#numpad') and 'Width' in await pg.inner_text('#npT'))
            await pg.keyboard.type('8'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400)
            check('then for the height', await pg.is_visible('#numpad') and 'Height' in await pg.inner_text('#npT'))
            await pg.keyboard.type('5'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400)
            st = await pg.evaluate("__P()"); g = st['strokes'][-1]['g']; (x0, y0), (x1, y1) = g['pts']
            check('typed 8 × 5 m, from the same first corner', abs(abs(x1 - x0) / PX - 8) < 1e-6 and abs(abs(y1 - y0) / PX - 5) < 1e-6 and abs(x0 / PX - 2) < 1e-6, g)
            # 0.9.37: the height number opens the height alone
            await pg.click('#shapeChip [data-k=h]'); await pg.wait_for_timeout(300); t = await pg.inner_text('#npT')
            await pg.keyboard.type('5'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400)
            check('tapping the height opens the height alone', 'Height' in t and not await pg.is_visible('#numpad'), t)
            # 0.9.37: the plan's size chip does not stay on screen in 3D, where it looked like the size of a shape on a face
            before = (await pg.evaluate("__P()"))['chip']
            await pg.evaluate("window.__3d(true)"); await pg.wait_for_timeout(2500); during = (await pg.evaluate("__P()"))['chip']
            await pg.evaluate("window.__3d(false)"); await pg.wait_for_timeout(2000); after = (await pg.evaluate("__P()"))['chip']
            check('the size chip hides in 3D and comes back in plan', before and not during and after, (before, during, after))
            check('the rectangle can be pulled up into a block', st['cands'] >= 1, st['cands'])
            # Line from the rectangle's corner: snaps to the corner, and keeps square
            await shape('line')
            await drag(W(10.05, 7.05), W(16, 7.25))
            st = await pg.evaluate("__P()"); g = st['strokes'][-1]['g']
            check('a line starting near a corner starts on it', g and abs(g['pts'][0][0] / PX - 10) < 1e-6 and abs(g['pts'][0][1] / PX - 7) < 1e-6, g)
            check('a line drawn nearly level is made level', g and abs(g['pts'][1][1] - g['pts'][0][1]) < 1e-6, g)
            # Circle: centre on the line's end, radius typed 2 m
            await shape('circle')
            await drag(W(16.04, 6.98), W(18.3, 7.0))
            st = await pg.evaluate("__P()"); g = st['strokes'][-1]['g']
            check('a circle centres on the end it starts at', g and g['type'] == 'circle' and abs(g['c'][0] / PX - 16) < 1e-6, g)
            await pg.click('#shapeChip'); await pg.wait_for_timeout(300); await pg.keyboard.type('2'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400)
            st = await pg.evaluate("__P()"); g = st['strokes'][-1]['g']; check('its radius typed: 2 m', abs(g['r'] / PX - 2) < 1e-6, g)
            # Polyline: four corners and back to the first closes it
            await shape('poly')
            pts = [W(2, 10), W(6, 10), W(6, 13), W(2, 13)]
            await m.move(*pts[0]); await m.down(); await m.up(); await pg.wait_for_timeout(200)
            for q in pts[1:] + [pts[0]]: await drag(pts[0] if False else q, q, n=2)
            st = await pg.evaluate("__P()"); g = st['strokes'][-1]['g']
            check('a polyline tapped round and back to the start is closed', g and g['type'] == 'poly' and g.get('closed') and len(g['pts']) == 4, g)
            # Arc: chord, then where it passes
            await shape('arc')
            await drag(W(10, 11), W(16, 11)); await tap(W(13, 9))
            st = await pg.evaluate("__P()"); g = st['strokes'][-1]['g']
            check('an arc from its two ends and a point on it', g and g['type'] == 'arc', g)
            # Polygon
            await shape('polygon'); await drag(W(20, 3), W(22, 3))
            st = await pg.evaluate("__P()"); g = st['strokes'][-1]['g']; check('a polygon of 6 sides', g and g['type'] == 'polygon' and g['n'] == 6, g)
            await pg.screenshot(path='/tmp/pr3.png')
            # The selection tool picks the rectangle; typed 3 m along X moves it and its exact shape with it
            await pg.click('[data-act=quick][data-v=cutter]'); await pg.wait_for_timeout(200)
            await tap(W(5, 5)); h = await pg.evaluate("__h()")
            if h:
                await tap(h['X']); await pg.keyboard.type('3'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__P()"); rr = [x for x in st['strokes'] if x['g'] and x['g']['type'] == 'rect']
            check('moving a precise rectangle keeps it exact, moved 3 m', bool(h) and rr and abs(rr[0]['g']['pts'][0][0] / PX - 5) < 1e-6, rr and rr[0]['g'])
            if await pg.is_visible('[data-act=selDone]'): await pg.click('[data-act=selDone]'); await pg.wait_for_timeout(200)
            # A small precise circle pulled up stays round (0.9.3: it used to come out square)
            await shape("circle"); await drag(W(12, 16), W(12.4, 16))
            bk = await pg.evaluate("__blockAt(12, 16)")
            check('a 0.4 m precise circle becomes a round block', bk and bk['n'] >= 48 and abs(bk["a"] - math.pi * 0.16) < 0.01, bk)
            # Back to Sketch: the pens, and freehand lines have no exact shape
            await pg.click('[data-act=drawMode][data-v=sketch]'); await pg.wait_for_timeout(200)
            st = await pg.evaluate("__P()"); check('Sketch brings back the pens', st['tool'] in ('fineliner', 'pencil', 'marker', 'tone') and await pg.is_visible('[data-act=penBtn]'), st['tool'])
            n0 = len(st['strokes']); await drag(W(3, 16), W(9, 17.5), n=20)
            st = await pg.evaluate("__P()"); check('a freehand stroke stays freehand (no exact shape)', len(st['strokes']) == n0 + 1 and not st['strokes'][-1]['g'], st['strokes'][-1])
            pts = [W(16 + 0.4 * math.cos(t * math.pi / 18), 16 + 0.4 * math.sin(t * math.pi / 18)) for t in range(0, 37)]
            await m.move(*pts[0]); await m.down()
            for q in pts[1:]: await m.move(*q)
            await m.up(); await pg.wait_for_timeout(300)
            bk = await pg.evaluate("__blockAt(16, 16)")
            check('a small freehand circle becomes a roundish block, not a square', bk and bk['n'] >= 8, bk)
            check('no errors', not errs, errs)
            await b.close()
    finally:
        srv.terminate()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
