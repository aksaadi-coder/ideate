"""Interface check for moving and turning: draw a rectangle, pull it up, then
 1. Move from the block's menu: drag the along arrow, the across arrow, the centre pad and the ring of the 3D handle;
 2. typed Along / Across / Turn; Copy; With its lines; undo;
 3. the knife in plan takes the block with its lines, and dragging the selection moves both.
Pictures: /tmp/mv*.png."""
import asyncio, json, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8795
HOOK = """window.__st = () => ({ blocks: blocks().map(b => ({ id: b.id, c: b.pts.reduce((t, q) => [t[0] + q[0] / b.pts.length / PXM, t[1] + q[1] / b.pts.length / PXM], [0, 0]), a: polyAreaM2(b.pts), e0: [(b.pts[1][0] - b.pts[0][0]) / PXM, (b.pts[1][1] - b.pts[0][1]) / PXM], free: !!b.free, src: b.src })),
  sel: sel && { n: sel.ids.size, nb: sel.blocks ? sel.blocks.size : 0, xf: !!sel.xf }, h: H.length, strokes: activeSheet().strokes.map(s => s.p.reduce((t, q) => [t[0] + q[0] / s.p.length / PXM, t[1] + q[1] / s.p.length / PXM], [0, 0])) });
window.__handle = () => { const g = T.gXf; if (!g || !g.visible) return null; g.updateMatrixWorld(true); const out = {};
  g.traverse(o => { if (!o.userData.xf) return; const p = new T.THREE.Vector3(); o.getWorldPosition(p); const q = project3(p); (out[o.userData.xf] = out[o.userData.xf] || []).push([q[0], q[1]]); });
  const c = project3(g.position.clone()); out.centre = [c[0], c[1]]; const rq = project3(g.localToWorld(new T.THREE.Vector3(-1.25, 0, 0))); out.ring = [rq[0], rq[1]];
  const ax = selAxes(), m = (dx, dy) => { const p = g.position.clone(); p.x += dx; p.z += dy; const q = project3(p); return [q[0] - c[0], q[1] - c[1]]; };
  out.uDir = m(ax[0][0], ax[0][1]); out.vDir = m(ax[1][0], ax[1][1]); return out; };
window.__bbox = () => { const b = blocks()[0]; const xs = b.pts.map(q => q[0] * V.z + V.x), ys = b.pts.map(q => q[1] * V.z + V.y); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; };
window.__cam = o => { Object.assign(T.cam, o); placeCamera(); render3D(); };
"""
async def line(m, a, b, n=14):
    await m.move(*a); await m.down()
    for k in range(1, n + 1): await m.move(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
    await m.up()
async def drag(m, a, b, n=16):
    await m.move(*a); await m.down()
    for k in range(1, n + 1): await m.move(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n); await asyncio.sleep(0.01)
    await m.up()
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'
    open(os.path.join(SITE, 'mv.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got))); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1366, 'height': 1024})
            errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/mv.html'); await pg.wait_for_timeout(1500); m = pg.mouse
            for a, bb in [((500, 400), (740, 400)), ((740, 400), (740, 560)), ((740, 560), (500, 560)), ((500, 560), (500, 400))]: await line(m, a, bb)
            await pg.evaluate("document.getElementById('planBtn').click()"); await pg.wait_for_timeout(2200)
            for (x, y) in [(640, 470), (683, 512), (600, 450), (700, 520)]:
                await m.click(x, y); await pg.wait_for_timeout(300)
                if await pg.is_visible('#hpIn'): break
            await pg.click('#hpIn'); await pg.keyboard.type('9'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(600)
            s0 = await pg.evaluate("__st()"); A = s0['blocks'][0]['a']; c0 = s0['blocks'][0]['c']
            # Select the block and choose Move
            await pg.evaluate("__cam({th: 0.5, ph: 0.9, d: 60})"); await pg.wait_for_timeout(400)
            for (x, y) in [(683, 470), (683, 520), (640, 470), (700, 500)]:
                await m.click(x, y); await pg.wait_for_timeout(300)
                if await pg.is_visible('[data-act=blkMove]'): break
            check('the block menu has Move', await pg.is_visible('[data-act=blkMove]'))
            await pg.click('[data-act=blkMove]'); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__st()"); check('Move selects the block alone, with the handle on', st['sel'] and st['sel']['nb'] == 1 and st['sel']['n'] == 0 and st['sel']['xf'], st['sel'])
            check('the selection bar says 1 block', '1 block' in await pg.inner_text('#selbar'), await pg.inner_text('#selbar'))
            h = await pg.evaluate("__handle()"); check('the 3D handle is showing', bool(h and h.get('u') and h.get('rot')), h)
            await pg.screenshot(path='/tmp/mv1.png')
            # Drag the along arrow
            hu = h['u'][0]; ud = h['uDir']; L = math.hypot(*ud); ux, uy = ud[0] / L, ud[1] / L
            h0 = (await pg.evaluate("__st()"))['h']
            await drag(m, (hu[0], hu[1]), (hu[0] + ux * 120, hu[1] + uy * 120)); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__st()"); b1 = st['blocks'][0]; e0 = b1['e0']; el = math.hypot(*e0); eu = (e0[0] / el, e0[1] / el)
            d = (b1['c'][0] - c0[0], b1['c'][1] - c0[1]); along = d[0] * eu[0] + d[1] * eu[1]; across = -d[0] * eu[1] + d[1] * eu[0]
            check('dragging the along arrow moves it along its side only', abs(along) > 0.5 and abs(across) < 0.05, (along, across))
            check('in 0.1 m steps', abs(along * 10 - round(along * 10)) < 1e-6, along)
            check('one step in the history', st['h'] == h0 + 1, (h0, st['h']))
            check('area unchanged', abs(b1['a'] - A) < 1e-6, (b1['a'], A))
            check('moved alone, it is let go of its lines', b1['free'], b1)
            c1 = b1['c']
            # Across arrow
            h = await pg.evaluate("__handle()"); hv = h['v'][0]; vd = h['vDir']; L = math.hypot(*vd)
            await drag(m, (hv[0], hv[1]), (hv[0] + vd[0] / L * 90, hv[1] + vd[1] / L * 90)); await pg.wait_for_timeout(500)
            b2 = (await pg.evaluate("__st()"))['blocks'][0]; d = (b2['c'][0] - c1[0], b2['c'][1] - c1[1])
            check('the across arrow moves it across only', abs(d[0] * eu[0] + d[1] * eu[1]) < 0.05 and abs(-d[0] * eu[1] + d[1] * eu[0]) > 0.5, d)
            # Ring: turn
            h = await pg.evaluate("__handle()"); cc = h['centre']; rr = h['ring']
            ang0 = math.atan2(rr[1] - cc[1], rr[0] - cc[0]); R = math.hypot(rr[0] - cc[0], rr[1] - cc[1])
            pts = [(cc[0] + R * math.cos(ang0 + k * 0.06), cc[1] + R * math.sin(ang0 + k * 0.06)) for k in range(0, 14)]
            await m.move(*pts[0]); await m.down()
            for q in pts[1:]: await m.move(*q); await asyncio.sleep(0.01)
            await m.up(); await pg.wait_for_timeout(500)
            b3 = (await pg.evaluate("__st()"))['blocks'][0]; e1 = b3['e0']; turned = math.degrees(math.atan2(e1[1], e1[0]) - math.atan2(e0[1], e0[0]))
            check('the ring turns it', abs(turned) > 5, turned)
            check('turning keeps its centre and area', math.hypot(b3['c'][0] - b2['c'][0], b3['c'][1] - b2['c'][1]) < 0.05 and abs(b3['a'] - A) < 1e-6, (b3['c'], b2['c']))
            await pg.screenshot(path='/tmp/mv2.png')
            # Typed: Along 3 m, Turn back to square
            st = await pg.evaluate("__st()"); cb = st['blocks'][0]['c']; e = st['blocks'][0]['e0']; L = math.hypot(*e)
            await pg.click('[data-xf=u]'); await pg.keyboard.type('3'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
            ca = (await pg.evaluate("__st()"))['blocks'][0]['c']
            check('typing Along 3 m moves it 3 m along its side', abs((ca[0] - cb[0]) * e[0] / L + (ca[1] - cb[1]) * e[1] / L - 3) < 1e-6, ca)
            await pg.click('[data-xf=turn]'); await pg.keyboard.type(str(round(-turned))); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
            e2 = (await pg.evaluate("__st()"))['blocks'][0]['e0']
            check('typing a turn turns it back square', abs(math.degrees(math.atan2(e2[1], e2[0]) - math.atan2(e0[1], e0[0]))) < 1.01, e2)
            # Copy
            await pg.click('[data-act=selCopy]'); await pg.click('[data-xf=v]'); await pg.keyboard.type('20'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(600)
            st = await pg.evaluate("__st()"); check('Copy leaves the original and adds a copy', len(st['blocks']) == 2 and st['sel']['nb'] == 1, len(st['blocks']))
            await pg.screenshot(path='/tmp/mv3.png')
            # Undo all the way to before Move
            for _ in range(st['h'] - h0): await pg.click('[data-act=undo]'); await pg.wait_for_timeout(120)
            st = await pg.evaluate("__st()"); bb = st['blocks']
            check('undo brings it back where it was', len(bb) == 1 and math.hypot(bb[0]['c'][0] - c0[0], bb[0]['c'][1] - c0[1]) < 1e-6, bb)
            # With its lines
            for (x, y) in [(683, 470), (683, 520), (640, 470), (700, 500)]:
                await m.click(x, y); await pg.wait_for_timeout(300)
                if await pg.is_visible('[data-act=blkMove]'): break
            await pg.click('[data-act=blkMove]'); await pg.wait_for_timeout(300); await pg.click('[data-act=selLines]'); await pg.wait_for_timeout(300)
            st = await pg.evaluate("__st()"); check('With its lines takes the 4 lines too', st['sel']['n'] == 4, st['sel'])
            s_before = st['strokes']
            await pg.click('[data-xf=u]'); await pg.keyboard.type('5'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(600)
            st = await pg.evaluate("__st()"); moved = [math.hypot(a[0] - b2_[0], a[1] - b2_[1]) for a, b2_ in zip(st['strokes'], s_before)]
            check('the lines moved 5 m with it', all(abs(x - 5) < 1e-6 for x in moved) and len(moved) == 4, moved)
            check('moved with its lines, it stays tied to them', not st['blocks'][0]['free'], st['blocks'][0])
            await pg.click('[data-act=selDone]'); await pg.wait_for_timeout(300)
            # Knife in plan takes the block with its lines; dragging moves both
            await pg.evaluate("document.getElementById('planBtn').click()"); await pg.wait_for_timeout(1800)
            await pg.click('[data-act=quick][data-v=cutter]'); await pg.wait_for_timeout(200)
            bx = await pg.evaluate("__bbox()")
            pts = [(bx[0] - 50, bx[1] - 50), (bx[2] + 50, bx[1] - 50), (bx[2] + 50, bx[3] + 50), (bx[0] - 50, bx[3] + 50), (bx[0] - 50, bx[1] - 48)]
            await m.move(*pts[0]); await m.down()
            for a_, b_ in zip(pts, pts[1:]):
                for k in range(1, 11): await m.move(a_[0] + (b_[0] - a_[0]) * k / 10, a_[1] + (b_[1] - a_[1]) * k / 10)
            await m.up(); await pg.wait_for_timeout(400)
            st = await pg.evaluate("__st()"); check('the knife takes the block with its lines', st['sel'] and st['sel']['nb'] == 1 and st['sel']['n'] == 4, st['sel'])
            check('the selection bar shows the block', '1 block' in await pg.inner_text('#selbar'), await pg.inner_text('#selbar'))
            cbk = st['blocks'][0]['c']; sbk = st['strokes']; zoom = 1
            mid = ((bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2)
            await drag(m, mid, (mid[0] + 120, mid[1] + 60)); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__st()"); dB = (st['blocks'][0]['c'][0] - cbk[0], st['blocks'][0]['c'][1] - cbk[1]); dS = (st['strokes'][0][0] - sbk[0][0], st['strokes'][0][1] - sbk[0][1])
            check('dragging the selection moves the block and its lines together', math.hypot(*dB) > 1 and abs(dB[0] - dS[0]) < 1e-6 and abs(dB[1] - dS[1]) < 1e-6, (dB, dS))
            await pg.screenshot(path='/tmp/mv4.png')
            check('no page errors', not errs, errs)
            await b.close()
    finally:
        srv.terminate(); os.remove(os.path.join(SITE, 'mv.html'))
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
sys.exit(asyncio.run(main()))
