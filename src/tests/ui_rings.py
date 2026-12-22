"""Shapes inside shapes (0.9.4): three circles one inside another, drawn in Precise.
 1. One tap in 3D on the band between two circles picks that ring (outline less the hole); a double tap picks the
    whole circle. Each ring pulls up as a ring block (its hole stays open); the inner disc is its own shape.
 2. With the selection tool, a tap on a ring picks both its circles.
 3. A ring block is drawn with its hole (roof area = the ring); its solid (when edited) is checked in geom_suite.
Pictures: /tmp/rg*.png."""
import asyncio, json, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8801
HOOK = """window.__P = () => ({ V: [V.x, V.y, V.z], PXM, v3d, face: faceSel && { src: faceSel.src, holes: (faceSel.holes || []).length, a: regionArea(faceSel) }, sel: sel && { n: sel.ids.size }, blocks: blocks().map(b => ({ holes: (b.holes || []).length, a: blockArea(b), vol: solidOf(b) ? solidOf(b).volume() : null })) });
window.__clear = () => { activeSheet().strokes = []; P.blocks = []; H.length = 0; need(); };
window.__circle = (x, y, r) => { const sh = activeSheet(); sh.strokes = sh.strokes.concat([preciseStroke({ type: 'circle', c: [x * PXM, y * PXM], r: r * PXM })]); need(); if (T) build3D(); };
window.__scr = (x, y) => { const q = project3(toV(T.THREE, x * PXM, y * PXM, 0.01)); return [q[0], q[1]]; };
window.__make = h => { const b = blockFromFace(h); recordBlocks(blocks().filter(k => k.id !== b.id)); faceSel = null; build3D(); return b.id; };
window.__lt = () => lastCandTap;
window.__pk = (x, y) => { const h = pick(x, y); return h && { kind: h.kind, src: h.src }; };
window.__V = () => [V.x, V.y, V.z];
window.__sel = () => sel && { n: sel.ids.size, nb: (sel.blocks ? sel.blocks.size : 0) };
window.__cap = id => { let A = 0, top = -1e9; const tris = []; T.gBlocks.traverse(o => { if (!o.isMesh || o.userData.kind !== 'block' || o.userData.id !== id) return; o.updateMatrixWorld(true); const g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry, a = g.attributes.position.array;
  for (let i = 0; i < a.length; i += 9) { const v = [0, 3, 6].map(k => new T.THREE.Vector3(a[i + k], a[i + k + 1], a[i + k + 2]).applyMatrix4(o.matrixWorld)); tris.push(v); v.forEach(p => top = Math.max(top, p.y)); } });
  for (const v of tris) if (v.every(p => Math.abs(p.y - top) < 1e-4)) { const n = new T.THREE.Vector3().subVectors(v[1], v[0]).cross(new T.THREE.Vector3().subVectors(v[2], v[0])); A += n.length() / 2; } return A; };
window.__ids = () => blocks().map(b => b.id);
window.__unmake = () => { P.blocks = []; faceSel = null; build3D(); };
window.__mvol = id => { let v = 0; T.gBlocks.traverse(o => { if (!o.isMesh || o.userData.kind !== 'block' || o.userData.id !== id) return; o.updateMatrixWorld(true); const g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry, a = g.attributes.position.array;
  for (let i = 0; i < a.length; i += 9) { const [p, q, r] = [0, 3, 6].map(k => new T.THREE.Vector3(a[i + k], a[i + k + 1], a[i + k + 2]).applyMatrix4(o.matrixWorld)); v += p.dot(new T.THREE.Vector3().crossVectors(q, r)) / 6; } }); return v; };
window.__ops = () => { const b = blocks()[0]; return (b.ops || []).length; };
"""
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'
    open(os.path.join(SITE, 'rg.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got))); ok or fails.append(name)
    near = lambda a, b, t=0.05: a is not None and abs(a - b) < t
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1366, 'height': 1024}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/rg.html'); await pg.wait_for_timeout(1500); m = pg.mouse
            await pg.evaluate("__clear()"); st0 = (await pg.evaluate("__P()"))["PXM"]
            for r in (4, 2.5, 1): await pg.evaluate(f"__circle(6, 5, {r})")
            await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1800)
            st = await pg.evaluate("__P()"); check('the 3D view is on', st['v3d'], st)
            # A tap on the outer band
            q = await pg.evaluate("__scr(6 + 3.2, 5)"); await m.click(*q); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__P()"); ring = math.pi * (16 - 6.25)
            check('a tap between the outer two circles picks that ring', st['face'] and st['face']['holes'] == 1 and near(st['face']['a'], ring, ring*0.004), st['face'])
            await pg.screenshot(path='/tmp/rg1.png')
            await m.click(*q); await m.click(*q); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__P()"); check('a double tap picks the whole circle', st['face'] and st['face']['holes'] == 0 and near(st['face']['a'], math.pi * 16, 0.1), st['face'])
            await pg.screenshot(path='/tmp/rg2.png')
            await pg.evaluate("__make(0.4)"); await pg.wait_for_timeout(500); st = await pg.evaluate("__P()")
            check('the whole circle pulls up solid (no hole)', len(st['blocks']) == 1 and st['blocks'][0]['holes'] == 0 and near(st['blocks'][0]['a'], math.pi * 16, 0.1), st['blocks'])
            await pg.screenshot(path='/tmp/rg_whole.png'); await pg.evaluate("P.blocks = []; faceSel = null; build3D()") if False else await pg.evaluate("__unmake()")
            await pg.wait_for_timeout(600); await m.click(*q); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__P()"); check('one tap again: back to the ring', st['face'] and st['face']['holes'] == 1, st['face'])
            await pg.evaluate("__make(0.4)"); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__P()"); b0 = st['blocks'][0]
            check('the ring pulls up as a ring block, its hole open', b0['holes'] == 1 and near(b0['a'], ring, ring*0.004), b0)
            # The middle ring and the inner disc are their own shapes
            q2 = await pg.evaluate("__scr(6 + 1.7, 5)"); await m.click(*q2); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__P()"); check('the middle ring is its own shape', st['face'] and st['face']['holes'] == 1 and near(st['face']['a'], math.pi * (6.25 - 1), 0.08), st['face'])
            await pg.wait_for_timeout(600)
            q3 = await pg.evaluate("__scr(6, 5)"); await m.click(*q3); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__P()"); check('the inner disc is its own shape', st['face'] and st['face']['holes'] == 0 and near(st['face']['a'], math.pi, 0.02), st['face'])
            await pg.evaluate("__make(3)"); await pg.wait_for_timeout(600)
            await pg.screenshot(path='/tmp/rg3.png')
            st = await pg.evaluate("__P()")
            check('two blocks: the ring and the inner tower', len(st['blocks']) == 2 and st['blocks'][1]['holes'] == 0, st['blocks'])
            cap = await pg.evaluate("__cap(__ids()[0])"); vol = await pg.evaluate("__mvol(__ids()[0])")
            check('the ring block is closed, its inside walls facing out: volume = ring area x 0.4 m', abs(vol - ring * 0.4) < ring * 0.4 * 0.005, (vol, ring * 0.4))
            check('the ring block is drawn with its hole: roof area = the ring', abs(cap - ring) < ring * 0.004, (cap, ring))
            # 2. In plan, the selection tool: a tap on the middle ring picks its two circles; a double tap the circle and all inside
            await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1500)
            V = await pg.evaluate("__V()"); P = lambda x, y: (x * V[2] * st0 + V[0], y * V[2] * st0 + V[1])
            await pg.click('[data-act=quick][data-v=cutter]'); await pg.wait_for_timeout(200)
            await m.click(*P(6 + 1.7, 5)); await pg.wait_for_timeout(600)
            s1 = await pg.evaluate("__sel()"); check('selection tool: a tap on the middle ring picks its two circles', s1 and s1['n'] == 2, s1)
            await pg.screenshot(path='/tmp/rg4.png')
            if await pg.is_visible('[data-act=selDone]'): await pg.click('[data-act=selDone]'); await pg.wait_for_timeout(700)
            await m.click(*P(6 + 1.7, 5)); await m.click(*P(6 + 1.7, 5)); await pg.wait_for_timeout(600)
            s2 = await pg.evaluate("__sel()"); check('selection tool: a double tap picks the circle and the one inside it', s2 and s2['n'] == 2 and s2['nb'] >= 1, s2)
            await pg.wait_for_timeout(600)
            if await pg.is_visible('[data-act=selDone]'): await pg.click('[data-act=selDone]'); await pg.wait_for_timeout(700)
            await m.click(*P(6, 5)); await pg.wait_for_timeout(600)
            s3 = await pg.evaluate("__sel()"); check('selection tool: a tap on the inner disc picks its circle and its block', s3 and s3['n'] == 1 and s3['nb'] == 1, s3)
            check('no errors', not errs, errs)
            await b.close()
    finally:
        srv.terminate()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
