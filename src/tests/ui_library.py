"""The Library (0.9.48): people, trees and symbols, put down on the plan, in 3D and in a diagram; real heights, standing on
roofs, shadows, picking, moving, rubbing out, saving. Pictures: OUT/*.png."""
import asyncio, io, os, subprocess, sys, time
from PIL import Image
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8919); OUT = os.environ.get('OUT') or '/tmp/lb'
MODEL = """(() => { const c = toWorld(W / 2, Hh / 2), m = (i, x, y, w, d, h) => withFloors({ id: i, sheet: P.sheets[0].id, src: i, free: true, pts: [[x, y], [x + w, y], [x + w, y + d], [x, y + d]].map(q => [c[0] + q[0] * PXM, c[1] + q[1] * PXM]), clean: true, fit: true, h }, h);
  P.north = 0; P.blocks = [m('a', -15, -10, 14, 20, 24), m('b', 4, -8, 18, 12, 9)]; renderAreas(); build3D(); need(); return 1; })()"""
CAM = "JSON.stringify([T.cam.th, T.cam.ph, T.cam.d, T.cam.tx, T.cam.ty, T.cam.tz, T.cam.axo, T.cam.two, T.cam.elev])"
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src; page = 'lb.html'
    open(os.path.join(SITE, page), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:400]), flush=True); ok or fails.append(name)
    near = lambda a, b, t: abs(a - b) <= t
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1106, 'height': 846}, has_touch=True); pg = await ctx.new_page(); pg.set_default_timeout(6000); errs = []; pg.on('pageerror', lambda e: errs.append(e.stack[:300]))
            ev = lambda s: pg.evaluate('s => __in(s)', s); settle = lambda ms=250: pg.wait_for_timeout(ms); shot = lambda n: pg.screenshot(path=f'{OUT}/{n}.png')
            async def start(): await pg.goto(f'http://localhost:{PORT}/{page}'); await pg.wait_for_timeout(1500)
            async def draw(*q, kind='pen', ids=1, el='#stage'):   # one stroke; with ids 2, two fingers side by side
                await pg.evaluate("""async ([q, kind, ids, el]) => { const e = document.querySelector(el), go = (t, x, y, i) => e.dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerId: 40 + i, pointerType: kind, isPrimary: !i, button: 0, buttons: t === 'pointerup' ? 0 : 1, pressure: t === 'pointerup' ? 0 : .5, clientX: x + i * 60, clientY: y }));
                  const all = f => { for (let i = 0; i < ids; i++) f(i); }; all(i => go('pointerdown', q[0][0], q[0][1], i));
                  for (let k = 1; k < q.length; k++) for (let j = 1; j <= 8; j++) all(i => go('pointermove', q[k - 1][0] + (q[k][0] - q[k - 1][0]) * j / 8, q[k - 1][1] + (q[k][1] - q[k - 1][1]) * j / 8, i));
                  all(i => go('pointerup', q[q.length - 1][0], q[q.length - 1][1], i)); }""", [list(q), kind, ids, el]); await settle(150)
            async def panel(k): await pg.click('[data-act=shelfBtn]'); await settle(); await pg.click(f'#rp [data-v="{k}"]'); await settle(120)
            async def cam(s): await ev(f'({s}, render3D(), need(), 1)'); await settle(900)
            last = lambda: ev('activeSheet().strokes.slice(-1)[0]'); count = lambda: ev('activeSheet().strokes.length'); near = lambda a, b, t: abs(a - b) <= t
            at = lambda x, y: ev(f"(() => {{ const c = window.__c = window.__c || toWorld(W / 2, Hh / 2); return [(c[0] + {x} * PXM) * V.z + V.x, (c[1] + {y} * PXM) * V.z + V.y]; }})()")   # metres from the middle, on the plan
            async def up(i=-1, k=.5): return await ev(f"(() => {{ const s = activeSheet().strokes.slice({i})[0], c = midOf(s); return project3(new T.THREE.Vector3(c[0] / PXM, activeSheet().height + zOf(s) + s.w / PXM * {k}, c[1] / PXM)); }})()")   # where it stands on the screen in 3D
            await start(); await ev('(toWorld, window.__c = toWorld(W / 2, Hh / 2), 1)'); await ev(MODEL); await ev("(P.blocks = P.blocks.map(b => withFloors(b, b.id === 'a' ? 6 : 2)), 1)"); A, B = await ev('P.blocks.map(b => b.h)'); await ev("(V.z = .5, V.x = W / 2 - __c[0] * .5, V.y = Hh / 2 - __c[1] * .5, need(), build3D(), 1)"); await settle(500)
            # 1. The panel, and putting things down on the plan
            await pg.click('[data-act=shelfBtn]'); await settle(); check('8 people, 6 trees, 5 symbols in one panel', [await pg.locator(f'#rp [data-v^="{t}:"]').count() for t in ('person', 'tree', 'symbol')] == [8, 6, 5]); await shot('0-panel'); await pg.click('[data-act=shelfBtn]'); check('the button closes it again', not await pg.is_visible('#rp'))
            check('Notes no longer has symbols', await ev("noteTools().join()") == 'text,dimension,arrow')
            await panel('person:woman'); check('picking one closes the panel', not await pg.is_visible('#rp') and await ev('tool') == 'person'); g = await at(0, 20); await draw(g); s = await last(); check('a woman, 1.68 m, on the ground', s['sym'] == 'woman' and near(s['w'], 1.68 * 24, .01) and not s.get('z'), s)
            check('the rail shows her height in metres', '1.68 m' in await pg.inner_text('#rail [data-v=size]'))
            g = await at(-8, 0); await draw(g); s = await last(); check('tapped over the tower: she is on its roof', s.get('z') == A and not s.get('own'), s)
            await panel('tree:shade'); a, b = await at(-20, 22), await at(-15, 22); await draw(a, b); s = await last(); check('drawn 5 m out: a crown 10 m across', near(s['p'][0][0] * 0 + ((s['p'][1][0] - s['p'][0][0]) ** 2 + (s['p'][1][1] - s['p'][0][1]) ** 2) ** .5, 240, 1.5), s)
            await panel('tree:palm'); await draw(await at(16, 18)); s = await last(); check('a palm at its own 9 m', near(s['w'], 216, .01)); await settle(600); await shot('1-plan')
            n = await count(); await ev('undo()'); check('undo takes it off', await count() == n - 1); await ev('redo()'); await settle(300)
            check('they close no shapes and count for no area', await ev("shapeRegions(activeSheet()).length") == 0)
            # 2. Picked, sized, moved
            await ev("(tool = 'cutter', renderRail(), 1)"); await draw(await at(16, 18)); check('a tap picks the palm', await ev("sel && selStrokes().length === 1 && selStrokes()[0].sym") == 'palm'); check('and it is called a tree', '1 tree' in await pg.inner_text('#selbar')); await pg.click('#rail [data-v=size]'); await settle()
            check('its size is a height in metres', 'Height' in await pg.inner_text('#rp') and await pg.input_value('#szN') == '9'); await shot('2-size'); await ev("(() => { const e = document.querySelector('#szN'); e.value = '12'; e.dispatchEvent(new Event('change')); return 1; })()"); s = await last(); check('typed 12: twelve metres', near(s['w'], 288, .01), s)
            await ev("(closePops(), sel.dx = -4 * PXM, sel.dy = -20 * PXM, commitMove(), 1)"); await settle(400); s = await last(); check('moved over the low block: up on its roof', s.get('z') == B, s); await ev("(sel.dx = 4 * PXM, sel.dy = 20 * PXM, commitMove(), 1)"); await settle(400); check('moved off: back on the ground', not (await last()).get('z'))
            await ev("(clearSel(), P.blocks = P.blocks.map(b => b.id === 'a' ? withFloors(b, 8) : b), build3D(), 1)"); check('the tower grows: she goes up with it', await ev("activeSheet().strokes.find(s => zOf(s)).z") == await ev('P.blocks[0].h') > A); await ev("(P.blocks = P.blocks.map(b => b.id === 'a' ? withFloors(b, 6) : b), build3D(), 1)")
            # 3. Standing up in 3D
            await settle(300); seen = await ev("T.gLife.children.filter(o => !o.userData.shade).every(o => [].concat(o.material).every(m => !m.colorWrite) || !o.visible)"); check('under the plan only their shadows show', seen)
            await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1400); await cam('T.cam.d = 95, T.cam.ph = 1.15, T.cam.th = -.5, T.cam.ty = 4'); await shot('3-3d')
            check('they stand in 3D and cast shadows', await ev("T.gLife.children.filter(o => o.castShadow).length") == 4 and await ev("T.gLife.children.filter(o => o.userData.face && o.visible).length") == 2)
            r = await ev("(() => { const o = T.gLife.children.find(o => o.userData.face), c = T.persp.position, d = [c.x - T.cam.tx, c.z - T.cam.tz], l = Math.hypot(...d); return Math.sin(o.rotation.y) * d[0] / l + Math.cos(o.rotation.y) * d[1] / l; })()"); check('people face the camera', r > .9999, r)
            roof = await ev("(() => { const q = P.blocks[1].pts; return project3(new T.THREE.Vector3((q[0][0] + q[2][0]) / 2 / PXM, P.blocks[1].h, (q[0][1] + q[2][1]) / 2 / PXM)); })()")
            await panel('person:man'); await draw(roof[:2], el='#three'); s = await last(); f = await up(k=0); check('a tap on a roof in 3D: standing right there', s['sym'] == 'man' and s.get('z') == B and near(f[0], roof[0], 1) and near(f[1], roof[1], 1), (s, f, roof))
            wall = await ev("(() => { const q = P.blocks[1].pts; return project3(new T.THREE.Vector3((q[2][0] * .4 + q[3][0] * .6) / PXM, 4, q[2][1] / PXM)); })()"); y = await ev('P.blocks[1].pts[2][1]')
            await draw(wall[:2], el='#three'); s = await last(); m = (s['p'][0][1] + s['p'][2][1]) / 2; check('a tap on a wall: at its foot, just in front', not s.get('z') and near(m - y, .6 * 24, .5), (s, y))
            await panel('tree:cypress'); q = await ev("project3(new T.THREE.Vector3(__c[0] / PXM + 12, 0, __c[1] / PXM + 16))"); await draw(q[:2], el='#three'); f = await up(k=0); check('a tap on the ground: planted there', near(f[0], q[0], 1) and near(f[1], q[1], 1), (f, q)); await settle(500); await shot('4-placed')
            # 4. Picked, rubbed out and looped where they stand on the screen
            await ev("(tool = 'cutter', renderRail(), 1)"); q = await up(k=.6); await draw(q[:2], el='#three'); check('a tap on the cypress itself picks it', await ev("sel && selStrokes()[0].sym") == 'cypress'); await settle(300); await shot('5-picked')
            z = await ev("(sel.dz = 5, render3D(), 1)"); await settle(120); check('it follows while it is lifted', near(await ev("T.gLife.children.find(o => o.userData.life === [...sel.ids][0]).position.y"), 5, .01)); await ev('(commitMove(), 1)'); await settle(200); check('lifted by hand, it stays there', (await last()).get('z') == 5 and (await last()).get('own')); await ev('(undo(), 1)'); await settle(300)
            await ev('(clearSel(), 1)'); a, b = await up(k=0), await up(k=1); w = 26; await draw([a[0] - w, a[1] + 12], [a[0] - w, b[1] - 12], [a[0] + w, b[1] - 12], [a[0] + w, a[1] + 12], [a[0] - w + 4, a[1] + 12], el='#three'); check('a loop round the cypress as it is seen picks it alone', await ev("sel && selStrokes().map(s => s.sym).join()") == 'cypress', await ev("sel && selStrokes().map(s => s.sym).join()"))
            await ev("(clearSel(), tool = 'eraser', setPen('eraser', { pr: true }), 1)"); n = await count(); q = await up(k=.6); await draw(q[:2], el='#three'); check('the eraser takes it off by its crown', await count() == n - 1 and not await ev("activeSheet().strokes.some(s => s.sym === 'cypress')")); await ev('undo()'); await settle(300)
            # 5. Layers, line drawing, from above
            await ev("(P.sheets[0].op = .4, fadeBlocks(), render3D(), 1)"); check('a faded layer fades them, without shadows', await ev("T.gLife.children.filter(o => !o.userData.shade).every(o => [].concat(o.material).every(m => m.opacity === .4)) && !T.gLife.children.some(o => o.castShadow)")); await ev("(delete P.sheets[0].op, P.sheets[0].visible = false, build3D(), 1)"); check('hidden with their layer', await ev('T.gLife.children.length') == 0); await ev("(P.sheets[0].visible = true, build3D(), 1)")
            await ev("(T.lineStyle = true, build3D(), 1)"); await settle(400); await shot('6-lines'); await ev("(T.lineStyle = false, build3D(), 1)")
            keep = await ev('JSON.stringify(T.cam)'); await cam("T.cam.elev = 'T'"); await shot('7-top'); check('from straight above, the marks of the plan stand in for people', not await ev("T.gLife.children.some(o => o.userData.face && o.visible)")); await cam(f"T.cam = {keep}")
            # 6. In a diagram: seen from the side, at the size of what stands there
            q = await up(-1, 0); t = await up(-1, 1); tall = q[1] - t[1]; await pg.click('#vcube [data-act=dia]'); await settle(500); await pg.click('[data-act=shelfBtn]'); await settle(); await shot('8-diagram-panel'); await pg.click('#rp [data-v="tree:cypress"]'); await settle(); await draw([q[0] + 40, q[1]]); s = await last()
            check('a cypress beside the cypress: just as tall', s.get('up') and near(s['w'], tall, tall * .04), (s['w'], tall)); check('its foot is where you tapped', near(s['p'][3][1] + 423, q[1], .6), s['p']); await panel('person:kandura'); await draw([300, 700], [300, 500]); s = await last(); check('drawn 200 tall', near(s['w'], 200, .5)); await draw([800, 730]); await panel('tree:shade'); await draw([420, 740], [420, 560]); await shot('9-diagram')
            await ev("(tool = 'cutter', renderRail(), 1)"); await draw([300, 600]); check('and it can be picked there', await ev("sel && selStrokes()[0].sym") == 'kandura'); await pg.click('[data-act=diaDone]'); await settle(600); check('kept with its view', await ev("P.views[0].dg.strokes.length") == 4)
            # 7. Kept, sent out, and quick enough
            await ev('saveNow()'); await settle(300); old = await ev('JSON.stringify(P.sheets)'); await pg.reload(); await pg.wait_for_timeout(1800); check('all there after closing and opening', await ev('JSON.stringify(P.sheets)') == old); check('the picture of the whole drawing works', await ev("thumb().length") > 2000)
            await ev("(S.theme = 'dark', applyTheme(), 1)"); await settle(500); await shot('10-dark-plan'); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1400); await cam('T.cam.d = 95, T.cam.ph = 1.15, T.cam.th = -.5, T.cam.ty = 4'); await pg.click('[data-act=shelfBtn]'); await settle(); await shot('11-dark-3d'); await ev('closePops()')
            ms = await ev("(() => { const sh = activeSheet(), t = sh.strokes.find(s => s.sym === 'shade'); sh.strokes = sh.strokes.concat(Array.from({ length: 150 }, (_, i) => Object.assign(mapStroke(t, { a: 1, b: 0, c: 0, d: 1, e: (i % 15) * 60, f: 300 + Math.floor(i / 15) * 60 }), { id: uid() }))); const t0 = performance.now(); build3D(); return performance.now() - t0; })()"); check('150 trees more: rebuilt in under 0.2 s', ms < 200, ms); await settle(600); await shot('12-many')
            check('no errors', not errs, errs)
    finally: srv.kill(); os.remove(os.path.join(SITE, page))
    print('\n' + ('all passed' if not fails else str(len(fails)) + ' FAILED: ' + '; '.join(fails))); sys.exit(1 if fails else 0)
asyncio.run(main())
