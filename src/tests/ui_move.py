"""Interface check for moving and turning: draw a rectangle, pull it up, then
 1. Move from the block's menu: drag the along arrow, the across arrow, the centre pad and the ring of the 3D handle;
 2. typed Along / Across / Turn; Copy; With its lines; undo;
 3. the lasso in plan takes the block with its lines, and dragging the selection moves both.
Pictures: /tmp/mv*.png."""
import asyncio, json, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8795
HOOK = """window.__st = () => ({ blocks: blocks().map(b => ({ id: b.id, c: b.pts.reduce((t, q) => [t[0] + q[0] / b.pts.length / PXM, t[1] + q[1] / b.pts.length / PXM], [0, 0]), a: polyAreaM2(b.pts), e0: [(b.pts[1][0] - b.pts[0][0]) / PXM, (b.pts[1][1] - b.pts[0][1]) / PXM], free: !!b.free, src: b.src })),
  sel: sel && { n: sel.ids.size, nb: sel.blocks ? sel.blocks.size : 0, xf: !!sel.xf }, h: H.length, strokes: activeSheet().strokes.map(s => s.p.reduce((t, q) => [t[0] + q[0] / s.p.length / PXM, t[1] + q[1] / s.p.length / PXM], [0, 0])) });
window.__handle = () => { const k = gizMarks(); if (!k.length) return null; const o = gizScreen(gizAt()), out = { centre: [o[0], o[1]], ways: gizWays(), dir: {}, rect: dialRect() };
  k.forEach(q => { out[q.kind === 'turn' ? 'ring' : q.kind] = [q.c[0], q.c[1]]; }); out.ways.forEach(w => { out.dir[w] = dialDir(w); });
  if (out.ring) out.ringR = Math.hypot(out.ring[0] - o[0], out.ring[1] - o[1]); return out; };
window.__lift = () => T.gBlocks.children.filter(o => o.userData.kind === 'block').map(o => o.position.y - o.userData.y0);
window.__top = () => { const b = blocks()[0]; return b.pts.map(q => project3(toV(T.THREE, q[0], q[1], baseOf(b) + b.h))); };
window.__pt = i => blocks()[0].pts[i].map(v => v / PXM);
window.__pv = () => sel.pv.map(v => v / PXM);
window.__z = () => blocks().map(b => baseOf(b));
window.__blockRect = () => { const b = blocks()[0], base = baseOf(b), all = []; b.pts.forEach(q => { all.push(project3(toV(T.THREE, q[0], q[1], base))); all.push(project3(toV(T.THREE, q[0], q[1], base + b.h))); }); return { x0: Math.min(...all.map(p => p[0])), y0: Math.min(...all.map(p => p[1])), x1: Math.max(...all.map(p => p[0])), y1: Math.max(...all.map(p => p[1])) }; };
window.__bbox = () => { const b = blocks()[0]; const xs = b.pts.map(q => q[0] * V.z + V.x), ys = b.pts.map(q => q[1] * V.z + V.y); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; };
window.__candPt = () => { const sh = activeSheet(), used = new Set(blocks().filter(b => !b.free).map(b => b.src)), c = closedShapes(sh).find(x => !used.has(x.src)); if (!c) return null; const cx = c.pts.reduce((t, q) => t + q[0], 0) / c.pts.length, cy = c.pts.reduce((t, q) => t + q[1], 0) / c.pts.length; const q = project3(toV(T.THREE, cx, cy, sh.height)); return [q[0], q[1]]; };
window.__uiHit = () => { const r = dialRect(); return [...document.querySelectorAll('.panel, #vcube')].filter(el => el.id !== 'numpad' && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden' && getComputedStyle(el).opacity !== '0').filter(el => { const q = el.getBoundingClientRect(); return q.width > 10 && !(q.right <= r.x0 || q.left >= r.x1 || q.bottom <= r.y0 || q.top >= r.y1); }).length; };
window.__mb = () => moveBlock(blocks()[0].id);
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
            # A second closed shape, lines only
            for a, bb in [((860, 420), (980, 420)), ((980, 420), (980, 520)), ((980, 520), (860, 520)), ((860, 520), (860, 420))]: await line(m, a, bb)
            # The lasso on lines alone gives the dial too
            await pg.click('[data-act=quick][data-v=cutter]'); await pg.wait_for_timeout(200)
            pts = [(830, 390), (1010, 390), (1010, 550), (830, 550), (830, 392)]
            await m.move(*pts[0]); await m.down()
            for a_, b_ in zip(pts, pts[1:]):
                for k in range(1, 11): await m.move(a_[0] + (b_[0] - a_[0]) * k / 10, a_[1] + (b_[1] - a_[1]) * k / 10)
            await m.up(); await pg.wait_for_timeout(400)
            st = await pg.evaluate("__st()"); check('the lasso on lines alone gives the dial', st['sel'] and st['sel']['n'] == 4 and st['sel']['xf'], st['sel'])
            h = await pg.evaluate("__handle()"); check('the dial shows for lines in plan', bool(h and h.get('a0')), h)
            if h:
                sb = st['strokes'][-1]; p_ = h['a0']; cc = h['centre']; d = (p_[0] - cc[0], p_[1] - cc[1]); L = math.hypot(*d)
                await drag(m, (p_[0], p_[1]), (p_[0] + d[0] / L * 100, p_[1] + d[1] / L * 100)); await pg.wait_for_timeout(500)
                sa = (await pg.evaluate("__st()"))['strokes'][-1]
                check('dragging a dial arrow moves the lines', math.hypot(sa[0] - sb[0], sa[1] - sb[1]) > 0.5, (sa, sb))
                await pg.screenshot(path='/tmp/mv7.png')
            await pg.click('[data-act=selDone]'); await pg.wait_for_timeout(200)
            await pg.evaluate("document.querySelector('[data-act=quick]') && document.querySelector('[data-act=quick]').click()")
            await pg.evaluate("document.getElementById('planBtn').click()"); await pg.wait_for_timeout(2200)
            # A picked closed shape has Move too
            cp = await pg.evaluate("__candPt()")
            if cp: await m.click(*cp); await pg.wait_for_timeout(400)
            check('a picked shape has Move in its menu', await pg.is_visible('[data-act=blkMove]'))
            if await pg.is_visible('[data-act=blkMove]'):
                await pg.click('[data-act=blkMove]'); await pg.wait_for_timeout(400)
                st = await pg.evaluate("__st()"); check('Move on a shape takes its 4 lines, with the dial', st['sel'] and st['sel']['n'] == 4 and st['sel']['xf'] and bool(await pg.evaluate("__handle()")), st['sel'])
                await pg.screenshot(path='/tmp/mv8.png')
                await pg.click('[data-act=selDone]'); await pg.wait_for_timeout(300)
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
            h = await pg.evaluate("__handle()"); check('the dial is showing', bool(h and h.get('a0')), h)
            br = await pg.evaluate("__blockRect()"); r_ = h['rect']
            ui = await pg.evaluate("__uiHit()"); check('the dial keeps clear of the panels and view cube', ui == 0, ui)
            check('the control stands on the block, with its up arrow', br['x0'] < h['centre'][0] < br['x1'] and br['y0'] < h['centre'][1] < br['y1'] and 'z' in h and 'free' in h and 'ring' in h, (h, br))
            await pg.screenshot(path='/tmp/mv1.png')
            h0 = (await pg.evaluate("__st()"))['h']
            # Drag each arrow outward: the block moves that way only
            for k in h['ways']:
                h = await pg.evaluate("__handle()"); st = await pg.evaluate("__st()"); cb = st['blocks'][0]['c']
                p = h[k]; cc = h['centre']; d = (p[0] - cc[0], p[1] - cc[1]); L = math.hypot(*d)
                await drag(m, (p[0], p[1]), (p[0] + d[0] / L * 110, p[1] + d[1] / L * 110)); await pg.wait_for_timeout(500)
                st = await pg.evaluate("__st()"); ca = st['blocks'][0]['c']; mv = (ca[0] - cb[0], ca[1] - cb[1]); dw = h['dir'][k]
                along = mv[0] * dw[0] + mv[1] * dw[1]; side = -mv[0] * dw[1] + mv[1] * dw[0]
                check(f'dragging arrow {k} moves it that way only', along > 0.5 and abs(side) < 0.05, (along, side))
                check(f'in 0.1 m steps ({k})', abs(along * 10 - round(along * 10)) < 1e-6, along)
            st = await pg.evaluate("__st()"); b1 = st['blocks'][0]
            check('one step in the history per drag', st['h'] == h0 + 2, (h0, st['h']))
            check('area unchanged', abs(b1['a'] - A) < 1e-6, (b1['a'], A))
            check('moved alone, it is let go of its lines', b1['free'], b1)
            e0 = b1['e0']; b2 = b1
            # Ring: turn
            h = await pg.evaluate("__handle()"); cc = h['centre']; rr = h['ring']
            ang0 = math.atan2(rr[1] - cc[1], rr[0] - cc[0]); R = h['ringR']
            pts = [(cc[0] + R * math.cos(ang0 + k * 0.07), cc[1] + R * math.sin(ang0 + k * 0.07)) for k in range(0, 14)]
            await m.move(*pts[0]); await m.down()
            for q in pts[1:]: await m.move(*q); await asyncio.sleep(0.01)
            hm = await pg.evaluate("__handle()")
            check('while turning, the dial stays where it is', math.hypot(hm['centre'][0] - cc[0], hm['centre'][1] - cc[1]) < 1.5, (hm['centre'], cc))
            await m.up(); await pg.wait_for_timeout(500)
            hm = await pg.evaluate("__handle()")
            check('after turning, the dial is still where it was', math.hypot(hm['centre'][0] - cc[0], hm['centre'][1] - cc[1]) < 1.5, (hm['centre'], cc))
            b3 = (await pg.evaluate("__st()"))['blocks'][0]; e1 = b3['e0']; turned = math.degrees(math.atan2(e1[1], e1[0]) - math.atan2(e0[1], e0[0]))
            check('the arc turns it', abs(turned) > 5, turned)
            check('turning keeps its centre and area', math.hypot(b3['c'][0] - b2['c'][0], b3['c'][1] - b2['c'][1]) < 0.05 and abs(b3['a'] - A) < 1e-6, (b3['c'], b2['c']))
            await pg.screenshot(path='/tmp/mv2.png')
            # Tap an arrow: the pad opens for that way; 3 m
            h = await pg.evaluate("__handle()"); st = await pg.evaluate("__st()"); cb = st['blocks'][0]['c']; dw = h['dir'][h['ways'][0]]
            await m.click(*h[h['ways'][0]]); await pg.wait_for_timeout(300)
            check('tapping an arrow opens the number pad', await pg.is_visible('#numpad'))
            check('the pad says which way', 'Move' in await pg.inner_text('#npT'), await pg.inner_text('#npT'))
            await pg.screenshot(path='/tmp/mv5.png')
            await pg.keyboard.type('3'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
            ca = (await pg.evaluate("__st()"))['blocks'][0]['c']
            check('typing 3 moves it 3 m that way', abs((ca[0] - cb[0]) * dw[0] + (ca[1] - cb[1]) * dw[1] - 3) < 1e-6, ca)
            # Tap the ring: turn back square
            h = await pg.evaluate("__handle()"); await m.click(*h['ring']); await pg.wait_for_timeout(300)
            check('tapping the arc opens the pad for turning', 'Turn' in await pg.inner_text('#npT'))
            await pg.keyboard.type(str(round(-turned))); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
            hm = await pg.evaluate("__handle()")
            check('a typed turn leaves the dial where it is', math.hypot(hm['centre'][0] - h['centre'][0], hm['centre'][1] - h['centre'][1]) < 1.5, (hm['centre'], h['centre']))
            await m.click(*hm['z']); await pg.wait_for_timeout(300)
            check('tapping the up arrow opens the pad for that way', await pg.is_visible('#numpad') and 'Move' in await pg.inner_text('#npT'))
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            if await pg.is_visible('#numpad'): await m.click(20, 600); await pg.wait_for_timeout(300)
            e2 = (await pg.evaluate("__st()"))['blocks'][0]['e0']
            check('typing a turn turns it back square', abs(math.degrees(math.atan2(e2[1], e2[0]) - math.atan2(e0[1], e0[0]))) < 1.01, e2)
            # Up and down: drag, stop at the ground, type the height; undo each
            n0 = (await pg.evaluate("__st()"))['h']; h = await pg.evaluate("__handle()"); c1 = (await pg.evaluate("__st()"))['blocks'][0]['c']; q = h['z']
            await m.move(*q); await m.down()
            for k in range(1, 13): await m.move(q[0], q[1] - k * 8); await asyncio.sleep(0.01)
            await pg.wait_for_timeout(200); y1 = await pg.evaluate("__lift()"); await pg.screenshot(path='/tmp/mv9.png')
            await m.up(); await pg.wait_for_timeout(500); z1 = (await pg.evaluate("__z()"))[0]; c2 = (await pg.evaluate("__st()"))['blocks'][0]
            check('the up arrow lifts it, and only up', z1 > 0.5 and math.dist(c1, c2['c']) < 1e-9 and abs(c2['a'] - A) < 1e-6, (z1, c1, c2))
            check('it follows the finger while it is lifted', y1 and abs(y1[0] - z1) < 1e-6, (y1, z1)); check('in 0.1 m steps (z)', abs(z1 * 10 - round(z1 * 10)) < 1e-6, z1)
            await pg.screenshot(path='/tmp/mv10.png')
            h = await pg.evaluate("__handle()"); q = h['z']; await m.move(*q); await m.down()
            for k in range(1, 13): await m.move(q[0], q[1] + k * 8 + (k == 12) * 3); await asyncio.sleep(0.01)
            await m.up(); await pg.wait_for_timeout(500); z2 = (await pg.evaluate("__z()"))[0]; check('brought down near the ground, it lands on it', z2 == 0, z2)
            await pg.click('#gizLev'); await pg.wait_for_timeout(300); await pg.keyboard.type('4.5'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
            check('typing a height puts it there', (await pg.evaluate("__z()"))[0] == 4.5, await pg.evaluate("__z()")); check('the height shows beside Copy', '+4.5 m' in await pg.inner_text('#gizLev'), await pg.inner_text('#gizLev'))
            check('one step in the history for each', (await pg.evaluate("__st()"))['h'] == n0 + 3, n0)
            await pg.click('[data-act=undo]'); await pg.wait_for_timeout(400); check('undo takes it back to the ground', (await pg.evaluate("__z()"))[0] == 0); await pg.evaluate("__mb()"); await pg.wait_for_timeout(400)
            # The turning point: the dot goes to a corner, and a turn leaves that corner where it is
            h = await pg.evaluate("__handle()"); cn = await pg.evaluate("__top()"); far = min(range(4), key=lambda i: -cn[i][1])
            P0 = await pg.evaluate(f"__pt({far})"); await drag(m, h['dot'], cn[far][:2]); await pg.wait_for_timeout(300)
            pv = await pg.evaluate("__pv()"); check('the dot goes to a corner', math.dist(pv, P0) < 1e-6, (pv, P0)); await pg.screenshot(path='/tmp/mv11.png')
            h = await pg.evaluate("__handle()"); await m.click(*h['ring']); await pg.wait_for_timeout(300); await pg.keyboard.type('30'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
            P1 = await pg.evaluate(f"__pt({far})"); c3 = (await pg.evaluate("__st()"))['blocks'][0]['c']; check('it turns about that corner', math.dist(P0, P1) < 1e-6 and math.dist(c3, c1) > 0.5, (P0, P1))
            await pg.click('[data-act=undo]'); await pg.wait_for_timeout(300); await pg.evaluate("__mb()"); await pg.wait_for_timeout(400)
            # Copy
            await pg.click('[data-act=selCopy]'); h = await pg.evaluate("__handle()"); await m.click(*h[h['ways'][1]]); await pg.wait_for_timeout(300); await pg.keyboard.type('20'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(600)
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
            h = await pg.evaluate("__handle()"); await m.click(*h[h['ways'][0]]); await pg.wait_for_timeout(300); await pg.keyboard.type('5'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(600)
            st = await pg.evaluate("__st()"); moved = [math.hypot(a[0] - b2_[0], a[1] - b2_[1]) for a, b2_ in zip(st['strokes'], s_before)]
            check('the lines moved 5 m with it, and only those', sorted(round(x, 6) for x in moved) == [0, 0, 0, 0, 5, 5, 5, 5], moved)
            check('moved with its lines, it stays tied to them', not st['blocks'][0]['free'], st['blocks'][0])
            await pg.click('[data-act=selDone]'); await pg.wait_for_timeout(300)
            # Lasso in plan takes the block with its lines; dragging moves both
            await pg.evaluate("document.getElementById('planBtn').click()"); await pg.wait_for_timeout(1800)
            await pg.click('[data-act=quick][data-v=cutter]'); await pg.wait_for_timeout(200)
            bx = await pg.evaluate("__bbox()")
            pts = [(bx[0] - 50, bx[1] - 50), (bx[2] + 50, bx[1] - 50), (bx[2] + 50, bx[3] + 50), (bx[0] - 50, bx[3] + 50), (bx[0] - 50, bx[1] - 48)]
            await m.move(*pts[0]); await m.down()
            for a_, b_ in zip(pts, pts[1:]):
                for k in range(1, 11): await m.move(a_[0] + (b_[0] - a_[0]) * k / 10, a_[1] + (b_[1] - a_[1]) * k / 10)
            await m.up(); await pg.wait_for_timeout(400)
            st = await pg.evaluate("__st()"); check('the lasso takes the block with its lines', st['sel'] and st['sel']['nb'] == 1 and st['sel']['n'] == 4, st['sel'])
            check('the selection bar shows the block', '1 block' in await pg.inner_text('#selbar'), await pg.inner_text('#selbar'))
            cbk = st['blocks'][0]['c']; sbk = st['strokes']; zoom = 1
            mid = ((bx[0] + bx[2]) / 2 - 24, (bx[1] + bx[3]) / 2 + 24)   # beside the dot, which has a drag of its own
            await drag(m, mid, (mid[0] + 120, mid[1] + 60)); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__st()"); dB = (st['blocks'][0]['c'][0] - cbk[0], st['blocks'][0]['c'][1] - cbk[1]); dS = (st['strokes'][0][0] - sbk[0][0], st['strokes'][0][1] - sbk[0][1])
            check('dragging the selection moves the block and its lines together', math.hypot(*dB) > 1 and abs(dB[0] - dS[0]) < 1e-6 and abs(dB[1] - dS[1]) < 1e-6, (dB, dS))
            await pg.screenshot(path='/tmp/mv4.png')
            # The dial in plan: Move on a block, then drag an arrow
            await pg.click('[data-act=selDone]'); await pg.wait_for_timeout(300)
            await pg.evaluate("__mb()"); await pg.wait_for_timeout(500)
            h = await pg.evaluate("__handle()"); check('in plan the dial shows too', bool(h and h.get('a0')), h)
            if h:
                st = await pg.evaluate("__st()"); cb = st['blocks'][0]['c']; p_ = h['a0']; cc = h['centre']; d = (p_[0] - cc[0], p_[1] - cc[1]); L = math.hypot(*d)
                await drag(m, (p_[0], p_[1]), (p_[0] + d[0] / L * 100, p_[1] + d[1] / L * 100)); await pg.wait_for_timeout(500)
                ca = (await pg.evaluate("__st()"))['blocks'][0]['c']; dw = h['dir']['a0']
                ui = await pg.evaluate("__uiHit()"); check('in plan the dial keeps clear of the panels', ui == 0, ui)
                check('in plan, dragging an arrow moves it that way', (ca[0] - cb[0]) * dw[0] + (ca[1] - cb[1]) * dw[1] > 0.5, (ca, cb))
                await pg.screenshot(path='/tmp/mv6.png')
                await pg.click('#gizLev'); await pg.wait_for_timeout(300); await pg.keyboard.type('3'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400)
                check('in plan, the height can be typed', (await pg.evaluate("__z()"))[0] == 3, await pg.evaluate("__z()"))
            check('no page errors', not errs, errs)
            await b.close()
    finally:
        srv.terminate(); os.remove(os.path.join(SITE, 'mv.html'))
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
sys.exit(asyncio.run(main()))
