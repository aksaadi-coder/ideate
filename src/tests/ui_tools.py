"""The tools of 0.9.12: Flip, Smooth, To sheet, Scale, Repeat, Clean up, Trim and extend, Text, Dimension and Arrow, through
the real buttons, taps and drags, in plan and in 3D. Usage: ui_tools.py. Pictures: /tmp/tl_*.png."""
import asyncio, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8821
HOOK = """const M_ = PXM;
window.__clear = async (in3d) => { if (tf) endTf(false); noteDraft = null; if (v3d) { exit3D(); camFromPlan(); } if (shEd) endShapeEdit(); clearSel(); blkSel = faceSel = faceEd = null; P.sheets.length = 1; P.active = P.sheets[0].id; P.sheets[0].strokes = []; P.blocks = []; H.length = 0; F = []; V.z = 2; V.x = 60; V.y = 90; build3D(); need(); window.__3 = in3d; };
window.__go = async () => { build3D(); need(); if (window.__3) { await enter3D(); T.cam.th = .5; T.cam.ph = .8; render3D(); } };
const M2 = g => { const q = p => [p[0] * M_, p[1] * M_]; const o = Object.assign({}, g); if (g.pts) o.pts = g.pts.map(q); if (g.c) o.c = q(g.c); if (g.r) o.r = g.r * M_; if (g.m) o.m = q(g.m); return o; };
window.__add = g => { const s = preciseStroke(M2(g)); P.sheets[0].strokes.push(s); need(); return s.id; };
window.__free = (pts, t) => { const s = makeStroke(t || 'fineliner', pts.map(p => [p[0] * M_, p[1] * M_, .5])); P.sheets[0].strokes.push(s); need(); return s.id; };
window.__block = h => { const sh = P.sheets[0]; for (const c of shapeRegions(sh)) P.blocks.push({ id: uid(), sheet: sh.id, src: c.src, pts: c.pts, holes: c.holes, clean: true, fit: true, h, name: 'Block ' + (P.blocks.length + 1) }); build3D(); need(); };
window.__sel = (blk, ids) => { tool = 'cutter'; const sh = activeSheet(); sel = { sheet: sh.id, ids: new Set(ids || sh.strokes.map(s => s.id)), blocks: new Set(blk ? blocks().map(b => b.id) : []), dx: 0, dy: 0, rot: 0, loop: null, mode: 'touch', xf: true, lines: !!blk }; sel.pv = selCentre(); renderSelbar(); document.body.classList.add('selon'); renderRail(); need(); build3D(); };
const mt = p => p.map(q => [+(q[0] / M_).toFixed(4), +(q[1] / M_).toFixed(4)]);
window.__st = i => { const sh = activeSheet(); return sh.strokes.map(s => ({ id: s.id, t: s.t, k: s.g && s.g.type, w: s.w, txt: s.txt, two: s.two, dash: s.dash, crisp: !!s.crisp, p: mt(s.p), g: s.g && { type: s.g.type, closed: s.g.closed, b: s.g.b, r: s.g.r && s.g.r / M_, c: s.g.c && mt([s.g.c])[0], m: s.g.m && mt([s.g.m])[0], pts: s.g.pts && mt(s.g.pts) }, len: s.g ? pathPoints(pathOf(s)).reduce((t, q, i, a) => i ? t + Math.hypot(q[0] - a[i - 1][0], q[1] - a[i - 1][1]) : 0, 0) / M_ : 0,
  off: s.g ? Math.max(...geoPoints(s.g).map(q => Math.min(...s.p.slice(1).map((r, i) => segDist(q, s.p[i], r))))) / M_ : 0 })); };
window.__bl = () => blocks().map(b => ({ pts: mt(b.pts), h: b.h, area: Math.abs(b.pts.reduce((t, q, i, l) => { const r = l[(i + 1) % l.length]; return t + q[0] * r[1] - r[0] * q[1]; }, 0) / 2) / M_ / M_, ops: (b.ops || b.edits || []).length, sheet: b.sheet, tied: !b.free && shapeRegions(activeSheet()).some(c => c.src === b.src) }));
window.__scr = (x, y, h) => v3d ? project3(toV(T.THREE, x * M_, y * M_, (h || 0))).slice(0, 2) : [x * M_ * V.z + V.x, y * M_ * V.z + V.y];
window.__H = () => H.length; window.__undo = () => undo(); window.__tool = k => { leavePrecise && tool === 'shape' && leavePrecise(); tool = k; renderRail(); };
window.__regions = () => shapeRegions(activeSheet()).length; window.__sheets = () => P.sheets.map(s => s.strokes.length); window.__state = () => ({ tool, tf: tf && tf.kind, sel: !!sel, n: sel ? sel.ids.size : 0, note: !!noteDraft });
window.__theme = d => { S.theme = d; applyTheme(); need(); };
"""
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'; assert src.count(mk) == 1
    open(os.path.join(SITE, 'tl.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    n = [0]; seen = [0]; errs = []
    def check(name, ok, got=''):
        n[0] += 1; errs and len(errs) > seen[0] and print('   error before: ' + errs[-1][:600]); seen[0] = len(errs); print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:900]), flush=True); ok or fails.append(name)
    near = lambda a, b, e=2e-3: abs(a - b) < e
    same = lambda a, b, e=2e-3: len(a) == len(b) and all(math.dist(x[:2], y[:2]) < e for x, y in zip(a, b))
    pset = lambda a, b, e=2e-3: len(a) == len(b) and all(any(math.dist(x[:2], y[:2]) < e for y in b) for x in a)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1194, 'height': 834}); pg.set_default_timeout(4000); pg.on('pageerror', lambda e: errs.append(str(e) + ' ' + str(e.stack)[:700])); m = pg.mouse
            await pg.goto(f'http://localhost:{PORT}/tl.html'); await pg.wait_for_timeout(1500); ev = pg.evaluate
            st = lambda: ev('__st()'); W = lambda t=250: pg.wait_for_timeout(t); at = lambda x, y, h=0: ev('([x,y,h]) => __scr(x,y,h)', [x, y, h])
            async def shot(k): await pg.screenshot(path=f'/tmp/tl_{k}.png')
            async def tap(x, y): q = await at(x, y); await m.click(*q); await W(150)
            async def drag(a, c, px=False, steps=10):
                a = a if px else await at(*a); c = c if px else await at(*c); await m.move(*a); await m.down()
                for i in range(1, steps + 1): await m.move(a[0] + (c[0] - a[0]) * i / steps, a[1] + (c[1] - a[1]) * i / steps)
                await W(60); await m.up(); await W(150)
            async def more(act): await pg.click('[data-act=selMore]'); await W(120); await pg.click(f'#selPop {act if act.startswith("[") else f"[data-act={act}]"}'); await W(200)
            async def bar(k): await pg.click(f'#tfBar [data-tf={k}]'); await W(150)
            async def typed(k, v):
                await pg.click(f'#tfBar .pill[data-tf={k}]'); await W(150); await ev("v => { const i = document.querySelector('#tfIn'); i.value = v; i.dispatchEvent(new Event('change')); }", str(v)); await W(100); await ev("npClose && npClose()"); await W(100)
            dot = lambda k: ev("k => { const r = document.querySelector(`.tfDot[data-k=${k}]`).getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]; }", k)
            for v3 in ('false', 'true'):
                T = '3D: ' if v3 == 'true' else 'plan: '
                async def scene(*adds, block=None, blk=None):
                    await ev(f'__clear({v3})')
                    for a in adds: await ev('g => __add(g)', a) if isinstance(a, dict) else await ev('p => __free(p)', a)
                    if block: await ev('h => __block(h)', block)
                    await ev('__go()'); await W(400); await ev(f"__sel({'true' if block else 'false'})"); await W(400)
                L = {'type': 'poly', 'pts': [[4, 4], [10, 4], [10, 6], [6, 6], [6, 9], [4, 9]], 'closed': True}
                # Flip: exact points mirror, and the drawn line agrees with them; a second flip puts all back.
                await scene(L, {'type': 'circle', 'c': [8, 8], 'r': 0.5}, {'type': 'arc', 'pts': [[4, 11], [8, 11]], 'm': [6, 12]}); s0 = await st()
                await more('[data-act=selFlip][data-v=h]'); s = await st()
                check(T + 'Flip across mirrors a shape exactly', pset(s[0]['g']['pts'], [[14 - x, y] for x, y in L['pts']]) and same([s[1]['g']['c']], [[6, 8]]) and max(q['off'] for q in s) < 2e-3, s)
                await more('[data-act=selFlip][data-v=h]'); s = await st(); check(T + 'and back again', pset(s[0]['g']['pts'], L['pts']), s[0]['g']); await ev('__undo()'); await ev('__undo()'); s = await st(); check(T + 'undo of the flips', pset(s[0]['p'][:-1], s0[0]['p'][:-1]) and await ev('__H()') == 0, s[0])
                await ev('__sel(false)'); await W(); await more('[data-act=selFlip][data-v=v]'); s = await st(); check(T + 'Flip down', same([s[1]['g']['c']], [[8, 8]]) and pset(s[0]['g']['pts'], [[x, 16 - y] for x, y in L['pts']]), s[:2])
                # Scale, typed and dragged.
                await scene(L, {'type': 'circle', 'c': [8, 8], 'r': 0.5}); await more('selScale'); await typed('sw', 12); await shot(('3d' if v3 == 'true' else 'plan') + '_scale'); await bar('apply'); s = await st()
                check(T + 'Scale to a typed width', pset(s[0]['g']['pts'], [[4 + (x - 4) * 2, 4 + (y - 4) * 2] for x, y in L['pts']]) and near(s[1]['g']['r'], 1) and max(q['off'] for q in s) < 5e-3, s)
                await ev('__undo()'); s = await st(); check(T + 'undo of Scale is one step', pset(s[0]['g']['pts'], L['pts']) and await ev('__H()') == 0, s[0]['g'])
                await ev('__sel(false)'); await W(); await more('selScale'); await drag(await dot('c2'), await at(7, 6.5), True)
                await drag(await dot('c0'), await at(1, 1.5), True); await bar('apply'); s = await st(); xs = [q[0] for q in s[0]['g']['pts']]; ys = [q[1] for q in s[0]['g']['pts']]
                check(T + 'two corner drags add up, each from its far corner', near(max(xs) - min(xs), 6, .25) and near(max(xs), 7, .25) and near(max(ys), 6.5, .25), [min(xs), max(xs), max(ys)])
                await ev('__undo()'); await ev('__sel(false)'); await more('selScale'); await typed('sk', 3); await bar('cancel'); s = await st(); check(T + 'Cancel leaves the shape as it was', pset(s[0]['g']['pts'], L['pts']) and await ev('__H()') == 0, s[0]['g'])
                # Repeat.
                R = {'type': 'rect', 'pts': [[4, 4], [6, 5]]}
                await scene(R, block=3); await more('selRepeat'); await typed('n', 4); await typed('v', 3); await shot(('3d' if v3 == 'true' else 'plan') + '_repeat'); await bar('apply'); s = await st(); bl = await ev('__bl()')
                check(T + 'Repeat in a row, blocks with their lines', len(s) == 4 and len(bl) == 4 and sorted(round(min(q[0] for q in x['pts']), 2) for x in bl) == [4, 7, 10, 13] and all(near(x['area'], 2) and x['tied'] and x['h'] == 3 for x in bl), bl)
                await ev('__undo()'); check(T + 'undo of Repeat is one step', len(await st()) == 1 and len(await ev('__bl()')) == 1, '')
                await scene(R); await more('selRepeat'); await bar('grid'); await typed('n', 3); await typed('m', 2); await typed('v', 2.5); await typed('w', 2); await bar('apply'); s = await st(); check(T + 'Repeat in a grid', len(s) == 6 and near(max(q[0] for x in s for q in x['p']), 11) and near(max(q[1] for x in s for q in x['p']), 7), len(s))
                await scene(R); await more('selRepeat'); await bar('ring'); await typed('ring', 6); await typed('c', 3); await bar('apply'); s = await st(); cs = [[sum(q[i] for q in x['p'][:4]) / 4 for i in (0, 1)] for x in s]; mid = [sum(c[i] for c in cs) / len(cs) for i in (0, 1)]
                check(T + 'Repeat around a circle', len(s) == 6 and all(near(math.dist(c, mid), 3, 1e-2) for c in cs) and max(x['off'] for x in s) < 2e-3, cs)
                await scene(R); await more('selRepeat'); d = await dot('v'); q = await at(5 + 4, 4.5); await drag(d, q, True); await bar('apply'); s = await st(); xs = sorted(min(q[0] for q in x['p']) for x in s); check(T + 'spacing by dragging', len(xs) == 3 and near(xs[1] - xs[0], 4, .15), xs)
                # Block with an edit scales and flips whole.
                await scene(L, block=3); await more('selScale'); await typed('sk', 1.5); await bar('apply'); bl = await ev('__bl()'); check(T + 'Scale takes the block along, at its own height', near(bl[0]['area'], 18 * 2.25, .01) and bl[0]['h'] == 3, bl)
                await more('[data-act=selFlip][data-v=h]'); bl = await ev('__bl()'); check(T + 'Flip takes the block along', near(bl[0]['area'], 40.5, .01) and near(min(q[0] for q in bl[0]['pts']), 4) and bl[0]['tied'], bl); await shot(('3d' if v3 == 'true' else 'plan') + '_block')
                # Clean up, smooth, to sheet.
                wob = lambda a, c, k=30: [[a[0] + (c[0] - a[0]) * i / k + .03 * math.sin(i * 1.7), a[1] + (c[1] - a[1]) * i / k + .03 * math.cos(i * 2.3)] for i in range(k + 1)]
                await scene(wob([3, 4], [9, 4.1]), wob([9.1, 3.9], [9, 8]), wob([9.05, 8.1], [3, 8]), wob([3.05, 8.05], [3.1, 3.95])); await more('selClean'); s = await st(); g = [x['g'] for x in s]
                ends = [q for x in g if x for q in x['pts']]; check(T + 'Clean up: four rough lines become a true rectangle', all(g) and len({(round(x, 3), round(y, 3)) for x, y in ends}) == 4 and all(min(abs(x['pts'][0][0] - x['pts'][1][0]), abs(x['pts'][0][1] - x['pts'][1][1])) < 1e-3 for x in g) and await ev('__regions()') == 1, g)
                await ev('__undo()'); check(T + 'undo of Clean up', all(not x['g'] for x in await st()), '')
                circ = [[8 + (2 + .05 * math.sin(i)) * math.cos(i * math.pi / 20), 8 + (2 + .05 * math.cos(i * 2)) * math.sin(i * math.pi / 20)] for i in range(41)]; half = [[3 + 2 * math.cos(math.pi + i * math.pi / 30), 4 + 2 * math.sin(math.pi + i * math.pi / 30) + .02 * math.sin(i)] for i in range(31)]
                await scene(circ, half, wob([1, 9], [4, 9]) + wob([4, 9], [4, 12])[1:]); await more('selClean'); s = await st(); g = [x['g'] or {} for x in s]
                check(T + 'Clean up: a circle, an arc and an L', [x.get('type') for x in g] == ['circle', 'arc', 'poly'] and near(g[0]['r'], 2, .1) and len(g[2]['pts']) == 3 and same([g[2]['pts'][1]], [[4, 9]], .1), g)
                wave = [[3 + i * .2, 5 + math.sin(i / 3) + (.05 if i % 2 else 0)] for i in range(40)]; await scene(wave); await more('selClean'); s = await st(); check(T + 'Clean up: a curve stays a curve', not s[0]['g'] and same([s[0]['p'][0]], [wave[0]], .1), s[0])
                await scene(wave); await more('selSmooth'); await W(); check(T + 'Smooth opens', await pg.is_visible('#selPop input[type=range]') or await pg.is_visible('#selPop'), ''); await shot(('3d' if v3 == 'true' else 'plan') + '_smooth')
                await scene(L, block=3); await more('selPopSheet'); await shot(('3d' if v3 == 'true' else 'plan') + '_sheet'); await pg.click('#selPop [data-act=selToSheet] >> nth=-1'); await W(400); check(T + 'To sheet moves the lines', (await ev('__sheets()'))[0] == 0 and sum(await ev('__sheets()')) == 1, await ev('__sheets()'))
                # Trim and extend, by taps.
                H = {'type': 'line', 'pts': [[3, 6], [13, 6]]}; V1 = {'type': 'line', 'pts': [[6, 3], [6, 9]]}; V2 = {'type': 'line', 'pts': [[10, 3], [10, 9]]}
                await scene(H, V1, V2); await more('selTrim'); await tap(8, 6); s = await st(); ln = sorted(x['g']['pts'] for x in s); check(T + 'Trim the middle out of a line', len(s) == 4 and all(x['g']['type'] == 'line' for x in s) and any(pset(l, [[3, 6], [6, 6]]) for l in ln) and any(pset(l, [[10, 6], [13, 6]]) for l in ln), ln)
                await tap(12, 6); s = await st(); check(T + 'a piece with nothing crossing it stays', len(s) == 4, len(s)); await ev('__undo()'); s = await st(); check(T + 'undo while trimming keeps the tool', len(s) == 3 and (await ev('__state()'))['tf'] == 'trim', await ev('__state()'))
                await scene({'type': 'circle', 'c': [8, 6], 'r': 2}, {'type': 'line', 'pts': [[8, 2], [8, 10]]}, {'type': 'rect', 'pts': [[12, 3], [15, 8]]}, {'type': 'line', 'pts': [[11, 5], [16, 5]]}); await more('selTrim'); await tap(6, 6); await tap(12, 4); s = await st()
                a = next((x for x in s if x['g']['type'] == 'arc'), None); q = next((x for x in s if x['g']['type'] == 'poly'), None)
                check(T + 'Trim a circle to a half circle', a and near(a['len'], 2 * math.pi, .01) and same([a['g']['m']], [[10, 6]]) and pset(a['g']['pts'], [[8, 4], [8, 8]]) and a['off'] < 5e-3, a and a['g'])
                check(T + 'Trim a rectangle', q and pset(q['g']['pts'], [[15, 5], [15, 8], [12, 8], [12, 5]]), q and q['g']); await shot(('3d' if v3 == 'true' else 'plan') + '_trim')
                await scene({'type': 'line', 'pts': [[3, 6], [7, 6]]}, {'type': 'circle', 'c': [12, 6], 'r': 2}, wob([3, 9], [7.5, 9]), {'type': 'arc', 'pts': [[4, 3], [6, 1]], 'm': [6 - math.sqrt(2), 3 - math.sqrt(2)]}, {'type': 'line', 'pts': [[8, 0], [8, 12]]}); await ev('__H()'); await more('selTrim'); await bar('extend'); await tap(6.8, 6); await tap(7.4, 9); await tap(5.9, 1.05); s = await st()
                check(T + 'Extend a line to the next one', pset(s[0]['g']['pts'], [[3, 6], [8, 6]]), s[0]['g']); check(T + 'Extend a freehand line', near(s[2]['p'][-1][0], 8) and not s[2]['g'], s[2]['p'][-2:]); check(T + 'Extend an arc round its own circle', s[3]['g']['type'] == 'arc' and pset(s[3]['g']['pts'], [[4, 3], [8, 3]]) and near(s[3]['len'], 2 * math.pi, .01) and same([s[3]['g']['m']], [[6, 1]]), s[3]['g'])
                await bar('cancel'); check(T + 'Done ends Trim', (await ev('__state()'))['tf'] is None, '')
                await scene(wob([3, 6], [13, 6], 60), V1, V2); await more('selTrim'); await tap(8, 6); s = await st(); fr = [x for x in s if not x['g']]; check(T + 'Trim a freehand line', len(fr) == 2 and near(max(q[0] for q in fr[0]['p']), 6, .01) and near(min(q[0] for q in fr[1]['p']), 10, .01), [(x['p'][0], x['p'][-1]) for x in fr])
                await shot(('3d' if v3 == 'true' else 'plan') + '_free')
            # Text, dimensions, arrows: plan.
            await ev('__clear(false)'); await ev('__go()'); await W(300); await ev("g => __add(g)", {'type': 'rect', 'pts': [[4, 4], [12, 9]]})
            await pg.click('[data-act=noteBtn]'); await W(150); await pg.click('[data-act=noteBtn]'); await W(150); await shot('notes'); await pg.click('[data-act=note][data-v=text]'); await W(150); await tap(6, 6)
            await pg.fill('#noteIn', 'Living\nroom'); await shot('textbox'); await pg.click('[data-dlg=ok]'); await W(300); s = await st(); check('Text is written where it was tapped', len(s) == 2 and s[1]['t'] == 'text' and s[1]['txt'] == 'Living\nroom' and near(s[1]['p'][0][0], 6), s[1:])
            c = [sum(q[i] for q in s[1]['p']) / 4 for i in (0, 1)]; await tap(*c); check('a tap on text opens it', await pg.input_value('#noteIn') == 'Living\nroom', ''); await pg.fill('#noteIn', 'Hall'); await pg.click('[data-dlg=ok]'); await W(300); s = await st(); check('and changes it', len(s) == 2 and s[1]['txt'] == 'Hall', s)
            await tap(9, 7); await pg.click('[data-dlg=cancel]'); await W(300); check('Cancel writes nothing', len(await st()) == 2, '')
            await pg.click('[data-act=noteBtn]'); await W(150); await pg.click('[data-act=note][data-v=dimension]'); await W(150); await tap(8, 4); check('tapping a side picks its length', (await ev('__state()'))['note'], ''); await tap(8, 3); s = await st(); d = s[-1]; check('Dimension on a side', d['t'] == 'dimension' and pset([d['p'][0], d['p'][3]], [[4, 4], [12, 4]]) and near(d['p'][1][1], 3, .06), d)
            await drag([4.1, 4.1], [4.05, 8.95]); await tap(3, 6); s = await st(); d = s[-1]; check('Dimension drawn, snapped to the corners', len(s) == 4 and pset([d['p'][0], d['p'][3]], [[4, 4], [4, 9]]), d)
            await pg.click('[data-act=noteBtn]'); await W(150); await pg.click('[data-act=note][data-v=arrow]'); await W(150); await drag([14, 7], [10, 7.05]); s = await st(); d = s[-1]; check('Arrow straightens', d['t'] == 'arrow' and len(d['p']) == 2, d)
            q = [await at(14 - i * .15, 10 - math.sin(i / 20 * math.pi)) for i in range(21)]; await m.move(*q[0]); await m.down()
            for r in q: await m.move(*r)
            await m.up(); await W(); s = await st(); check('a curved arrow stays curved', s[-1]['t'] == 'arrow' and len(s[-1]['p']) > 4, s[-1]); check('notes are not outlines', await ev('__regions()') == 1, await ev('__regions()'))
            await pg.keyboard.press('Escape'); await m.move(900, 700); await W(200); await shot('sheet_light')
            await ev('__sel(false)'); await W(300); await shot('sheet_sel'); k0 = await st(); await more('[data-act=selFlip][data-v=h]'); await W(); await shot('sheet_flip'); s = await st(); check('text is not mirrored', next(x for x in s if x['t'] == 'text')['p'][1][0] > next(x for x in s if x['t'] == 'text')['p'][0][0], [x['p'] for x in s if x['t'] == 'text'])
            await more('selScale'); await typed('sk', 2); await bar('apply'); s = await st(); t0 = next(x for x in k0 if x['t'] == 'text'); t1 = next(x for x in s if x['t'] == 'text'); check('text scales', near(t1['w'], t0['w'] * 2, .01), [t0['w'], t1['w']]); await ev('__undo()')
            await ev("__sel(false, [__st().find(x => x.t === 'text').id])"); await W(); await pg.click('[data-act=selText]'); await W(150); check('the pencil opens picked text', await pg.input_value('#noteIn') == 'Hall', ''); await pg.click('[data-dlg=cancel]')
            await ev("__sel(false)"); await pg.click('[data-act=selMore]'); await W(200); await shot('more')
            await pg.set_viewport_size({'width': 834, 'height': 1112}); await W(300); await ev('__sel(false)'); await W(300); await shot('portrait')
            over = "() => { const r = s => { const e = document.querySelector(s); if (!e || !e.getClientRects().length) return null; return e.getBoundingClientRect(); }, bars = ['#selbar', '#tfBar', '#editBar'].map(r).filter(Boolean), out = []; for (const b of bars) for (const s of ['#vcube', '#areas', '#rail']) { const q = r(s); if (q && b.left < q.right && b.right > q.left && b.top < q.bottom && b.bottom > q.top) out.push(s); } return [bars.length, out]; }"
            for w in (834, 744):
                await pg.set_viewport_size({'width': w, 'height': 1112})
                for v3 in ('false', 'true'):
                    await ev(f'__clear({v3})'); await ev('g => __add(g)', {'type': 'rect', 'pts': [[3, 4], [6, 6]]}); await ev('__block(3)'); await ev('__go()'); await W(400); await ev('__sel(true)'); await W(400); k = 'portrait%d%s' % (w, '_3d' if v3 == 'true' else ''); await shot(k)
                    check(f'{w} wide: the selection bar is clear of everything' + (' in 3D' if v3 == 'true' else ''), (await ev(over)) == [1, []], await ev(over)); await more('selRepeat'); await bar('grid'); await shot(k + '_grid')
                    check(f'{w} wide: the Repeat bar is clear of everything' + (' in 3D' if v3 == 'true' else ''), (await ev(over)) == [1, []], await ev(over)); await bar('cancel')
            check('no errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f'\n{n[0] - len(fails)}/{n[0]} passed'); return 1 if fails else 0
sys.exit(asyncio.run(main()))
