"""Dimensions on what is picked (0.9.19): the switch, a size for every kind of shape, and typing a new one on the real
number pad, in plan and in 3D. Usage: ui_dims.py [plan|3d]. Pictures: /tmp/dm_*.png."""
import asyncio, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8827
ONLY = sys.argv[1] if len(sys.argv) > 1 else None
HOOK = """const M_ = PXM, mt = p => p.map(q => [+(q[0] / M_).toFixed(4), +(q[1] / M_).toFixed(4)]);
window.__clear = () => { if (tf) endTf(false); if (v3d) { exit3D(); camFromPlan(); } clearSel(); blkSel = faceSel = faceEd = floorSel = null; P.sheets.length = 1; P.active = P.sheets[0].id; P.sheets[0].strokes = []; P.blocks = []; H.length = 0; F = []; V.z = 2; V.x = 60; V.y = 90; tool = 'cutter'; renderRail(); build3D(); need(); };
window.__3d = async () => { build3D(); await enter3D(); T.cam.th = .5; T.cam.ph = .8; render3D(); };
const M2 = g => { const q = p => [p[0] * M_, p[1] * M_], o = Object.assign({}, g); if (g.pts) o.pts = g.pts.map(q); if (g.c) o.c = q(g.c); if (g.r) o.r = g.r * M_; if (g.m) o.m = q(g.m); return o; };
window.__add = g => { const s = preciseStroke(M2(g)); P.sheets[0].strokes.push(s); need(); return s.id; };
window.__free = (pts, x) => { const s = makeStroke('fineliner', pts.map(p => [p[0] * M_, p[1] * M_, .5]), x); P.sheets[0].strokes.push(s); need(); return s.id; };
window.__note = (a, b, w) => { const q = p => p.map(v => v * M_); P.sheets[0].strokes.push(dimStroke(q(a), q(b), q(w))); need(); };
window.__block = (h, x) => { const sh = P.sheets[0]; for (const c of shapeRegions(sh)) if (!c.wholeOnly) P.blocks.push(Object.assign({ id: uid(), sheet: sh.id, src: c.src, pts: fitFootprint(c.pts, sh.id), holes: c.holes.length ? c.holes : undefined, clean: true, fit: true, h, name: 'Block ' + (P.blocks.length + 1) }, x)); build3D(); need(); };
window.__st = () => P.sheets[0].strokes.map(s => ({ id: s.id, t: s.t, w: s.w, type: s.g && s.g.type, r: s.g && s.g.r && s.g.r / M_, c: s.g && s.g.c && mt([s.g.c])[0], g: s.g && s.g.pts && mt(s.g.pts), b: s.g && s.g.b, m: s.g && s.g.m && mt([s.g.m])[0], p: mt(s.p), off: s.g ? Math.max(...geoPoints(s.g).map(q => Math.min(...s.p.slice(1).map((r, i) => segDist(q, s.p[i], r))))) / M_ : 0 }));
window.__bl = () => blocks().map(b => ({ h: b.h, pts: mt(b.pts), area: polyAreaM2(b.pts), tied: !b.free && shapeRegions(P.sheets[0]).some(c => c.src === b.src) }));
window.__scr = (x, y, h) => v3d ? project3(toV(T.THREE, x * M_, y * M_, h || 0)).slice(0, 2) : [x * M_ * V.z + V.x, y * M_ * V.z + V.y];
window.__set = (k, v) => { ({ blk: () => { blkSel = blocks()[0].id; faceSel = null; }, blkOnly: () => moveBlock(blocks()[0].id), all: () => { const sh = P.sheets[0]; sel = { sheet: sh.id, ids: new Set(sh.strokes.map(s => s.id)), blocks: new Set(blocks().map(b => b.id)), dx: 0, dy: 0, rot: 0, loop: null, mode: 'inside', xf: true }; sel.pv = selCentre(); renderSelbar(); }, drag: () => { sel.dx = v; }, turn: () => { sel.rot = v; commitMove(); }, zoom: () => { V.z = v[0]; V.x = v[1]; V.y = v[2]; viewChanged(); } })[k](); build3D(); need(); render3D(); };
window.PXM_ = () => PXM; window.__clash = () => { const g = gizBoxes(), out = []; for (const b of document.querySelectorAll('#dims button')) { if (b.style.display !== 'block') continue; const r = b.getBoundingClientRect(); if (g.some(q => q.x0 < r.right && q.x1 > r.left && q.y0 < r.bottom && q.y1 > r.top)) out.push(b.textContent); }
  const svg = document.querySelector('#dims svg'); for (const l of svg.querySelectorAll('path:not(.ext):not(.tk):not(.tip)')) { const n = l.getTotalLength(); for (let i = 0; i <= 200; i++) { const p = l.getPointAtLength(n * i / 200); if (g.some(q => p.x > q.x0 && p.x < q.x1 && p.y > q.y0 && p.y < q.y1)) { out.push('line'); break; } } } return out; };
window.__fresh = () => { build3D(); need(); render3D(); }; window.__H = () => H.length; window.__undo = () => undo(); window.__redo = () => redo(); window.__theme = d => { S.theme = d; applyTheme(); need(); };
window.__sel = () => sel && { n: sel.ids.size, seen: Number((document.querySelector('#selbar') || document.body).textContent.match(/\\d+/)?.[0]), box: selBox() && selBox().map(v => v / M_) }; window.__unsel = () => clearSel(); window.__commit = () => commitMove();
window.__only = () => { const sh = P.sheets[0]; sel = { sheet: sh.id, ids: new Set(sh.strokes.filter(s => s.t === 'dimension').map(s => s.id)), blocks: new Set(), dx: 0, dy: 0, rot: 0, loop: null, mode: 'inside', xf: true }; sel.pv = selCentre(); renderSelbar(); need(); };
window.__rub = (x, y) => { live = { kind: 'erase', r: 6 / V.z }; eraseAt([x * M_, y * M_]); live = null; need(); }; window.setChrome_ = () => setChrome(true); window.takeNote_ = () => takeNote('dimension');
window.__regions = () => shapeRegions(P.sheets[0]).length; window.__dims = () => S.dims;
window.__ops = () => { const b = blocks()[0]; b.ops = [{ id: 'x', o: [5, 5, 3], U: [1, 0, 0], V: [0, 1, 0], N: [0, 0, 1], poly: [[[0, 0], [1, 0], [1, 1], [0, 1]]], d: 1 }]; build3D(); need(); };
"""
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'; assert src.count(mk) == 1
    page = f'dm_{ONLY or "all"}.html'; port = PORT + {'plan': 1, '3d': 2}.get(ONLY, 0)
    open(os.path.join(SITE, page), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(port)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []; n = [0]; errs = []
    def check(name, ok, got=''):
        n[0] += 1; print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:700]), flush=True); ok or fails.append(name)
    near = lambda a, b, e=2e-3: abs(a - b) < e
    pset = lambda a, b, e=2e-3: len(a) == len(b) and all(any(math.dist(x, y) < e for y in b) for x in a) and all(any(math.dist(x, y) < e for y in a) for x in b)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1194, 'height': 834}, device_scale_factor=2); pg.set_default_timeout(5000); pg.on('pageerror', lambda e: errs.append(str(e) + ' ' + str(e.stack)[:500])); m = pg.mouse
            await pg.goto(f'http://localhost:{port}/{page}'); await pg.wait_for_timeout(1500); ev = pg.evaluate; W = lambda t=250: pg.wait_for_timeout(t)
            st = lambda: ev('__st()'); at = lambda x, y, h=0: ev('([x,y,h]) => __scr(x,y,h)', [x, y, h])
            texts = lambda: ev("[...document.querySelectorAll('#dims button')].filter(b => b.style.display === 'block').map(b => b.textContent)")
            shot = lambda k: pg.screenshot(path=f'/tmp/dm_{k}.png')
            async def lasso(x0, y0, x1, y1, h=0, d='mouse'):
                q = [await at(*c, h) for c in [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0 + .15)]]; await pg.keyboard.down('Alt'); await m.move(*q[0]); await m.down()
                for a, c in zip(q, q[1:]):
                    for i in range(1, 9): await m.move(a[0] + (c[0] - a[0]) * i / 8, a[1] + (c[1] - a[1]) * i / 8)
                await m.up(); await pg.keyboard.up('Alt'); await W(400)
            async def put(old, new, k=0):
                """Tap the size that reads old and type new on the pad."""
                i = await ev("([t, k]) => { const l = [...document.querySelectorAll('#dims button')].filter(b => b.style.display === 'block' && b.textContent === t); if (!l[k]) return null; const r = l[k].getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }", [old, k])
                if not i: return False
                await m.click(*i); await W(150)
                if not await pg.is_visible('#numpad'): return False
                for c in str(new): await pg.click(f'#numpad [data-np="{c}"]')
                await pg.click('#numpad [data-np="ok"]'); await W(400); return True
            async def scene(*adds, three=False, block=None):
                await ev('__clear()')
                for a in adds: await ev('g => __add(g)', a) if isinstance(a, dict) else await ev('p => __free(p)', a)
                if block: await ev('h => __block(h)', block)
                if three: await ev('__3d()'); await W(900)
                await W(200)
            line = lambda a, c: {'type': 'line', 'pts': [a, c]}; rect = {'type': 'rect', 'pts': [[4, 4], [10, 8]]}
            L = {'type': 'poly', 'pts': [[4, 4], [10, 4], [10, 6], [6, 6], [6, 9], [4, 9]], 'closed': True}
            for three in ([False] if ONLY == 'plan' else [True] if ONLY == '3d' else [False, True]):
                T = '3D: ' if three else 'plan: '; k = '3d' if three else 'plan'
                await scene(line([4, 5], [9, 5]), three=three); await lasso(3, 4, 10, 6); check(T + 'a line picked with the lasso shows its length', await texts() == ['5.00 m'], await texts()); await shot(k + '_line')
                ok = await put('5.00 m', '7.25'); s = await st(); check(T + 'and takes a typed one', ok and pset(s[0]['g'], [[4, 5], [11.25, 5]]) or pset(s[0]['g'], [[1.75, 5], [9, 5]]), s)
                check(T + 'the size shown follows', await texts() == ['7.25 m'], await texts()); await ev('__undo()'); await W(); s = await st(); check(T + 'one undo puts it back', pset(s[0]['g'], [[4, 5], [9, 5]]) and await ev('__H()') == 0, s); check(T + 'nothing picked, no sizes', await texts() == [], await texts())
                await scene(rect, three=three); await lasso(3, 3, 11, 9); check(T + 'a rectangle shows width and depth', sorted(await texts()) == ['4.00 m', '6.00 m'], await texts()); await put('6.00 m', '15'); await W(); s = await st()
                check(T + 'and stays a rectangle', s[0]['type'] == 'rect' and pset(s[0]['g'], [[4, 4], [19, 8]]) and s[0]['off'] < 1e-3, s); await put('4.00 m', '2.5'); s = await st(); check(T + 'the depth too, one after the other', pset(s[0]['g'], [[4, 4], [19, 6.5]]), s)
                await scene({'type': 'circle', 'c': [8, 7], 'r': 2}, three=three); await lasso(5, 4, 11, 10); check(T + 'a circle shows its radius', await texts() == ['R 2.00 m'], await texts()); await shot(k + '_circle'); await put('R 2.00 m', '3.1'); s = await st(); check(T + 'and keeps its centre', near(s[0]['r'], 3.1) and pset([s[0]['c']], [[8, 7]]), s)
                await scene(L, three=three); await lasso(3, 3, 11, 10); t = await texts(); check(T + 'an L shows all its sides', sorted(t) == ['2.00 m', '2.00 m', '3.00 m', '4.00 m', '5.00 m', '6.00 m'], t); await shot(k + '_L'); await put('6.00 m', '8'); s = await st(); check(T + 'a side of an L: the arm grows, corners stay square', pset(s[0]['g'], [[4, 4], [12, 4], [12, 6], [6, 6], [6, 9], [4, 9]]), s[0]['g'])
                # The switch hides dimensions placed on the drawing too, without deleting them.
                sw = lambda: pg.click('#top [data-k=dims]')
                async def patch():
                    q = [await at(*c) for c in [(4.3, 1.6), (9.7, 1.6), (9.7, 3.4), (4.3, 3.4)]]; await W(700); xs = [c[0] for c in q]; ys = [c[1] for c in q]
                    return await pg.screenshot(clip={'x': min(xs), 'y': min(ys), 'width': max(xs) - min(xs), 'height': max(ys) - min(ys)})
                await scene(rect, three=three); await m.move(5, 830); none = await patch(); await ev('__note([4,4],[10,4],[7,2.5])'); on = await patch(); await shot(k + '_placed_on'); await sw(); await m.move(5, 830); off = await patch(); await shot(k + '_placed_off')
                check(T + 'a placed dimension shows while the switch is on', on != none); check(T + 'and is gone from the screen when it is off', off == none); check(T + 'but still in the drawing', len(await st()) == 2 and await ev('__H()') == 0, await st())
                await m.click(*await at(6, 2.5)); await W(); check(T + 'hidden, a tap does not pick it', await ev('__sel()') is None, await ev('__sel()')); await ev('setChrome_()')   # in 3D a tap on nothing puts the controls away
                await lasso(3, 1.5, 11, 3.5); check(T + 'nor a lasso round it alone', not (await ev('__sel()') or {}).get('n'), await ev('__sel()')); await ev('__unsel()')
                await lasso(3, 1.5, 11, 9); q = await ev('__sel()'); check(T + 'round the shape, only the shape counts', q and q['n'] == 2 and q['seen'] == 1 and q['box'] and near(q['box'][1], 4, .1) and await ev("document.querySelector('#toast').textContent.includes('1 stroke ')"), q)
                await ev("__set('drag', 100)"); await W(); await ev('__commit()'); s = await st(); d = next(x for x in s if x['t'] == 'dimension'); check(T + 'and it travels with the shape', near(d['p'][0][0] - 4, s[0]['g'][0][0] - 4) and d['p'][0][0] > 4.1, s); await ev('__undo()'); await ev('__unsel()'); await W()
                await sw(); await m.move(5, 830); check(T + 'switched on again, it is back', await patch() == on)
                # Blocks follow their lines, however far.
                await scene(rect, three=True, block=6); await ev("__set('blk')"); await W(500); t = await texts(); check(T + 'a tapped block shows its sides and height', sorted(t) == ['4.00 m', '6.00 m', '6.00 m'], t); await shot('3d_block')
                await put('4.00 m', '12'); bl = await ev('__bl()'); s = await st(); check(T + 'a side of a block, with its lines', near(bl[0]['area'], 72, .01) and bl[0]['tied'] and pset(s[0]['g'], [[4, 4], [10, 16]]), (bl, s)); await ev('__undo()'); bl = await ev('__bl()'); check(T + 'one undo for both', near(bl[0]['area'], 24, .01) and bl[0]['tied'], bl)
                # The sizes are right at once after an edit: they don't shift once messages fade or all is drawn afresh.
                pos = lambda: ev("[...document.querySelectorAll('#dims button')].filter(b => b.style.display === 'block').map(b => b.textContent + b.style.left + b.style.top)")
                await scene(rect, three=three, block=6); await ev("__set('all')"); await W(1200)
                await put('6.00 m', '8'); a = await pos(); await W(3500); c = await pos(); await ev('__fresh()'); await W(400); d = await pos(); check(T + 'sizes settle at once and stay put', len(a) >= 2 and a == c == d, (a, c, d))
            if ONLY != '3d':
                T = 'plan: '; Z = "v => __set('zoom', v)"
                # The switch.
                await scene(rect); await lasso(3, 3, 11, 9); await pg.click('#top [data-k=dims]'); await W(); check('the switch hides them', await texts() == [] and not await ev('__dims()'), await texts()); await pg.click('#top [data-k=dims]'); await W(); check('and brings them back', len(await texts()) == 2, await texts())
                await ev("__set('drag', 30)"); await W(); check('out of the way while it moves', await texts() == [], await texts()); await ev("__set('drag', 0)")
                await ev("__set('turn', 0.3)"); await W(); check('a turned rectangle still has two sizes', sorted(await texts()) == ['4.00 m', '6.00 m'], await texts()); await put('6.00 m', '9'); s = await st(); q = s[0]['g']; ls = sorted(math.dist(q[i], q[(i + 1) % 4]) for i in range(4)); check('and stays square', near(ls[0], 4) and near(ls[1], 4) and near(ls[2], 9) and near(ls[3], 9) and near(math.dist(q[0], q[2]), math.hypot(4, 9)), q)
                # Rooms drawn line by line.
                room = [line([4, 4], [10, 4]), line([10, 8], [10, 4]), line([10, 8], [4, 8]), line([4, 8], [4, 4])]; await scene(*room, block=3); await lasso(3, 3, 11, 9); await W(); await put('6.00 m', '9'); s = await st(); ends = [e for x in s for e in x['g']]; bl = await ev('__bl()')
                check('four joined lines stay a closed room', len({tuple(round(v, 3) for v in e) for e in ends}) == 4 and await ev('__regions()') == 1 and all(near(abs(x['g'][0][0] - x['g'][1][0]) * abs(x['g'][0][1] - x['g'][1][1]), 0) for x in s), ends); check('and their block follows', near(bl[0]['area'], 36, .01) and bl[0]['tied'], bl)
                await scene(line([4, 4], [9, 4]), line([9, 4], [9, 8]), line([9, 4], [14, 4])); await lasso(3.5, 3.5, 9.3, 4.4); t = await texts(); await scene(line([4, 4], [9, 4]), line([9.1, 4.05], [9, 8])); await lasso(3, 3, 11, 9); await put('5.00 m', '6'); s = await st(); check('a free end moves, joined ones stay', pset(s[0]['g'], [[3, 4], [9, 4]]) and pset(s[1]['g'], [[9.1, 4.05], [9, 8]]), s)
                await scene(line([4, 4], [9, 4]), line([9, 4], [9, 8]), line([9, 4], [14, 4])); await lasso(3, 3, 15, 9); await put('4.00 m', '5'); s = await st(); check('three lines meeting: the junction holds', pset(s[1]['g'], [[9, 4], [9, 9]]) and pset(s[0]['g'], [[4, 4], [9, 4]]), s)
                # Curves.
                rr = {'type': 'path', 'pts': [[5, 4], [11, 4], [12, 5], [12, 8], [11, 9], [5, 9], [4, 8], [4, 5]], 'b': [0, math.tan(math.pi / 8) * -1, 0, math.tan(math.pi / 8) * -1, 0, math.tan(math.pi / 8) * -1, 0, math.tan(math.pi / 8) * -1], 'closed': True}
                await scene(rr); await lasso(3, 3, 13, 10); t = await texts(); check('a rounded rectangle is measured to its corners', sorted(t) == ['5.00 m', '8.00 m'] + ['R 1.00 m'] * 4, t); await shot('plan_round'); await put('8.00 m', '10'); s = await st(); check('and keeps its roundings', pset(s[0]['g'], [[5, 4], [13, 4], [14, 5], [14, 8], [13, 9], [5, 9], [4, 8], [4, 5]]), s[0]['g'])
                await put('R 1.00 m', '2'); s = await st(); g = s[0]['g']; check('one corner rounded again', len(g) == 8 and sum(1 for q in g if not any(math.dist(q, c) < 2e-3 for c in [[5, 4], [13, 4], [14, 5], [14, 8], [13, 9], [5, 9], [4, 8], [4, 5]])) == 2 and 'R 2.00 m' in await texts() and '10.00 m' in await texts(), (g, await texts())); h = await ev('__H()'); await put('R 2.00 m', '30'); check('a radius with no room is refused', await ev('__H()') == h and (await st())[0]['g'] == g, '')
                await scene({'type': 'arc', 'pts': [[4, 8], [10, 8]], 'm': [7, 5]}); await lasso(3, 4, 11, 9); t = await texts(); await put('R 3.00 m', '5'); s = await st(); check('an arc on its own keeps its ends', t == ['R 3.00 m'] and pset(s[0]['g'], [[4, 8], [10, 8]]) and near(s[0]['m'][1], 7, .01), (t, s[0]['m']))
                await scene({'type': 'polygon', 'c': [8, 7], 'r': 2, 'n': 6, 'a0': 0}); await lasso(5, 4, 11, 10); t = await texts(); await put('R 2.00 m', '3'); s = await st(); check('a polygon', sorted(t) == ['2.00 m', 'R 2.00 m'] and near(s[0]['r'], 3), (t, s[0]['r']))
                tri = {'type': 'poly', 'pts': [[4, 8], [10, 8], [7, 4]], 'closed': True}; await scene(tri); await lasso(3, 3, 11, 9); await put('6.00 m', '9'); s = await st(); g = s[0]['g']; check('a triangle keeps its angles', pset(g, [[4, 8], [13, 8], [8.5, 2]]), g)
                await scene(L); await lasso(3, 3, 11, 10); await put('2.00 m', '0.01'); s = await st(); check('a side too small to see is refused', pset(s[0]['g'], L['pts']) and await ev('__H()') == 0, s[0]['g'])
                # Freehand and held strokes.
                wob = [[4 + i * .1, 5 + .02 * math.sin(i)] for i in range(51)]; await scene(wob); await lasso(3, 4, 10, 6); t = await texts(); await put('5.00 m', '8'); s = await st(); check('a freehand line', t == ['5.00 m'] and near(math.dist(s[0]['p'][0], s[0]['p'][-1]), 8, .01) and len(s[0]['p']) == 51, (t, s[0]['p'][0], s[0]['p'][-1]))
                blob = [[7 + (2 + .4 * math.sin(3 * i / 10)) * math.cos(i / 10), 7 + (1.5 + .3 * math.cos(2 * i / 10)) * math.sin(i / 10)] for i in range(60)]; await scene(blob); await lasso(3, 3, 12, 11); t = await texts(); x = max(q[0] for q in blob) - min(q[0] for q in blob); await put(f'{x:.2f} m', '6'); s = await st(); xs = [q[0] for q in s[0]['p']]; check('a freehand shape has a width and a depth', len(t) == 2 and near(max(xs) - min(xs), 6, .01), (t, max(xs) - min(xs)))
                circ = [[7 + 2 * math.cos(i * math.pi / 48), 7 + 2 * math.sin(i * math.pi / 48)] for i in range(97)]; await ev('__clear()'); await ev("p => __free(p, { fit: true, k: 'line' })", circ); await lasso(4, 4, 10, 10); t = await texts(); await put('R 2.00 m', '1.5'); s = await st(); check('a held circle shows a radius', t == ['R 2.00 m'] and all(near(math.dist(q, [7, 7]), 1.5, .01) for q in s[0]['p']), t)
                # A drawn dimension follows the side it measures.
                await scene(rect); await ev('__note([4,4],[10,4],[7,2.5])'); await lasso(3, 3.2, 11, 9); await put('6.00 m', '9'); s = await st(); d = next(x for x in s if x['t'] == 'dimension'); check('a drawn dimension follows its side', pset([d['p'][0], d['p'][3]], [[4, 4], [13, 4]]) and near(d['p'][1][1], 2.5) and near(d['p'][2][0], 13), d['p'])
                await ev('__undo()'); s = await st(); d = next(x for x in s if x['t'] == 'dimension'); check('and goes back with undo', pset([d['p'][0], d['p'][3]], [[4, 4], [10, 4]]), d['p']); await ev('__redo()'); s = await st(); check('and redo', pset(s[0]['g'], [[4, 4], [13, 8]]), s[0]['g'])
                # With the switch off: the eraser passes over a placed dimension, and drawing one switches them back on.
                await scene(rect); await ev('__note([4,4],[10,4],[7,2.5])'); await sw(); await ev('__rub(6, 2.5)'); check('the eraser leaves a hidden dimension', len(await st()) == 2, await st()); await sw(); await ev('__rub(6, 2.5)'); check('and takes one that shows', len(await st()) == 1, await st())
                await ev('__note([4,4],[10,4],[7,2.5])'); await ev("__set('all')"); await sw(); await W(); q = await ev('__sel()'); check('switched off with a shape picked, the shape stays picked', q and q['seen'] == 1, q); await sw(); await ev('__only()'); await W(); await sw(); check('a dimension picked alone is let go', await ev('__sel()') is None)
                await ev("takeNote_()"); q = [await at(4, 8), await at(10, 8)]; await m.move(*q[0]); await m.down(); await m.move(*q[1], steps=6); await m.up(); await W(); c = await at(7, 9.5); await m.click(*c); await W(); check('drawing a new one switches them back on', await ev('__dims()') and sum(x['t'] == 'dimension' for x in await st()) == 2, await st()); await shot('plan_new')
                # Zoomed right in, a side longer than the screen still shows its size.
                await scene(rect); await ev("__set('all')"); await ev(Z, [14, -1900, -1200]); await W(); check('zoomed in, the side in view keeps its size', '6.00 m' in await texts(), await texts()); await ev(Z, [.12, 500, 400]); await W(); check('zoomed far out, still two at most', len(await texts()) <= 2, await texts())
                # The move control stands on the shape: sizes keep clear of its marks, and their lines do not run through them.
                for nm, sz in [('a long low rectangle', [20, 4.08]), ('a small one', [3, 2]), ('a tall one', [5, 14])]:
                    await ev('__clear()'); await ev('g => __add(g)', {'type': 'rect', 'pts': [[0, 0], sz]}); await ev("__set('all')"); await ev(Z, [22 / await ev('PXM_()'), 330, 300]); await W(400)
                    t = await texts(); bad = await ev('__clash()'); check(f'{nm}: both sizes show, clear of the move control', sorted(t) == sorted(f'{v:.2f} m' for v in sz) and not bad, (t, bad)); await shot('giz_' + nm.split()[1])
                # A crowded pick: chips never sit on each other.
                await ev('__clear()')
                for i in range(6):
                    for j in range(4): await ev('g => __add(g)', {'type': 'rect', 'pts': [[3 + i * 3, 3 + j * 3], [5 + i * 3, 4.6 + j * 3]]})
                await ev("__set('all')"); await W(400); r = await ev("[...document.querySelectorAll('#dims button')].filter(b => b.style.display === 'block').map(b => { const r = b.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; })"); check('24 shapes: sizes shown, none overlapping', len(r) > 15 and not any(a is not c and a[0] < c[2] and a[2] > c[0] and a[1] < c[3] and a[3] > c[1] for a in r for c in r), len(r)); await shot('plan_many')
            if ONLY != 'plan':
                await scene(rect, three=True, block=6); await ev("__set('blk')"); await W(500); t = await texts()
                i = await ev("(() => { const b = [...document.querySelectorAll('#dims button')].find(b => b.style.display === 'block' && b.getAttribute('aria-label').startsWith('Height')); const r = b.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; })()"); await m.click(*i); await W(150)
                for c in '8.25': await pg.click(f'#numpad [data-np="{c}"]')
                await shot('3d_pad'); await pg.click('#numpad [data-np="ok"]'); await W(500); bl = await ev('__bl()'); check('3D: a typed height, to the centimetre', near(bl[0]['h'], 8.25) and await pg.input_value('#hpIn') == '8.25', (bl, await pg.input_value('#hpIn')))
                await ev("__set('blkOnly')"); await W(500); await put('4.00 m', '5'); bl = await ev('__bl()'); check('3D: Move on a block shows sizes too, and its lines follow', near(bl[0]['area'], 30, .01) and bl[0]['tied'], bl)
                await scene(rr if ONLY != '3d' else rect, three=True); await ev('__block(3, { free: true })'); await ev("__set('blkOnly')"); await W(500); t = await texts(); await put('5.00 m' if ONLY != '3d' else '4.00 m', '7'); bl = await ev('__bl()'); s = await st(); check('3D: a block moved off its lines changes alone', near(max(q[1] for q in bl[0]['pts']) - min(q[1] for q in bl[0]['pts']), 7) and near(max(q[1] for q in s[0]['g']) - min(q[1] for q in s[0]['g']), 5 if ONLY != '3d' else 4), (t, bl))
                await scene(rect, three=True, block=6); await ev('__ops()'); await W(800); await ev("__set('blk')"); await W(500); h = await ev('__H()'); ok = await put('4.00 m', '5'); check('3D: sides held by pushes and pulls are shown but not typed', not ok and '4.00 m' in await texts() and await ev('__H()') == h, await texts())
                await scene({'type': 'circle', 'c': [8, 7], 'r': 2}, three=True, block=4); await ev("__set('blk')"); await W(500); t = await texts(); await put('R 2.00 m', '3'); bl = await ev('__bl()'); check('3D: a round block', sorted(t) == ['4.00 m', 'R 2.00 m'] and near(bl[0]['area'], 28.27, .05) and bl[0]['tied'], (t, bl[0]['area'])); await shot('3d_round')
                await scene(L, three=True, block=9); await ev("__theme('dark')"); await ev("__set('blk')"); await W(700); await shot('3d_dark'); await ev("__theme('light')")
            check('no script errors', not errs, errs[:3]); await b.close()
    finally: srv.terminate(); os.path.exists(os.path.join(SITE, page)) and os.remove(os.path.join(SITE, page))
    print(f'\n{n[0] - len(fails)} of {n[0]} passed'); sys.exit(1 if fails else 0)
asyncio.run(main())
