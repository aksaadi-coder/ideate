"""Catching on the model itself (0.9.52): shapes drawn on a face, pushes, pulls and heights come level with the corners, edges and
faces of the blocks, exactly. Starts from Ak's own file, where a pull of 1.7 m left a 2 cm step under the block. Pictures: OUT/*.png."""
import asyncio, json, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8971); OUT = os.environ.get('OUT') or '/tmp/gs'
FIX = os.path.join(HERE, 'fixtures', 'ak_underside_2026-12-26.json')
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src; page = 'gs.html'
    open(os.path.join(SITE, page), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:400]), flush=True); ok or fails.append(name)
    near = lambda a, b, t=1e-6: abs(a - b) <= t
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1106, 'height': 846}); pg.set_default_timeout(6000); errs = []; pg.on('pageerror', lambda e: errs.append(e.stack[:300]))
            ev = lambda s: pg.evaluate('s => __in(s)', s); settle = lambda ms=200: pg.wait_for_timeout(ms); shot = lambda n: pg.screenshot(path=f'{OUT}/{n}.png')
            await pg.goto(f'http://localhost:{PORT}/{page}'); await settle(1500); await ev("ensureManifold().then(() => 1)"); await ev("(S.theme = 'light', S.smart = true, S.pencilOnly = false, applyTheme(), enterUnified(false), 1)"); await settle(500)
            async def cam(x, y, z, th, ph, d): await ev(f"(Object.assign(T.cam, {{ tx: {x}, ty: {z}, tz: {y}, th: {th}, ph: {ph}, d: {d}, elev: null, axo: false, two: false }}), placeCamera(), camNow().updateMatrixWorld(true), T.gBlocks.updateMatrixWorld(true), render3D(), 1)")
            await ev("""(window.__face = (p, n, id) => { const V = V3, THREE = T.THREE; faceEd = blkSel = faceSel = null; build3D(); T.gBlocks.updateMatrixWorld(true); const m = T.gBlocks.children.filter(o => o.userData.kind === 'block' && (!id || o.userData.id === id));
              const h = new THREE.Raycaster(toThree(THREE, V.add(p, V.mul(n, .3))), toThree(THREE, V.mul(n, -1)).normalize()).intersectObjects(m)[0]; if (!h) return false; blkSel = h.object.userData.id; enterFace(blocks().find(b => b.id === blkSel), h.object, h); refreshPill(); return !!faceEd; }, 1)""")
            scr = lambda *q: ev(f"project3(toThree(T.THREE, [{q[0]}, {q[1]}, {q[2]}]))")
            async def drag(a, c, up=True, off=(0, 0)):
                await pg.mouse.move(a[0], a[1]); await pg.mouse.down()
                for i in range(1, 9): await pg.mouse.move(a[0] + (c[0] - a[0]) * i / 8 + off[0], a[1] + (c[1] - a[1]) * i / 8 + off[1])
                if up: await pg.mouse.up()
                await settle(120)
            grab = "(() => { T.gGizmo.updateMatrixWorld(true); return toPlan(T.gGizmo.children.find(o => o.userData.gizmo).getWorldPosition(new T.THREE.Vector3())); })()"
            async def push(v, up=True):   # the arrow dragged by v, metres in the model
                w = await ev(grab); await drag(await scr(*w), await scr(*[w[i] + v[i] for i in range(3)]), up)
            async def typed(i, v): await ev(f"(() => {{ const e = document.querySelector('#{i}'); e.value = '{v}'; e.dispatchEvent(new Event('change')); return 1; }})()")
            vol = lambda i=0: ev(f"volumeOf(blocks()[{i}])"); d = lambda: ev('faceEd.d')
            # 1. Ak's block: the far end of the recess pulled down to the ground
            data = json.dumps(json.load(open(FIX)).get('project', json.load(open(FIX))))
            await ev(f"(window.__ak = {data}, P.sheets = __ak.sheets, P.active = __ak.active, P.walls = [], P.north = 0, P.showFloors = false, P.blocks = __ak.blocks.map(b => Object.assign({{}}, b, {{ ops: b.ops.slice(0, 2) }})), H = [], F = [], 1)")
            Z = 1.7203907225558415; v0 = await vol(); await cam(-6, -4, 1.5, -2.2, 2.0, 15); check('the recess is open from below', await ev(f"__face([-6.6, -7, {Z}], [0, 0, -1])"))
            u = await ev("(() => { const l = faceEd.loops.flat(), at = (x, y) => { const r = V3.sub([x, y, faceEd.plane.o[2]], faceEd.plane.o); return [V3.dot(r, faceEd.plane.U), V3.dot(r, faceEd.plane.V)]; }; return [at(-7, -8), at(-6.2, -6)]; })()")
            await ev(f"(faceEd.regions = [faceShape({{ type: 'rect', a: {json.dumps(u[0])}, b: {json.dumps(u[1])} }})], pickShape(0), build3D(), 1)"); await push([0, 0, -1.67], up=False); await shot('1-pull-down'); check('it says how deep, and shows what it is level with', '1.72' in await pg.inner_text('#fdim') and await ev('faceEd.hold.length') == 1, await pg.inner_text('#fdim')); await pg.mouse.up(); await settle()
            check('pulled 1.67 m: it stops at the ground, 1.72', near(await d(), Z), await d()); v = await vol(); check('and the part is whole again: 2.75 m3 more', near(v - v0, .8 * 2 * Z, 1e-4), v - v0)
            step = "(() => { const g = geoOf(blocks()[0]); return [Math.min(...g.pts.map(p => p[2])), g.pts.filter(p => p[2] > .001 && p[2] < .3).length, g.segs.filter(e => e.every(q => Math.abs(q[2]) < .3) && Math.abs(e[0][0] + 6.2) < .01 && Math.abs(e[1][0] + 6.2) < .01 && Math.max(e[0][1], e[1][1]) < -6.01).length]; })()"
            r = await ev(step); check('no step and no line left under the block', near(r[0], 0) and r[1] == 0 and r[2] == 0, r); await ev("(commitFace(), blkSel = null, build3D(), 1)"); await cam(-6, -4, 1.5, -2.2, 2.0, 18); await shot('2-flush')
            await ev("undo()"); check('one undo step', near(await vol(), v0, 1e-6)); await ev(f"__face([-6.6, -7, {Z}], [0, 0, -1])"); await ev(f"(faceEd.regions = [faceShape({{ type: 'rect', a: {json.dumps(u[0])}, b: {json.dumps(u[1])} }})], pickShape(0), build3D(), 1)"); await typed('fpIn', '1.72'); check('typed as 1.72 it is flush too', near(await d(), Z), await d()); await typed('fpIn', '0.85'); check('a typed 0.85 stays 0.85', near(await d(), .85), await d())
            await typed('fpIn', '1.7'); await push([0, 0, -.1]); check('his own pull of 1.7, picked up again, goes flush', near(await d(), Z), await d()); await ev('(cancelFace(), 1)')
            await ev("(blkSel = faceSel = faceEd = null, P.blocks = __ak.blocks, build3D(), 1)"); r = await ev(step); v = await vol(); check('his file as it was sent: 2 cm of step', r[1] > 0, r); check('the step can be tapped', await ev("__face([-6.6, -7, .0204], [0, 0, -1])")); await ev("(faceEd.sel = -1, build3D(), 1)"); await push([0, 0, -.12]); v = await vol() - v; r = await ev(step); check('one small pull closes it', near(v, 1.6 * (Z - 1.7), 1e-4) and r[1] == 0 and r[2] == 0, (await d(), v, r)); await ev('(cancelFace(), 1)')
            # 2. Drawn on a wall: level with a recess, another block's roof and corners; nothing with the magnet off
            two = """(P.walls = [], blkSel = faceSel = faceEd = null, P.blocks = [{ id: 'a', sheet: P.active, src: 'x', free: true, clean: true, fit: true, name: 'A', h: 9, pts: [[0, 0], [12, 0], [12, 8], [0, 8]].map(q => q.map(v => v * PXM)) },
              { id: 'c', sheet: P.active, src: 'x', free: true, clean: true, fit: true, name: 'C', h: 5.37, pts: [[13.3, 1], [17.3, 1], [17.3, 10.23], [13.3, 10.23]].map(q => q.map(v => v * PXM)) }], H = [], F = [], build3D(), renderAreas(), 1)"""
            await ev(two); await cam(7, 8, 4, .25, 1.35, 24); check('the wall opens', await ev("__face([4, 8, 7], [0, 1, 0], 'a')")); await ev("(faceEd.tool = 'rect', faceEd.regions = [], faceEd.sel = -1, build3D(), 1)")
            uv = "(() => { const g = faceEd.regions[faceEd.sel].shape, w = [g.a, g.b].map(q => faceAt(...q)); return w; })()"
            async def rect(a, c, up=True): await drag(await scr(*a), await scr(*c), up)
            await rect((2.07, 8, 2.1), (6.4, 8, 5.31), up=False); check('while drawing, a line shows what it is level with', await ev("(faceEd.hold || []).some(k => k.p)")); await shot('3-level'); await pg.mouse.up(); await settle(); r = await ev(uv); check("the top is level with the neighbour's roof", near(r[1][2], 5.37), r); check('and the sides stay on the grid', near(r[0][0], 2) and near(r[1][0], 6.4, .11), r)
            await rect((8.4, 8, 2.05), (10.1, 8, 5.3)); r2 = await ev(uv); check('a second one lines up with the first', near(r2[0][2], r[0][2]) and near(r2[1][2], 5.37), r2)
            await rect((6.45, 8, 5.32), (8.35, 8, 7.2)); r3 = await ev(uv); check('and one between them catches their corners', near(r3[0][0], r[1][0]) and near(r3[0][2], 5.37), r3)
            await ev("(S.smart = false, 1)"); await rect((1, 8, 7.5), (3, 8, 5.31)); r = await ev(uv); check('magnet off: only the grid', not near(r[1][2], 5.37, .001), r); await ev("(S.smart = true, 1)")
            await ev("(cancelFace(), 1)"); await ev("__face([4, 8, 7], [0, 1, 0], 'a')"); await ev("(faceEd.tool = 'rect', build3D(), 1)"); await rect((9, 8, 2), (13.3, 10.23, 5.37)); r = await ev(uv); check("dragged past the wall to the neighbour's corner: as high as that", near(r[1][2], 5.37) and near(r[1][0], 12), r)
            # 3. Pushed and pulled level with the neighbour, on straight, turned and hand-drawn outlines, clean each time
            turn = """(window.__two = deg => { const r = deg * Math.PI / 180, t = l => l.map(([x, y]) => [(x * Math.cos(r) - y * Math.sin(r)) * PXM, (x * Math.sin(r) + y * Math.cos(r)) * PXM]), k = { sheet: P.active, src: 'x', free: true, clean: true, fit: true };
              window.__t = (x, y, z) => [x * Math.cos(r) - y * Math.sin(r), x * Math.sin(r) + y * Math.cos(r), z]; blkSel = faceSel = faceEd = null; P.blocks = [Object.assign({ id: 'a', name: 'A', h: 9, pts: t([[0, 0], [12, 0], [12, 8], [0, 8]]) }, k), Object.assign({ id: 'c', name: 'C', h: 5.37, pts: t([[13.3, 1], [17.3, 1], [17.3, 10.23], [13.3, 10.23]]) }, k)]; H = []; F = []; build3D(); return 1; }, 1)"""
            await ev(turn); clean = "(() => { const b = blocks()[0], s = solidOf(b), t = solidTris(s, blockCtx(b)); let bad = 0; for (let i = 0; i < t.nT; i++) if (!t.drop[i] && t.area[i] > 1e-6 && !blockCtx(b).normals.some(n => V3.dot(n, t.nrm[i]) > 1 - 1e-9)) bad++; const p = s.decompose(), n = p.length; p.forEach(x => x.delete()); return [bad, n, s.genus()]; })()"
            for deg in (0, 7, .25, 45):
                T = lambda x, y, z: ev(f"__t({x}, {y}, {z})"); a = deg * 3.141592653589793 / 180
                await ev(f"__two({deg})"); c = await T(8, 8, 4); await cam(*c, .5 - a, 1.2, 34); n = await T(0, 1, 0)
                ok = await ev(f"__face(__t(4, 8, 6), __t(0, 1, 0), 'a')"); await ev("(faceEd.sel = -1, build3D(), 1)"); await push([k * 2.12 for k in n]); check(f'turned {deg}: a wall pulled 2.12 m comes level with the neighbour, 2.23', ok and near(await d(), 2.23), await d()); v = await vol(); r = await ev(clean); check(f'turned {deg}: true volume, one clean piece', near(v, 12 * 10.23 * 9, 1e-3) and r == [0, 1, 0], (v, r))
                await ev('(commitFace(), 1)'); await ev(f"__face(__t(4, 10.23, 6), __t(0, 1, 0), 'a')"); await ev("(faceEd.sel = -1, faceEd.regions = [], build3D(), 1)"); await push([k * -9.15 for k in n]); check(f'turned {deg}: pushed back 9.15 it stops level with its front, 9.23', near(await d(), -9.23), await d()); r = await ev(clean); check(f'turned {deg}: still clean', near(await vol(), 12 * 9, 1e-3) and r == [0, 1, 0], (await vol(), r)); await ev('(commitFace(), 1)')
                await ev(f"__two({deg})"); await cam(*c, .5 - a, 1.0, 34); await ev("__face(__t(4, 4, 9), [0, 0, 1], 'a')"); await ev("(faceEd.sel = -1, build3D(), 1)"); await push([0, 0, -3.55]); check(f"turned {deg}: a roof pushed down stops at the neighbour's, 5.37", near(await d(), 5.37 - 9), await d()); check(f'turned {deg}: true volume', near(await vol(), 96 * 5.37, 1e-3), await vol()); await ev('(commitFace(), 1)')
            await ev("__two(0)"); await cam(8, 8, 4, .5, 1.0, 34); await ev("__face([4, 4, 9], [0, 0, 1], 'a')"); await ev("(faceEd.sel = -1, build3D(), 1)"); await push([0, 0, -4.4]); check('and at its own floor line, 4.5', near(await d(), -4.5), await d()); await ev('(cancelFace(), S.smart = false, 1)'); await ev("__face([4, 4, 9], [0, 0, 1], 'a')"); await ev("(faceEd.sel = -1, build3D(), 1)"); await push([0, 0, -3.55]); check('magnet off: steps of 0.1', near(await d() * 10, round(await d() * 10)), await d()); await ev('(cancelFace(), S.smart = true, 1)')
            # 4. A height dragged level with the neighbour
            await ev("(__two(0), blkSel = 'a', refreshPill(), setHeight('a', 7, true), build3D(), 1)"); await cam(8, 8, 3, .5, 1.2, 40); await settle(); g = await pg.locator('#hpGrip').bounding_box(); k = await ev("(() => { const a = project3(toThree(T.THREE, [6, 4, 7])), b = project3(toThree(T.THREE, [6, 4, 8])); return a[1] - b[1]; })()")
            x, y = g['x'] + g['width'] / 2, g['y'] + g['height'] / 2; await drag((x, y), (x, y + k * 1.55)); check("a height stops level with the neighbour's", near(await ev("blocks()[0].h"), 5.37), await ev("blocks()[0].h"))
            # 5. In an elevation: the corners of a recess and a sloping edge
            await ev(f"(blkSel = faceEd = null, P.blocks = __ak.blocks, P.walls = [], build3D(), goElev('S'), 1)"); await settle(900); m = await ev("[wl.marks.pts.length, wl.marks.slopes.length, preciseSnap([-6 * PXM + 1, -4.0 * PXM + 2], null), preciseSnap([-6.2 * PXM + 3, -1.7203907 * PXM - 2], null)]"); check('an elevation catches on a sloping edge', m[1] >= 2 and m[2]['k'] == 'edge', m); check('and on the corner of a recess', m[3]['k'] == 'corner' and near(m[3]['p'][0], -6.2 * 24, .01), m[3])
            check('no errors in the page', not errs, errs[:3])
    finally:
        srv.terminate(); os.remove(os.path.join(SITE, page))
    print('all passed' if not fails else f'{len(fails)} FAILED: ' + '; '.join(fails)); sys.exit(bool(fails))
asyncio.run(main())
