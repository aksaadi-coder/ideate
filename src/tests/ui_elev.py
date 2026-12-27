"""Drawing in the elevations (0.9.51): north, east, south and west take the Pencil as the plan does, a line lies on its wall in
3D, and a closed shape is pulled into a block. Pictures: OUT/*.png."""
import asyncio, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8969); OUT = os.environ.get('OUT') or '/tmp/el'
# A house 12 m wide (x -6 to 6) and 8 deep (y -4 to 4), one floor of 4.5 m.
MODEL = "(P.sheets.forEach(x => x.strokes = []), P.walls = [], P.blocks = [{ id: 'a', sheet: P.active, src: 'x', free: true, clean: true, fit: true, name: 'House', h: 4.5, pts: [[-6, -4], [6, -4], [6, 4], [-6, 4]].map(q => q.map(v => v * PXM)) }], H = [], F = [], faceEd = blkSel = faceSel = null, build3D(), renderAreas(), 1)"
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src; page = 'el.html'
    open(os.path.join(SITE, page), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:400]), flush=True); ok or fails.append(name)
    near = lambda a, b, t=.02: abs(a - b) <= t
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1106, 'height': 846}, has_touch=True); pg = await ctx.new_page(); pg.set_default_timeout(6000); errs = []; pg.on('pageerror', lambda e: errs.append(e.stack[:300]))
            ev = lambda s: pg.evaluate('s => __in(s)', s); settle = lambda ms=250: pg.wait_for_timeout(ms); shot = lambda n: pg.screenshot(path=f'{OUT}/{n}.png')
            async def draw(*q, kind='pen', ids=1):   # one stroke with the Pencil or a finger, on whatever is under it
                await pg.evaluate("""async ([q, kind, ids]) => { const e = document.elementFromPoint(q[0][0], q[0][1]), go = (t, x, y, i) => { const d = t === 'pointerdown' ? e : document.elementFromPoint(x, y) || e; d.dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerId: 40 + i, pointerType: kind, isPrimary: !i, button: 0, buttons: t === 'pointerup' ? 0 : 1, pressure: t === 'pointerup' ? 0 : .5, clientX: x + i * 60, clientY: y })); };
                  const all = f => { for (let i = 0; i < ids; i++) f(i); }; all(i => go('pointerdown', q[0][0], q[0][1], i));
                  for (let k = 1; k < q.length; k++) for (let j = 1; j <= 8; j++) all(i => go('pointermove', q[k - 1][0] + (q[k][0] - q[k - 1][0]) * j / 8, q[k - 1][1] + (q[k][1] - q[k - 1][1]) * j / 8, i));
                  all(i => go('pointerup', q[q.length - 1][0], q[q.length - 1][1], i)); }""", [list(q), kind, ids]); await settle(180)
            async def typed(i, v): await ev(f"(() => {{ const e = document.querySelector('#{i}'); e.value = '{v}'; e.dispatchEvent(new Event('change')); return 1; }})()")
            async def elev(k): await ev(f"(goElev('{k}'), 1)"); await settle(900)
            at = lambda u, h: ev(f"scr([{u} * PXM, {-h} * PXM])")   # metres along the view and up, on the screen
            p3 = lambda x, y, z: ev(f"project3(new T.THREE.Vector3({x}, {z}, {y}))")
            async def precise(shape): await ev(f"(S.mode = 'precise', S.shape = '{shape}', tool = 'shape', S.gridSnap = false, renderRail(), 1)")
            async def start(): await pg.goto(f'http://localhost:{PORT}/{page}'); await pg.wait_for_timeout(1500); await ev("ensureManifold().then(() => 1)")
            async def look(th=.6, ph=1.15): await ev(f"(leaveElev(), Object.assign(T.cam, {{ th: {th}, ph: {ph}, elev: null }}), sheets3Update(), render3D(), 1)"); await settle(500)
            vol = lambda i=-1: ev(f"volumeOf(blocks().slice({i})[0])")
            await start(); await ev(MODEL); await ev("(S.theme = 'light', applyTheme(), enterUnified(false), 1)"); await settle(500)
            # 1. Each elevation opens for drawing, and the ink lands under the Pencil, on the wall that faces you
            for k, (x, y) in dict(S=(0, 4), N=(0, -4), E=(6, 0), W=(-6, 0)).items():
                await elev(k); check(k + ': open for drawing, and named', await ev('!!wl && !v3d') and 'elevation' in await pg.inner_text('#elevTag'))
                await ev("(S.mode = 'sketch', tool = 'fineliner', renderRail(), 1)"); a, c = await at(-1, 1), await at(2, 3); await draw(a, c); s = await ev('wl.sh.strokes[0]')
                check(k + ': the ink is where the Pencil went', near(s['p'][0][0], -24, 1) and near(s['p'][-1][1], -72, 2), s['p'][-1]); w = await ev("wallAt(wl.th, 0, 0, zOf(wl.sh.strokes[0]))"); check(k + ': on that wall', near(w[0], x, .001) and near(w[1], y, .001), w)
                q = await ev("(() => { const s = wl.sh.strokes[0].p[0], w = wallAt(wl.th, s[0], s[1], wl.z); return asReal(() => project3(toThree(T.THREE, w))); })()"); check(k + ': the drawing and the model lie together', near(q[0], a[0], 1) and near(q[1], a[1], 1), (q, a))
            await shot('1-west'); check('nothing went on the plan', await ev('P.sheets[0].id === wl.sh.id && wl.real.sheets.every(s => !s.strokes.length)'))
            # 2. Undo reaches through the elevations, and redo
            await ev('undo()'); check('undo takes the last line off', await ev('wl.sh.strokes.length') == 0); await ev('undo()'); check('and one in another elevation', await ev("P.walls.filter(w => w.strokes.length).length") == 2); await ev('(redo(), redo(), 1)'); check('redo brings them back', await ev("P.walls.filter(w => w.strokes.length).length") == 4)
            await look(); await shot('2-lines-3d'); check('they stand in 3D', await ev("[...wallTex.values()].filter(e => e.m.visible).length") == 4)
            # 3. A gable from the corners of the house, in Precise; it catches the corners and closes with the roof
            await ev(MODEL); await elev('S'); await precise('line'); L, R, top = await at(-6, 4.5), await at(6, 4.5), await at(0, 7.5)
            await draw([L[0] + 5, L[1] - 4], top); s = await ev('wl.sh.strokes[0]'); check('a line catches the corner of the block', near(s['p'][0][0], -144, .01) and near(s['p'][0][1], -108, .01), s['p'][0]); await draw([R[0] - 4, R[1] - 5], top)
            await shot('3-gable'); check('two lines and the roof make a closed shape', await ev("asReal(() => wallShapes(P.walls.find(w => w.strokes.length)).length)") == 1)
            # 4. Tapped with a finger, a depth typed
            m = await at(0, 5.5); await draw(m, kind='touch'); check('a tap picks it', await ev('!!faceSel && !!faceSel.wall && v3d')); check('and asks how deep', await pg.is_visible('#wpIn')); await shot('4-picked')
            await look(); await shot('5-picked-3d'); await typed('wpIn', '8'); await settle(400)
            v = await vol(); check('8 deep: a roof of 144 m3', near(v, 12 * 3 / 2 * 8, .01), v); r = await ev("standPts(blocks()[1])"); check('it sits on the house, back to front', near(min(q[1] for q in r), -4) and near(max(q[1] for q in r), 4) and near(min(q[2] for q in r), 4.5), r[:2]); await shot('6-roof')
            check('one undo step', await ev('H.length') == 3); await ev('undo()'); check('undo takes the roof off', await ev('blocks().length') == 1); await ev('redo()'); check('redo brings it back', await ev('blocks().length') == 2)
            check('the shape is used, so it is no longer there to pick', await ev("T.gCand.children.length") == 0)
            await ev("(blkSel = blocks()[1].id, setHeight(blkSel, 5, true), 1)"); v = await vol(); check('made higher, the ridge goes up and the sides stay whole', near(v, 12 * 5 / 2 * 8, .05), v); await ev('undo()')
            # 5. Pulled by the arrow in 3D, and it catches on the back of the house
            await ev("(undo(), blkSel = null, build3D(), 1)"); await look(1.1, 1.2); m = await p3(0, 4, 5.5); await draw(m[:2], kind='touch'); check('picked in 3D too', await ev('!!faceSel && !!faceSel.wall'))
            g = await ev("(() => { T.gGizmo.updateMatrixWorld(true); const o = T.gGizmo.children.find(o => o.userData.gizmo); return project3(o.getWorldPosition(new T.THREE.Vector3())); })()"); w = await ev("toPlan(T.gGizmo.children.find(o => o.userData.gizmo).getWorldPosition(new T.THREE.Vector3()))"); c = await p3(w[0], w[1] - 7.9, w[2])
            await draw(g[:2], c[:2], kind='touch'); v = await vol(); check('dragged back 7.9 m: it catches the back wall at 8', await ev('blocks().length') == 2 and near(v, 144, .01), v)
            # 6. A window drawn on the wall is pushed into it
            await ev(MODEL); await elev('S'); await precise('rect'); await draw(await at(-4, 1), await at(-2, 3)); await draw(await at(1, 5), await at(5, 7)); await shot('7-window')
            await look(.5, 1.2); m = await p3(-3, 4, 2); await draw(m[:2], kind='touch'); check('its tap opens the wall with the window picked', await ev("!!faceEd && faceEd.sel >= 0 && blkSel === 'a'")); await shot('8-window-3d')
            check('with its sizes to type', await ev("!!(faceEd.regions[faceEd.sel].shape)")); await typed('fpIn', '-0.5'); await settle(300); v = await vol(0); check('pushed in half a metre: 2 m3 less', near(v, 12 * 8 * 4.5 - 2, .1), v); await ev("(commitFace(), blkSel = null, build3D(), 1)")
            m = await p3(3, 4, 6); await draw(m[:2], kind='touch'); check('one drawn against the sky becomes a block', await ev('!!faceSel && !!faceSel.wall')); await pg.click('[data-act=wallWay]'); await typed('wpIn', '2'); await settle(300); r = await ev("standPts(blocks().slice(-1)[0])"); check('turned round, it comes out towards you', near(max(q[1] for q in r), 6) and near(min(q[1] for q in r), 4), r); check('a plain box, with no cuts', await ev("!hasOps(blocks().slice(-1)[0])")); await shot('9-box')
            # 7. Kept, with its layer
            await ev("(clearSel(), blkSel = null, build3D(), 1)"); await elev('E'); await ev("(S.mode = 'sketch', tool = 'fineliner', leavePrecise(), renderRail(), 1)"); await draw(await at(-2, 1), await at(2, 3)); n = await ev("P.walls.reduce((t, w) => t + w.strokes.length, 0)"); await ev('saveNow()'); await settle(500)
            await start(); check('still there after closing and opening', await ev("(P.walls || []).reduce((t, w) => t + w.strokes.length, 0)") == n == 3); await ev("(enterUnified(false), 1)"); await settle(500); vis = "[...wallTex.values()].filter(e => e.m.visible).length"; check('and shown', await ev(vis) == 2, await ev(vis))
            await ev("(P.sheets[0].visible = false, build3D(), 1)"); check('its layer off: gone', await ev(vis) == 0); await ev("(P.sheets[0].visible = true, P.sheets[0].op = .4, build3D(), 1)"); check('its layer faded: faded', near(await ev("[...wallTex.values()].find(e => e.m.visible).m.material.opacity"), .4)); await ev("(delete P.sheets[0].op, build3D(), 1)")
            # 8. Hands: one finger turns, two fingers move and zoom, and the drawing stays on the model
            await look(); await elev('S'); c0 = await ev('[T.cam.tx, T.cam.ty, T.cam.d]'); await draw([500, 400], [560, 460], ids=2, kind='touch'); c1 = await ev('[T.cam.tx, T.cam.ty, T.cam.d]'); check('two fingers move it', c1[0] < c0[0] - .1 and c1[1] > c0[1] + .1 and near(c0[2], c1[2], .05) and await ev('!!wl'), (c0, c1))
            q = await ev("(() => { const s = [48, -48], w = wallAt(wl.th, s[0], s[1], wl.z), a = scr(s), b = asReal(() => project3(toThree(T.THREE, w))); return D(a[0] - b[0], a[1] - b[1]); })()"); check('and the two keep together', q < .5, q)
            await draw([400, 300], [520, 330], kind='touch'); check('one finger turns the model', await ev('v3d && !wl && !T.cam.elev'))
            # 9. Buttons for the whole project still work, and the drawing opens again
            await elev('S'); await pg.click('#top [data-k=layers]'); await settle(200); check('layers open, still drawing', await ev('!!wl') and await pg.is_visible('#sheets')); await pg.click('[data-act=addSheet]'); await settle(300); check('a new layer: lines go with it', await ev('!!wl && wl.real.sheets.length === 2 && wl.sh.layer === wl.real.sheets[1].id')); n = await ev('wl.real.blocks.length'); await ev('undo()'); await settle(200); check('undone: back on the first, still drawing', await ev('!!wl && wl.real.sheets.length === 1 && wl.real.blocks.length') == n)
            await pg.click('#top [data-k=grid]'); check('the grid menu leaves it open', await ev('!!wl')); await pg.click('#top [data-k=grid]'); await pg.click('#planBtn'); await settle(900); check('Plan goes back to the plan', await ev('!v3d && !wl && P.sheets[0].name === "Layer 1"'))
            # 10. North turned: the elevation still looks straight at the building
            for n, k, y in ((100, 'E', 4), (20, 'S', 4), (0, 'S', 4)):
                await ev(f"(P.north = {n}, turnPlan(), enterUnified(false), 1)"); await settle(300); await elev(k); t = await ev('[wl.th % (Math.PI / 2), wl.z]'); check(f'north at {n}: {k} is square to the wall', near(abs(t[0]) % 1.5708, 0, 1e-6) or near(abs(t[0]), 1.5708, 1e-4), t); await ev('(backToPlan(), 1)'); await settle(900)
            # 11. The rest of the tools: selection, eraser, people, text
            await ev("(P.north = 0, turnPlan(), enterUnified(false), 1)"); await ev(MODEL); await elev('S'); await precise('rect'); await draw(await at(1, 5), await at(3, 7)); await ev("(S.mode = 'sketch', tool = 'cutter', renderRail(), 1)"); a = await at(.5, 7.5); await draw(a, await at(3.5, 7.5), await at(3.5, 4.8), await at(.5, 4.8), a); check('the lasso picks it', await ev('sel && sel.ids.size') == 1); await shot('10-selected'); z = await ev('wl.z')
            await ev("(sel.dx = 24, commitMove(), 1)"); s = await ev('wl.sh.strokes[0]'); check('moved, it keeps its plane', s.get('z') == z == 4, (s.get('z'), z)); await pg.click('#selbar [data-act=selMore]'); check('no layer to send it to', await pg.locator('#selPop [data-act=selPopSheet]').count() == 0)
            await ev("(clearSel(), closePops(), takeShelf('person', 'woman'), 1)"); await draw(await at(-8, 0)); s = await ev('wl.sh.strokes.slice(-1)[0]'); check('a woman stands on the ground at her height', s.get('up') and near(s['w'], 1.68 * 24, .01) and near(max(q[1] for q in s['p']), 0, 1.5), s); await ev("(takeShelf('tree', 'palm'), 1)"); await draw(await at(7.6, 0)); await ev("(tool = 'marker', renderRail(), 1)"); await draw(await at(-5, 2), await at(5, 2)); await shot('11-elevation'); await look(.5, 1.25); await shot('12-elevation-3d')
            await ev("(S.theme = 'dark', applyTheme(), build3D(), 1)"); await settle(600); await shot('13-dark-3d'); await elev('S'); await shot('14-dark'); await ev("(S.theme = 'light', applyTheme(), 1)")
            await pg.click('#vcube [data-act=dia]'); await settle(500); check('a diagram opens over it', await ev('!!dg && !wl')); await pg.click('[data-act=diaDone]'); await settle(400); check('and closes back to it', await ev('!dg && !!wl'))
            # 12. True shapes on square, turned and hand-drawn outlines: volume, one clean piece, floors, joining, splitting
            await ev("""(window.__g = (deg, g, d, o = {}) => { const r = deg * Math.PI / 180, t = (x, y) => [(x * Math.cos(r) - y * Math.sin(r)) * PXM, (x * Math.sin(r) + y * Math.cos(r)) * PXM];
              if (wl) endWall(); P.walls = []; blkSel = faceSel = faceEd = null; P.blocks = o.bare ? [] : [{ id: 'a', sheet: P.active, src: 'x', free: true, clean: true, fit: true, name: 'House', h: 4.5, pts: [t(-6, -4), t(6, -4), t(6, 4), t(-6, 4)] }]; build3D(); T.cam.elev = 'S'; T.cam.elevFor = null; placeCamera(); startWall();
              const px = q => [q[0] * PXM, -q[1] * PXM]; for (const k of g) { const b = wl.sh.strokes.slice(), n = k.t ? preciseStroke(Object.assign({}, k.g, k.g.pts ? { pts: k.g.pts.map(px) } : { c: px(k.g.c), r: k.g.r * PXM })) : makeStroke('fineliner', k.map(q => [...px(q), .5])); wl.sh.strokes.push(n); record(wl.sh, b); }
              endWall(); build3D(); const w = P.walls.find(w => w.strokes.length), l = wallShapes(w), c = l[o.i || 0]; if (!c) return { n: 0 };
              faceSel = { wall: w.id, sheet: w.layer, z: zOf(c), src: c.src, pts: c.pts, holes: c.holes || [] }; const t0 = performance.now(), b = wallBlock(faceSel, d, 'n'); faceSel = null; P.blocks = blocks().concat([b]); build3D(); const s = hasOps(b) ? solidOf(b) : null;
              const ax = wallAxes(w.th), tr = s ? solidTris(s, blockCtx(b)) : null; let bad = 0; if (tr) for (let i = 0; i < tr.nT; i++) if (!tr.drop[i] && tr.area[i] > 1e-6) { const n = tr.nrm[i], a = Math.abs(V3.dot(n, ax.N)); if (a > 1e-6 && a < 1 - 1e-6) bad++; }
              return { n: l.length, vol: volumeOf(b), genus: s ? s.genus() : 0, bad, ms: performance.now() - t0, h: b.h, z: zOf(b), ops: (b.ops || []).length, floors: floorsOf(b), gfa: floorAreas(b).reduce((t, a) => t + a, 0) }; }, 1)""")
            G = lambda t, **k: f"{{ t: 1, g: {{ type: '{t}', {', '.join(f'{a}: {v}' for a, v in k.items())} }} }}"
            CASES = [('gable', f"[{G('line', pts='[[-6, 4.5], [0, 7.5]]')}, {G('line', pts='[[0, 7.5], [6, 4.5]]')}]", -8, 144), ('slope', f"[{G('poly', pts='[[-6, 4.5], [6, 7], [6, 4.5]]', closed='true')}]", -8, 120), ('shallow slope, 1 in 40', f"[{G('poly', pts='[[-6, 4.5], [6, 4.8], [6, 4.5]]', closed='true')}]", -8, 14.4),
                     ('stepped tower', f"[{G('poly', pts='[[8, 0], [20, 0], [20, 12], [16, 12], [16, 20], [12, 20], [12, 12], [8, 12]]', closed='true')}]", 6, (144 + 32) * 6), ('wall with a round window', f"[{G('rect', pts='[[8, 0], [14, 9]]')}, {G('circle', c='[11, 5]', r='1.5')}]", 2, 2 * (54 - math.pi * 2.25)), ('disc', f"[{G('circle', c='[12, 6]', r='5')}]", 3, math.pi * 75), ('butterfly roof', f"[{G('poly', pts='[[-6, 4.5], [-6, 7], [0, 5.5], [6, 7], [6, 4.5]]', closed='true')}]", -8, 8 * 12 * 1.75)]
            for deg in (0, 7, .25, 45, -30):
                for name, g, d, want in CASES:
                    r = await ev(f"__g({deg}, {g}, {d})"); check(f'{name}, turned {deg}: {want:.1f} m3, clean', r.get('n') and near(r['vol'], want, max(.02, want * .003 if 'window' in name or name == 'disc' else 0)) and not r['bad'] and r['genus'] == (1 if 'window' in name else 0) and r['ms'] < 400, r)
            r = await ev(f"__g(0, {CASES[3][1]}, 6)"); check('the tower has its floors counted, and true areas', r['floors'] == 5 and near(r['gfa'], 72 * 3 + 24 * 2, .1), r)
            r = await ev(f"__g(0, {CASES[3][1]}, 6, {{ bare: 1 }})"); check('with no blocks at all it works the same', near(r['vol'], 176 * 6), r)
            r = await ev(f"(__g(7, {CASES[0][1]}, -8), (() => {{ const [A, B] = blocks(), w = combineBlocks ? 1 : 0; sel = {{ sheet: P.active, ids: new Set(), blocks: new Set([A.id, B.id]), dx: 0, dy: 0 }}; combineBlocks('join'); return [blocks().length, volumeOf(blocks()[0]), solidOf(blocks()[0]).genus()]; }})())"); check('roof and house join into one', r[0] == 1 and near(r[1], 432 + 144, .02) and r[2] == 0, r); await ev("(sel = null, blkSel = null, build3D(), 1)"); await look(.7, 1.1); await shot('15-joined')
            # by hand, wobbly: it still closes with the roof and comes out straight
            r = await ev("__g(0, [Array.from({ length: 30 }, (_, i) => [-6.05 + i / 29 * 6.05, 4.45 + i / 29 * 3 + Math.sin(i) * .04]), Array.from({ length: 30 }, (_, i) => [i / 29 * 6.08, 7.5 - i / 29 * 3.08 + Math.cos(i) * .04])], -8)"); check('drawn by hand: a clean gable on the house', r.get('n') == 1 and near(r['vol'], 144, 6) and near(r['z'], 4.5, 1e-6) and not r['bad'], r); await look(.7, 1.1); await shot('16-by-hand')
            check('no errors in the page', not errs, errs[:3])
    finally:
        srv.terminate(); os.remove(os.path.join(SITE, page))
    print('all passed' if not fails else f'{len(fails)} FAILED: ' + '; '.join(fails)); sys.exit(bool(fails))
asyncio.run(main())
