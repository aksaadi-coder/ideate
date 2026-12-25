"""Interface check: the push/pull menu never covers the arrow. Builds a block, then picks its roof and a wall from
many camera angles and checks the menu's box against the arrow's box on screen. Pictures: /tmp/fm*.png."""
import asyncio, json, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8796
HOOK = """window.__grect = () => { const g = T.gGizmo; if (!g || !g.visible) return null; g.updateMatrixWorld(true); const bx = new T.THREE.Box3().setFromObject(g); let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const x of [bx.min.x, bx.max.x]) for (const y of [bx.min.y, bx.max.y]) for (const z of [bx.min.z, bx.max.z]) { const p = project3(new T.THREE.Vector3(x, y, z)); x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
  return { x0: x0 - 14, y0: y0 - 14, x1: x1 + 14, y1: y1 + 14 }; };
window.__gz = () => { render3D(); placePill(); const r = __grect(), m = document.getElementById('hp').getBoundingClientRect(); return { g: r && { x0: r.x0 + 14, y0: r.y0 + 14, x1: r.x1 - 14, y1: r.y1 - 14 }, m: { x0: m.left, y0: m.top, x1: m.right, y1: m.bottom }, open: document.getElementById('hp').classList.contains('open'), face: !!faceEd }; };
window.__cam = o => { Object.assign(T.cam, o); placeCamera(); render3D(); };
window.__pick = (p, n, whole) => { build3D(); const mesh = T.gBlocks.children.find(o => o.userData.kind === 'block'); mesh.updateMatrixWorld(true); const THREE = T.THREE;
  const rc = new THREE.Raycaster(toThree(THREE, V3.add(p, V3.mul(n, 40))), toThree(THREE, V3.mul(n, -1)).normalize()), hs = rc.intersectObject(mesh); if (!hs.length) return false;
  faceEd = null; enterFace(blocks()[0], mesh, hs[0]); if (whole) faceEd.sel = -1; build3D(); return true; };
window.__shapeRect = (h) => { const b = blocks()[0], z0 = baseOf(b), ring = b.pts.map(q => [q[0] / PXM, q[1] / PXM]), pts = ring.map(q => [q[0], q[1], z0]).concat(ring.map(q => [q[0], q[1], z0 + h]));
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const p of pts) { const q = project3(toThree(T.THREE, p)); x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); y0 = Math.min(y0, q[1]); y1 = Math.max(y1, q[1]); } return { x0, y0, x1, y1 }; };
window.__pickShape = () => { faceEd = null; const b = blocks()[0]; blkSel = null; faceSel = { sheet: b.sheet, src: 'x', pts: b.pts }; build3D(); };
window.__pickBlock = () => { faceEd = null; faceSel = null; blkSel = blocks()[0].id; build3D(); };
window.__pill = () => { render3D(); placePill(); const m = document.getElementById('hp').getBoundingClientRect(); return { x0: m.left, y0: m.top, x1: m.right, y1: m.bottom, open: document.getElementById('hp').classList.contains('open') }; };
window.__block = () => { P.blocks = [{ id: 'b1', sheet: P.sheets[0].id, src: 't', pts: [[0, 0], [12 * PXM, 0], [12 * PXM, 8 * PXM], [0, 8 * PXM]], clean: true, fit: true, h: 0.1, name: 'Block 1' }]; P.blocks = [withFloors(P.blocks[0], 3)]; build3D(); };
"""
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'
    open(os.path.join(SITE, 'fm.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    bad = []; n = 0
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            for vw, vh in [(1366, 1024), (1024, 1366)]:
                pg = await b.new_page(viewport={'width': vw, 'height': vh})
                errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.goto(f'http://localhost:{PORT}/fm.html'); await pg.wait_for_timeout(1200)
                await pg.evaluate("ensureManifold()"); await pg.evaluate("document.getElementById('planBtn').click()"); await pg.wait_for_timeout(1800)
                await pg.evaluate("__block()")
                for name, pt, nn, whole in [('roof', [6, 4, 13.5], [0, 0, 1], True), ('south wall floor 2', [6, 0, 6.5], [0, -1, 0], False), ('east wall', [12, 4, 6], [1, 0, 0], True)]:
                    for th in [0.0, 0.6, 1.2, 2.4, -0.7]:
                        for ph in [0.5, 0.95, 1.35]:
                            for d in [45, 70]:
                                await pg.evaluate(f"__cam({{th: {th}, ph: {ph}, d: {d}, tx: 6, ty: 6, tz: -4, axo: false, elev: null, two: false}})")
                                ok = await pg.evaluate(f"__pick({json.dumps(pt)}, {json.dumps(nn)}, {str(whole).lower()})")
                                if not ok: continue
                                r = await pg.evaluate("__gz()"); n += 1
                                if not await pg.evaluate("!!document.querySelector('#hp .ftool')"): bad.append((vw, name, 'drawing tools missing from the menu'))
                                g, m = r['g'], r['m']
                                if not r['open'] or not g: bad.append((vw, name, th, ph, d, 'menu or arrow missing')); continue
                                over = not (m['x1'] <= g['x0'] or m['x0'] >= g['x1'] or m['y1'] <= g['y0'] or m['y0'] >= g['y1'])
                                on = g['x1'] > 0 and g['x0'] < vw and g['y1'] > 0 and g['y0'] < vh
                                if over and on: bad.append((vw, name, th, ph, d))
                                if th == 0.6 and ph == 0.95 and d == 45: await pg.screenshot(path=f'/tmp/fm_{vw}_{name.replace(" ", "_")}.png')
                # The height menu for a picked shape and for a block keeps clear of the shape.
                for kind in ['shape', 'block']:
                    for th in [0.0, 0.6, 1.2, 2.4, -0.7]:
                        for ph in [0.5, 0.95, 1.35]:
                            for d in [70, 110]:
                                await pg.evaluate(f"__cam({{th: {th}, ph: {ph}, d: {d}, tx: 6, ty: 6, tz: -4, axo: false, elev: null, two: false}})")
                                await pg.evaluate("__pickShape()" if kind == 'shape' else "__pickBlock()")
                                m = await pg.evaluate("__pill()"); g = await pg.evaluate(f"__shapeRect({0 if kind == 'shape' else 13.5})"); n += 1
                                if not m['open']: bad.append((vw, kind, th, ph, d, 'menu missing')); continue
                                over = not (m['x1'] <= g['x0'] or m['x0'] >= g['x1'] or m['y1'] <= g['y0'] or m['y0'] >= g['y1'])
                                if over: bad.append((vw, kind, th, ph, d))
                                if th == 0.6 and ph == 0.95 and d == 70: await pg.screenshot(path=f'/tmp/fm_{vw}_{kind}.png')
                    await pg.evaluate("faceSel = null; blkSel = null; build3D()")
                if errs: bad.append(('page errors', errs))
                await pg.close()
            await b.close()
    finally:
        srv.terminate(); os.remove(os.path.join(SITE, 'fm.html'))
    print(f'{n - len(bad)}/{n} views: menu clear of what it acts on')
    for x in bad[:12]: print('FAIL', x)
    return 1 if bad else 0
sys.exit(asyncio.run(main()))
