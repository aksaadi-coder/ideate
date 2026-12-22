"""Offset, Wall, Fillet and Chamfer on precise shapes (0.9.2).
 1. Geometry, worked out in the page: exact sizes and areas for rectangles, circles, an L-shaped polyline and rounded
    rectangles offset in and out.
 2. The interface: pick a precise rectangle, Offset (drag and typed), Wall, Fillet one corner and all, Chamfer.
Pictures: /tmp/se*.png."""
import asyncio, json, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8800
HOOK = """window.__geo = () => {
  const M = PXM, A = g => polyArea(g.type === 'path' ? pathPoints(g) : geoPoints(g)) / (M * M), out = {};
  const rect = { type: 'rect', pts: [[0, 0], [8 * M, 5 * M]] }, W = g => [Math.abs(g.pts[1][0] - g.pts[0][0]) / M, Math.abs(g.pts[1][1] - g.pts[0][1]) / M];
  out.rectOut = W(offsetShape(rect, 0.3 * M, 1)); out.rectIn = W(offsetShape(rect, 0.3 * M, -1));
  out.circ = offsetShape({ type: 'circle', c: [0, 0], r: 2 * M }, 1 * M, 1).r / M;
  const L = { type: 'poly', closed: true, pts: [[0, 0], [6, 0], [6, 3], [3, 3], [3, 6], [0, 6]].map(q => [q[0] * M, q[1] * M]) };
  out.Lout = A(offsetShape(L, 0.5 * M, 1)); out.Lin = A(offsetShape(L, 0.5 * M, -1));
  const Lr = { type: 'poly', closed: true, pts: L.pts.slice().reverse() }; out.LoutRev = A(offsetShape(Lr, 0.5 * M, 1));
  let p = toPath(rect); out.f1 = A(filletCorner(p, 0, 1 * M, false));
  let q = p; for (let i = 3; i >= 0; i--) q = filletCorner(q, i, 1 * M, false); out.f4 = A(q); out.f4out = A(offsetShape(q, 0.5 * M, 1)); out.f4in = A(offsetShape(q, 0.5 * M, -1));
  out.ch = A(filletCorner(p, 0, 1 * M, true)); out.tight = filletCorner(p, 0, 6 * M, false) === null;
  out.line = (() => { const g = offsetShape({ type: 'line', pts: [[0, 0], [5 * M, 0]] }, 1 * M, 1); return [g.pts[0][1] / M, g.pts[1][1] / M]; })();
  return out; };
window.__P = () => ({ V: [V.x, V.y, V.z], PXM, strokes: activeSheet().strokes.map(s => ({ id: s.id, g: s.g || null })), shEd: shEd && { kind: shEd.kind, mode: shEd.mode, d: shEd.d }, sel: sel && sel.ids.size });
window.__clear = () => { activeSheet().strokes = []; P.blocks = []; H.length = 0; need(); };
window.__A = id => { const s = activeSheet().strokes.find(x => x.id === id); return polyArea(s.g.type === 'path' ? pathPoints(s.g) : geoPoints(s.g)) / (PXM * PXM); };
"""
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'
    open(os.path.join(SITE, 'se.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got))); ok or fails.append(name)
    near = lambda a, b, t=1e-6: abs(a - b) < t
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1366, 'height': 1024}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/se.html'); await pg.wait_for_timeout(1500); m = pg.mouse
            g = await pg.evaluate("__geo()")
            check('rectangle 8 × 5 out 0.3 m: 8.6 × 5.6', near(g['rectOut'][0], 8.6) and near(g['rectOut'][1], 5.6), g['rectOut'])
            check('rectangle in 0.3 m: 7.4 × 4.4', near(g['rectIn'][0], 7.4) and near(g['rectIn'][1], 4.4), g['rectIn'])
            check('circle R 2 out 1 m: R 3', near(g['circ'], 3), g['circ'])
            check('L shape out 0.5 m: 40 m² (corners mitred)', near(g['Lout'], 40, 1e-4), g['Lout'])
            check('L shape in 0.5 m: 16 m²', near(g['Lin'], 16, 1e-4), g['Lin'])
            check('the same L drawn the other way round: still out', near(g['LoutRev'], 40, 1e-4), g['LoutRev'])
            k = 1 - math.pi / 4
            check('one corner rounded R 1 m', near(g['f1'], 40 - k, 0.002), g['f1'])
            check('all four rounded R 1 m', near(g['f4'], 40 - 4 * k, 0.005), g['f4'])
            check('rounded rectangle out 0.5 m: corners R 1.5', near(g['f4out'], 54 - 4 * 2.25 * k, 0.01), g['f4out'])
            check('rounded rectangle in 0.5 m: corners R 0.5', near(g['f4in'], 28 - 4 * 0.25 * k, 0.01), g['f4in'])
            check('chamfer 1 m', near(g['ch'], 39.5, 1e-4), g['ch'])
            check('a radius too big for the corner is refused', g['tight'], g['tight'])
            check('a line offset 1 m to its left', near(abs(g['line'][0]), 1) and near(g['line'][0], g['line'][1]), g['line'])
            # The interface
            await pg.evaluate("__clear()"); st = await pg.evaluate("__P()"); V = st['V']; PX = st['PXM']
            W = lambda x, y: (x * PX * V[2] + V[0], y * PX * V[2] + V[1])
            async def drag(a, c, n=12):
                await m.move(*a); await m.down()
                for k_ in range(1, n + 1): await m.move(a[0] + (c[0] - a[0]) * k_ / n, a[1] + (c[1] - a[1]) * k_ / n)
                await m.up(); await pg.wait_for_timeout(250)
            async def tap(a): await m.move(*a); await m.down(); await m.up(); await pg.wait_for_timeout(300)
            async def pick(x, y):
                await pg.click('[data-act=quick][data-v=cutter]'); await pg.wait_for_timeout(150); await tap(W(x, y))
            await pg.click('[data-act=drawMode][data-v=precise]'); await pg.wait_for_timeout(150)
            await pg.click('[data-act=shapeBtn]'); await pg.wait_for_timeout(150); await pg.click('[data-act=shape][data-v=rect]'); await pg.wait_for_timeout(150)
            await drag(W(2, 2), W(10, 7))
            await pick(6, 4.5)
            check('a picked precise rectangle offers Offset and Fillet', await pg.is_visible('[data-act=selOffset]') and await pg.is_visible('[data-act=selFillet]'))
            await pg.click('[data-act=selOffset]'); await pg.wait_for_timeout(200)
            check('Offset opens its bar', await pg.is_visible('#editBar [data-eb=apply]'))
            await drag(W(10.2, 4.5), W(10.9, 4.5), n=8)
            st = await pg.evaluate("__P()"); check('dragging outside sets Out and the distance (snapped to 5 cm)', st['shEd']['mode'] == 'out' and near(st['shEd']['d'], 0.9, 1e-6), st['shEd'])
            await pg.screenshot(path='/tmp/se1.png')
            await pg.click('#editBar [data-eb=val]'); await pg.wait_for_timeout(200); await pg.keyboard.type('0.5'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(300)
            await pg.click('#editBar [data-eb=apply]'); await pg.wait_for_timeout(300)
            st = await pg.evaluate("__P()"); rs = [s['g'] for s in st['strokes'] if s['g'] and s['g']['type'] == 'rect']
            sizes = sorted([round(abs(r['pts'][1][0] - r['pts'][0][0]) / PX, 6) for r in rs])
            check('Apply: the original stays and a 9 × 6 m copy is added', sizes == [8, 9], sizes)
            # Wall on the outer one: two lines at ± 0.15, the outer original gone
            # A tap between the two picks the ring (both lines); a tap right on the outer line picks it alone.
            await pick(1.75, 4.5); st = await pg.evaluate("__P()"); check('a tap between the two rectangles picks both lines (the ring)', st['sel'] == 2, st['sel'])
            await pg.wait_for_timeout(500); await pick(1.5, 4.5); st = await pg.evaluate("__P()"); check('a tap on the outer line picks it alone', st['sel'] == 1, st['sel'])
            await pg.click('[data-act=selOffset]'); await pg.wait_for_timeout(200); await pg.click('#editBar [data-eb=wall]'); await pg.wait_for_timeout(100)
            await pg.click('#editBar [data-eb=val]'); await pg.wait_for_timeout(200); await pg.keyboard.type('0.3'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(300)
            await pg.click('#editBar [data-eb=apply]'); await pg.wait_for_timeout(300)
            st = await pg.evaluate("__P()"); rs = sorted([round(abs(s['g']['pts'][1][0] - s['g']['pts'][0][0]) / PX, 6) for s in st['strokes'] if s['g'] and s['g']['type'] == 'rect'])
            check('Wall 0.3 m on the 9 × 6: lines at 9.3 and 8.7, the 9 m line replaced', rs == [8, 8.7, 9.3], rs)
            await pg.screenshot(path='/tmp/se2.png')
            # Fillet the inner rectangle: one corner, then all
            await pick(6, 4.5)
            await pg.click('[data-act=selFillet]'); await pg.wait_for_timeout(200)
            check('Fillet opens its bar', await pg.is_visible('#editBar [data-eb=all]'))
            await tap(W(2.05, 2.05))
            st = await pg.evaluate("__P()"); ps = [s for s in st['strokes'] if s['g'] and s['g']['type'] == 'path']
            check('tapping a corner rounds it (R 1 m)', len(ps) == 1 and sum(1 for x in ps[0]['g']['b'] if x) == 1 and near(await pg.evaluate(f"__A('{ps[0]['id']}')"), 40 - (1 - math.pi / 4), 0.002), ps and ps[0]['g'])
            await pg.click('#editBar [data-eb=cha]'); await pg.wait_for_timeout(100); await pg.click('#editBar [data-eb=all]'); await pg.wait_for_timeout(300)
            st = await pg.evaluate("__P()"); ps = [s for s in st['strokes'] if s['g'] and s['g']['type'] == 'path']
            check('Chamfer, all corners: the other three cut 1 m', ps and near(await pg.evaluate(f"__A('{ps[0]['id']}')"), 40 - (1 - math.pi / 4) - 1.5, 0.002), ps and ps[0]['g'])
            await pg.click('#editBar [data-eb=done]'); await pg.wait_for_timeout(200)
            await pg.screenshot(path='/tmp/se3.png')
            # Undo steps back one change at a time
            await pg.click('[data-act=undo]'); await pg.wait_for_timeout(200)
            st = await pg.evaluate("__P()"); ps = [s for s in st['strokes'] if s['g'] and s['g']['type'] == 'path']
            check('undo takes back the chamfers only', ps and sum(1 for x in ps[0]['g']['b'] if x) == 1 and len(ps[0]['g']['pts']) == 5, ps and ps[0]['g'])
            check('no errors', not errs, errs)
            await b.close()
    finally:
        srv.terminate()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
