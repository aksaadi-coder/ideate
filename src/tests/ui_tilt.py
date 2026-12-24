"""Interface check for the full move control: the two upright squares, the two tilt arcs, and tilted blocks in the model.
Pictures: /tmp/tl*.png."""
import asyncio, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8811
HOOK = """window.__m = () => { const o = {}; gizMarks().forEach(m => { o[m.kind] = [m.c[0], m.c[1]]; }); const c = gizScreen(gizAt()); o.centre = [c[0], c[1]]; return o; };
window.__b = i => { const b = blocks()[i || 0], f = footOf(b); return { id: b.id, foot: f, z: baseOf(b), h: b.h, low: lowOf(b), top: topOf(b), tilt: b.tilt || null, free: !!b.free, cs: standPts(b), gfa: gfaOf(b), ops: (b.ops || []).length, pts: b.pts.map(q => q.map(v => v / PXM)) }; };
window.__n = () => ({ blocks: blocks().length, h: H.length, f: F.length, strokes: activeSheet().strokes.map(s => s.p[0].slice(0, 2)) });
// The drawn body's own corners in the model, read back from the picture's geometry: [x, y in plan, height], lowest to highest.
window.__mesh = i => { const id = blocks()[i || 0].id, o = T.gBlocks.children.find(k => k.userData.kind === 'block' && k.userData.id === id); o.updateMatrixWorld(true); const p = o.geometry.attributes.position, v = new T.THREE.Vector3(), out = {}; for (let k = 0; k < p.count; k++) { v.fromBufferAttribute(p, k).applyMatrix4(o.matrixWorld); const q = [v.x, v.z, v.y]; out[q.map(x => x.toFixed(2)).join()] = q; } return Object.values(out); };
window.__cand = () => { const sh = activeSheet(), c = closedShapes(sh)[0], n = c.pts.length; return __at([c.pts.reduce((t, q) => t + q[0], 0) / n / PXM, c.pts.reduce((t, q) => t + q[1], 0) / n / PXM, sh.height]); };
window.__pivot = () => gizPivot(); window.__plane = k => gizPlane(k); window.__copies = () => T.gCopy.children.length;
window.__mb = i => moveBlock(blocks()[i || 0].id); window.__cam = o => { Object.assign(T.cam, o); placeCamera(); render3D(); };
window.__at = p => project3(toThree(T.THREE, p)).slice(0, 2);
window.__stand = p => toStand(blocks()[0], p);
window.__roofAt = d => { const b = blocks()[0]; return b.pts.map(q => toStand(b, [q[0] / PXM, q[1] / PXM, baseOf(b) + b.h + d])); }; window.__flip = () => { const b = document.createElement('button'); b.dataset.act = 'selFlip'; b.dataset.v = 'h'; document.body.appendChild(b); b.click(); b.remove(); }; window.__area = () => blockArea(blocks()[0]); window.__roof = () => { const b = blocks()[0], f = footOf(b); return __at(toStand(b, [f[0], f[1], f[2] + b.h])); };
window.__face = () => faceEd && { plane: faceEd.plane, d: faceEd.d, handle: project3(T.gGizmo.position).slice(0, 2), way: project3(toThree(T.THREE, faceAt(...faceCentre(), (faceEd.d || 0) + 2))).slice(0, 2) };
window.__vol = () => { const s = solidOf(blocks()[0]); return s ? s.volume() : null; };
window.__reload = () => { const p = serial(P); load(p); return blocks()[0].tilt || null; };
window.__clash = () => { const g = gizBoxes().filter(k => !k.text); return [...document.querySelectorAll('#dims button')].filter(b => b.style.display !== 'none').map(b => b.getBoundingClientRect()).filter(r => g.some(k => overlaps(k, { x0: r.left, y0: r.top, x1: r.right, y1: r.bottom }))).length; };
window.__dims = () => [...document.querySelectorAll('#dims button')].filter(b => b.style.display !== 'none').map(b => b.textContent);
window.__pick = () => { clearSel(); blkSel = blocks()[0].id; refreshPill(); build3D(); };
"""
async def drag(m, a, b, n=14, up=True):
    await m.move(*a); await m.down()
    for k in range(1, n + 1): await m.move(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n); await asyncio.sleep(0.01)
    if up: await m.up()
near = lambda a, b, t=1e-3: len(a) == len(b) and all(min(math.dist(p, q) for q in b) < t for p in a)
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'
    open(os.path.join(SITE, 'tl.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got))); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            br = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await br.new_page(viewport={'width': 1366, 'height': 1024})
            errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); ev = pg.evaluate
            await pg.goto(f'http://localhost:{PORT}/tl.html'); await pg.wait_for_timeout(1500); m = pg.mouse
            for a, b in [((560, 420), (800, 420)), ((800, 420), (800, 560)), ((800, 560), (560, 560)), ((560, 560), (560, 420))]: await drag(m, a, b)
            await ev("document.getElementById('planBtn').click()"); await pg.wait_for_timeout(2200)
            await m.click(*await ev("__cand()")); await pg.wait_for_timeout(500)
            await pg.click('#hpIn'); await pg.keyboard.type('9'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(600)
            await ev("__mb()"); await ev("__cam({th: 0.6, ph: 1.0, d: 70})"); await pg.wait_for_timeout(600)
            g = await ev("__m()"); check('in 3D the full set shows: 3 arrows, 3 squares, 3 arcs and the dot', len(g) == 11 and all(k in g for k in ['z', 'free', 'sx', 'sy', 'turn', 'tx', 'ty', 'dot']), sorted(g)); await pg.screenshot(path='/tmp/tl1.png')
            b0 = await ev("__b()"); n0 = await ev("__n()")
            check('no Stand upright button on an upright block', not await pg.is_visible('#gizUp'))
            # The upright squares: up and along together, and nothing across. The magnet is off, so the steps show and nothing catches
            await pg.click('#top [data-k=snap]'); await pg.click('#snapPop [data-act=smart]'); await pg.click('#top [data-k=snap]')
            for k in ['sx', 'sy']:
                b1 = await ev("__b()"); g = await ev("__m()"); u, v = await ev(f"__plane('{k}')"); a = g[k]; await drag(m, a, (a[0] + 70, a[1] - 90)); await pg.wait_for_timeout(500); b2 = await ev("__b()")
                d = [b2['foot'][i] - b1['foot'][i] for i in range(3)]; along = d[0] * u[0] + d[1] * u[1]; across = -d[0] * u[1] + d[1] * u[0]
                check(f'the upright square {k} moves it along and up, never across', abs(along) > 0.5 and d[2] > 0.5 and abs(across) < 1e-6, d); check(f'in 0.1 m steps ({k})', all(abs(x * 10 - round(x * 10)) < 1e-6 for x in (along, d[2])), (along, d[2]))
            await pg.click('#top [data-k=snap]'); await pg.click('#snapPop [data-act=smart]'); await pg.click('#top [data-k=snap]')
            g = await ev("__m()"); a = g['sx']; pz = (await ev("__b()"))['z']; q = await ev("[__at(__pivot()), __at([__pivot()[0], __pivot()[1], __pivot()[2] - 1])]"); one = [q[1][i] - q[0][i] for i in (0, 1)]
            await drag(m, a, (a[0] + one[0] * (pz + 0.25), a[1] + one[1] * (pz + 0.25))); await pg.wait_for_timeout(500); check('brought down near the ground, it lands on it', (await ev("__b()"))['z'] == 0, await ev("__b()"))
            for _ in range(3): await pg.click('[data-act=undo]'); await pg.wait_for_timeout(150)
            check('one step back for each', near((await ev("__b()"))['cs'], b0['cs'], 1e-6)); await ev("__mb()"); await pg.wait_for_timeout(400)
            # Tilt by typing
            for k in ['tx', 'ty']:
                b1 = await ev("__b()"); pv = await ev("__pivot()"); g = await ev("__m()"); await m.click(*g[k]); await pg.wait_for_timeout(300); await pg.keyboard.type('30'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500); b2 = await ev("__b()")
                check(f'{k}: typed 30 tilts it', b2['tilt'] is not None and b2['low'] < b1['low'] - 0.1, b2['tilt'])
                check(f'{k}: about the dot, every corner as far from it as before', max(abs(math.dist(x, pv) - math.dist(y, pv)) for x, y in zip(b1['cs'], b2['cs'])) < 2e-3)
                pv2 = await ev("__pivot()"); check(f'{k}: the dot stays put', math.dist(pv, pv2) < 2e-3, (pv, pv2)); check(f'{k}: what is drawn is where it is', near(await ev("__mesh()"), b2['cs'], 0.01) and near(b2['cs'], await ev("__mesh()"), 0.01), (await ev("__mesh()"), b2['cs']))
                check(f'{k}: its floor area stays', abs(b2['gfa'] - b1['gfa']) < 1e-6); check(f'{k}: Stand upright shows', await pg.is_visible('#gizUp')); await pg.screenshot(path=f'/tmp/tl2{k}.png')
                check(f'{k}: sizes keep clear of the control', await ev("__clash()") == 0); await pg.click('[data-act=undo]'); await pg.wait_for_timeout(300); check(f'{k}: undo stands it back', near((await ev("__b()"))['cs'], b1['cs'], 1e-6)); await ev("__mb()"); await pg.wait_for_timeout(300)
            check('the lines stay flat where they were', (await ev("__n()"))['strokes'] == n0['strokes'])
            # Tilt by dragging, and back
            g = await ev("__m()"); c = g['centre']; a = g['tx']; await drag(m, a, (a[0] + 10, a[1] + 120), up=False); await pg.wait_for_timeout(200); live = await ev("__mesh()"); lb = await pg.inner_text('#fdim'); await pg.screenshot(path='/tmp/tl3.png'); await m.up(); await pg.wait_for_timeout(500); b2 = await ev("__b()")
            check('dragging a tilt arc tilts it', b2['tilt'] is not None and '°' in lb, lb); check('it follows the finger while tilting', near(live, b2['cs'], 0.01), (live, b2['cs']))
            # Then every other move, tilted
            for k, val in [('a', '4'), ('z', '3'), ('turn', '40')]:
                b1 = await ev("__b()"); g = await ev("__m()"); kk = next(x for x in g if x in ('a0', 'a2')) if k == 'a' else k; pv = await ev("__pivot()"); await m.click(*g[kk]); await pg.wait_for_timeout(300); await pg.keyboard.type(val); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500); b2 = await ev("__b()")
                rigid = max(abs(math.dist(x, w) - math.dist(y, z)) for x, y in zip(b1['cs'], b2['cs']) for w, z in zip(b1['cs'], b2['cs'])); level = max(abs((y[2] - x[2]) - (3 if k == 'z' else 0)) for x, y in zip(b1['cs'], b2['cs']))
                check(f'tilted, {k} moves it whole and keeps its lean', rigid < 1e-6 and level < 2e-3, (rigid, level)); check(f'tilted, {k}: drawn where it is', near(await ev("__mesh()"), b2['cs'], 0.01))
            await pg.click('#gizLev'); await pg.wait_for_timeout(300); await pg.keyboard.type('0'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400); check('height 0 sets its lowest corner on the ground', abs((await ev("__b()"))['low']) < 2e-3, (await ev("__b()"))['low'])
            await pg.screenshot(path='/tmp/tl4.png')
            check('saved and opened again, it is still tilted', (await ev("__reload()")) == (await ev("__b()"))['tilt'] and (await ev("__b()"))['tilt'] is not None); await pg.wait_for_timeout(500)
            if not await ev("document.body.classList.contains('v3d')"): await ev("document.getElementById('planBtn').click()"); await pg.wait_for_timeout(2200)
            await ev("__mb()"); await ev("__cam({th: 0.6, ph: 1.0, d: 70})"); await pg.wait_for_timeout(500)
            # Mirrored: the same heights, leaning the other way
            b1 = await ev("__b()"); await ev("__flip()"); await pg.wait_for_timeout(500); b2 = await ev("__b()"); x0 = sum(q[0] for q in b1['cs']) / 8; want = [[2 * x0 - q[0], q[1], q[2]] for q in b1['cs']]
            check('mirrored, it leans the other way', near(want, b2['cs'], 0.01), (want, b2['cs'])); check('mirrored: drawn where it is', near(await ev("__mesh()"), b2['cs'], 0.01)); await pg.click('[data-act=undo]'); await pg.wait_for_timeout(300); await ev("__mb()"); await pg.wait_for_timeout(300)
            # A copy, tilted
            await pg.click('#gizCopy'); b1 = await ev("__b()"); g = await ev("__m()"); await drag(m, g['ty'], (g['ty'][0] + 60, g['ty'][1] + 90), up=False); await pg.wait_for_timeout(200); check('while a copy tilts, the original shows', await ev("__copies()") > 0); await m.up(); await pg.wait_for_timeout(400)
            check('Copy leaves the original and tilts a copy', (await ev("__n()"))['blocks'] == 2 and near((await ev("__b(0)"))['cs'], b1['cs'], 1e-6) and not near((await ev("__b(1)"))['cs'], b1['cs'], 0.05)); await pg.click('[data-act=undo]'); await pg.wait_for_timeout(300)
            # Push and pull on a leaning face
            await ev("__pick()"); await pg.wait_for_timeout(500); b1 = await ev("__b()"); check('its height shows', '9.00 m' in await ev("__dims()"), await ev("__dims()")); await pg.screenshot(path='/tmp/tl5.png')
            mid = await ev("__roof()"); await m.click(*mid); await pg.wait_for_timeout(700)
            if not await ev("__face()"): await m.click(*mid); await pg.wait_for_timeout(700)
            f = await ev("__face()"); check('a tap on its leaning roof picks the roof', f and abs(f['plane']['N'][2] - 1) < 1e-6, f)
            if f:
                h, w = f['handle'], f['way']; L = math.dist(h, w); a = (h[0] + (w[0] - h[0]) / L * 45, h[1] + (w[1] - h[1]) / L * 45); await drag(m, a, (a[0] + (w[0] - h[0]) * 1.5, a[1] + (w[1] - h[1]) * 1.5)); await pg.wait_for_timeout(700)
                f = await ev("__face()"); b2 = await ev("__b()"); v = await ev("__vol()"); per = b1['gfa'] and (await ev("__area()")); check('pulled out about 3 m, square to the roof', f and 2 <= f['d'] <= 4 and b2['ops'] == 1 and abs(v - per * (9 + f['d'])) < 0.05 * v, (f, v, per)); await pg.screenshot(path='/tmp/tl6.png')
                ms = await ev("__mesh()"); want = await ev(f"__roofAt({f['d'] if f else 0})"); check('the pulled roof is drawn leaning, where it should be', all(min(math.dist(a, b) for b in ms) < 0.01 for a in want), (want, ms))
                await pg.click('[data-act=fDone]'); await pg.wait_for_timeout(400)
            # Stand it upright again
            await ev("__mb()"); await pg.wait_for_timeout(400); b1 = await ev("__b()"); await pg.click('#gizUp'); await pg.wait_for_timeout(500); b2 = await ev("__b()"); check('Stand upright brings it up on the level its lowest corner was at', b2['tilt'] is None and abs(b2['low'] - b1['low']) < 2e-3 and b2['ops'] == b1['ops'], b2); check('and the button goes', not await pg.is_visible('#gizUp')); await pg.screenshot(path='/tmp/tl7.png')
            # Tilted there and back is upright again
            for val in ['25', '-25']: g = await ev("__m()"); await m.click(*g['tx']); await pg.wait_for_timeout(300); await pg.keyboard.type(val); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
            check('tilted there and back, it is an ordinary block', (await ev("__b()"))['tilt'] is None and near((await ev("__b()"))['cs'], b2['cs'], 2e-3), await ev("__b()"))
            # Lines alone: nothing to tilt. Plan: only what lies flat
            g = await ev("__m()"); await m.click(*g['ty']); await pg.wait_for_timeout(300); await pg.keyboard.type('35'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400); await pg.click('[data-act=selDone]'); await ev("document.getElementById('planBtn').click()"); await pg.wait_for_timeout(1800); await ev("__mb()"); await pg.wait_for_timeout(500)
            g = await ev("__m()"); check('in plan: two arrows, the ground square, one arc', 'turn' in g and 'free' in g and not any(k in g for k in ('tx', 'ty', 'sx', 'sy', 'z')), sorted(g)); await pg.screenshot(path='/tmp/tl8.png')
            check('no page errors', not errs, errs); await br.close()
    finally:
        srv.terminate(); os.remove(os.path.join(SITE, 'tl.html'))
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
sys.exit(asyncio.run(main()))
