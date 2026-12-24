"""Layers (0.9.13), through the real buttons, taps, drags and Pencil strokes, in plan and in 3D: switching off, opacity, order, moving
things between layers, lines at several heights on one layer, copies, delete and undo, and projects saved with the old trace sheets.
Usage: ui_layers.py [plan|3d|rest], all of it without a part; the parts can run side by side. Pictures: /tmp/ly_*.png."""
import asyncio, io, json, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PART = sys.argv[1] if len(sys.argv) > 1 else ''; PORT = 8823 + ['', 'plan', '3d', 'rest'].index(PART); PAGE = f'ly{PART}.html'
HOOK = """const M_ = PXM;
window.__new = async in3d => { if (tf) endTf(false); if (v3d) { exit3D(); camFromPlan(); } clearSel(); blkSel = faceSel = faceEd = null; load(blank('T')); sheetsOpen = true; renderSheets(); tool = 'fineliner'; renderRail(); V.z = 2; V.x = 60; V.y = 90; P.grid.style = 'none'; need(); build3D(); if (in3d) { await enter3D(); T.cam.th = .5; T.cam.ph = .8; build3D(); } };
window.__add = (i, g, c, z, w) => { const q = p => [p[0] * M_, p[1] * M_], o = Object.assign({}, g); o.pts = g.pts.map(q); const s = atZ(preciseStroke(o), z || 0); if (c) s.c = c; if (w) s.w = w; P.sheets[i].strokes = P.sheets[i].strokes.concat([s]); need(); build3D(); return s.id; };
window.__block = (i, h) => { const sh = P.sheets[i]; for (const c of shapeRegions(sh)) P.blocks.push(atZ({ id: uid(), sheet: sh.id, src: c.src, pts: c.pts, holes: c.holes, clean: true, fit: true, h, name: 'Block ' + (P.blocks.length + 1) }, zOf(c))); build3D(); need(); };
window.__L = () => P.sheets.map(s => ({ name: s.name, id: s.id, h: s.height, op: opOf(s), on: s.visible, act: s.id === P.active, n: s.strokes.length, z: s.strokes.map(k => s.height + zOf(k)), b: blocks().filter(b => b.sheet === s.id).map(b => ({ base: baseOf(b), h: b.h, free: !!b.free, tied: shapeRegions(s).some(c => c.src === b.src) })), shapes: shapeRegions(s).filter(c => !c.wholeOnly).length }));
window.__scr = (x, y, h) => v3d ? project3(toV(T.THREE, x * M_, y * M_, h || 0)).slice(0, 2) : [x * M_ * V.z + V.x, y * M_ * V.z + V.y];
window.__tool = k => { tool = k; renderRail(); }; window.__undo = () => undo(); window.__redo = () => redo(); window.__H = () => H.length;
window.__sel = () => sel && { n: sel.ids.size, b: sel.blocks.size, z: selZ(), sheet: sel.sheet };
window.__pickAll = i => { tool = 'cutter'; const sh = P.sheets[i]; P.active = sh.id; sel = { sheet: sh.id, ids: new Set(sh.strokes.map(s => s.id)), blocks: new Set(blocks().filter(b => b.sheet === sh.id).map(b => b.id)), dx: 0, dy: 0, rot: 0, loop: null, mode: 'touch', xf: true }; sel.pv = selCentre(); renderSelbar(); document.body.classList.add('selon'); renderRail(); need(); build3D(); };
window.__face = () => faceSel && { z: faceSel.z || 0 }; window.__blk = () => blocks().map(b => ({ base: baseOf(b), h: b.h, z: b.z || 0 }));
window.__load = p => { load(p); return true; }; window.__save = async () => { await saveNow(); return P.id; }; window.__open = async id => { load(await getOne('projects', id)); };
window.__view = () => ({ v3d, a: T && T.gBlocks.children.filter(o => o.userData.kind === 'block').map(o => [o.material.opacity, o.castShadow]) });
window.__chrome = on => { document.body.style.setProperty('--x', 0); document.querySelectorAll('.panel,.chrome,#toast').forEach(e => { e.style.visibility = on ? '' : 'hidden'; }); };
window.__cam = (th, ph, d) => { frameAll(); T.cam.th = th; T.cam.ph = ph; if (d) T.cam.d = d; build3D(); };
window.__lift = (i, h) => { P.sheets[i].height = h; renderSheets(); build3D(); }; window.__drop = () => clearSel(); window.__npc = () => npClose(); window.__pull = h => { const before = blocks().slice(); blockFromFace(h); recordBlocks(before); build3D(); };
window.__strays = () => blocks().filter(b => !P.sheets.some(s => s.id === b.sheet)).length;
"""
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'; assert src.count(mk) == 1
    open(os.path.join(SITE, PAGE), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []; n = [0]; errs = []; seen = [0]
    def check(name, ok, got=''):
        n[0] += 1; len(errs) > seen[0] and print('   error before: ' + errs[-1][:600]); seen[0] = len(errs); print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:700]), flush=True); ok or fails.append(name)
    near = lambda a, b, e=1e-3: abs(a - b) < e
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1194, 'height': 834}); pg.set_default_timeout(4000); pg.on('pageerror', lambda e: errs.append(str(e) + ' ' + str(e.stack)[:700])); m = pg.mouse
            await pg.goto(f'http://localhost:{PORT}/{PAGE}'); await pg.wait_for_timeout(1500); ev = pg.evaluate
            W = lambda t=250: pg.wait_for_timeout(t); L = lambda: ev('__L()'); at = lambda x, y, h=0: ev('([x,y,h]) => __scr(x,y,h)', [x, y, h])
            async def add(i, g, c=None, z=0, w=None): return await ev('([i,g,c,z,w]) => __add(i,g,c,z,w)', [i, g, c, z, w])
            async def act(a, v=None): await pg.click(f'[data-act={a}]' + (f'[data-v="{v}"]' if v else '')); await W(200)
            async def pic():
                await ev('__chrome(false)'); await W(500); im = Image.open(io.BytesIO(await pg.screenshot())).convert('RGB'); await ev('__chrome(true)'); return im
            async def dark(x, y, h=0, im=None):   # how dark the darkest pixel near a point is, 0 to 255
                im = im or await pic(); q = await at(x, y, h); return 255 - min(sum(im.getpixel((int(q[0]) + i, int(q[1]) + j))) / 3 for i in range(-3, 4) for j in range(-3, 4))
            async def slide(i, v):
                l = (await L())[i]; await act('fade', l['id']); await ev("([id,v]) => { const r = document.querySelector(`[data-op='${id}']`); r.value = v; r.dispatchEvent(new Event('input')); }", [l['id'], v]); await W(200)
            async def pen(pts, h=0, alt=False):   # the Pencil: the mouse in plan, the mouse with alt held in 3D
                q = [await at(*c, h) for c in pts]; alt and await pg.keyboard.down('Alt'); await m.move(*q[0]); await m.down()
                for a, c in zip(q, q[1:]):
                    for i in range(1, 9): await m.move(a[0] + (c[0] - a[0]) * i / 8, a[1] + (c[1] - a[1]) * i / 8)
                await m.up(); alt and await pg.keyboard.up('Alt'); await W()
            line = lambda a, c: {'type': 'line', 'pts': [a, c]}; rect = lambda a, c: {'type': 'rect', 'pts': [a, c]}
            for v3 in {'': ('false', 'true'), 'plan': ('false',), '3d': ('true',), 'rest': ()}[PART]:
                T = '3D: ' if v3 == 'true' else 'plan: '; d3 = v3 == 'true'; shot = lambda k: pg.screenshot(path=f"/tmp/ly_{'3d' if d3 else 'plan'}_{k}.png")
                # New layers sit on the current one, at its height, and are steps to undo.
                await ev(f'__new({v3})'); await W(500); await act('addSheet'); l = await L()
                check(T + 'a new layer goes on top, at the same height, and is current', len(l) == 2 and l[1]['h'] == l[0]['h'] == 0 and l[1]['act'] and l[1]['name'] == 'Layer 2', l)
                await ev('__undo()'); l = await L(); check(T + 'undo takes it away', len(l) == 1 and l[0]['act'], l); await ev('__redo()'); l = await L(); check(T + 'redo brings it back', len(l) == 2 and l[1]['act'], l)
                # Off means off, the current layer too; drawing on it puts it back on.
                await add(0, line([3, 4], [12, 4]), '#1D1D1F', 0, 6); await add(1, line([3, 8], [12, 8]), '#1D1D1F', 0, 6); await add(1, line([8, 3], [8, 10]), '#1D1D1F', 0, 6); await W(400)
                im = await pic(); full = await dark(5, 8, 0, im); check(T + 'both layers show', await dark(5, 4, 0, im) > 150 and full > 150, full)
                await act('eye', l[1]['id']); im = await pic(); check(T + 'the current layer switches off', await dark(5, 8, 0, im) < 30 and await dark(5, 4, 0, im) > 150, await dark(5, 8, 0, im))
                await pen([[4, 6], [7, 6]], 0, d3); l = await L(); check(T + 'drawing on it switches it back on', l[1]['on'] and l[1]['n'] == 3, l); await ev('__undo()')
                # Opacity, even where lines cross.
                await slide(1, 40); im = await pic(); a, x, o = await dark(5, 8, 0, im), await dark(8, 8, 0, im), await dark(5, 4, 0, im); await shot('opacity')
                check(T + 'opacity fades the layer and no other', near(a / full, .4, .08) and o > 150, [a, full, o]); check(T + 'crossing lines fade evenly', near(a, x, 12), [a, x]); check(T + 'the row says 40%', '40%' in await pg.inner_text('#sheets'), '')
                await slide(1, 100) if await pg.locator('[data-op]').count() == 0 else await ev("() => { const r = document.querySelector('[data-op]'); r.value = 100; r.dispatchEvent(new Event('input')); }"); im = await pic(); check(T + 'and back to full', near(await dark(5, 8, 0, im), full, 8), '')
                # Order.
                await ev(f'__new({v3})'); await W(300); await act('addSheet'); await add(0, line([3, 6], [12, 6]), '#C8372D', 0, 16); await add(1, line([8, 3], [8, 10]), '#2D55C8', 0, 16); await W(400)
                q = await at(8, 6); px = (await pic()).getpixel((int(q[0]), int(q[1]))); check(T + 'the top layer draws over the others', px[2] > px[0] + 60, px)
                g = await pg.locator('.lgrip').first.bounding_box(); g2 = await pg.locator('.lgrip').last.bounding_box(); await m.move(g['x'] + 10, g['y'] + 22); await m.down(); await m.move(g['x'] + 10, g['y'] + 36); await m.move(g2['x'] + 10, g2['y'] + 34, steps=6); await shot('drag'); await m.up(); await W(300)
                l = await L(); px = (await pic()).getpixel((int(q[0]), int(q[1]))); check(T + 'dragging a layer down puts it underneath', [x['name'] for x in l] == ['Layer 2', 'Layer 1'] and px[0] > px[2] + 60, [px, l]); await ev('__undo()'); check(T + 'undo of the order', [x['name'] for x in await L()] == ['Layer 1', 'Layer 2'], '')
                # The grip is live: the row follows the finger, the others step aside, the drawing changes before it is let go.
                await act('addSheet'); await act('addSheet'); nm = lambda q: [x['name'] for x in q]; l0 = await L(); await act('fade', l0[2]['id'])
                rows = lambda: ev("() => Object.fromEntries([...document.querySelectorAll('.lrow')].map(o => [o.querySelector('.nm').textContent, o.getBoundingClientRect().top]))"); r0 = await rows()
                g = await pg.locator('.lgrip').last.bounding_box(); check(T + 'the dots are big enough for a finger', g['width'] >= 36 and g['height'] >= 44, g); gx, gy = g['x'] + 14, g['y'] + 22; await m.move(gx, gy); await m.down(); off = []
                for d in (3, 11, 24, 47, 60): await m.move(gx, gy - d); off.append(round((await rows())['Layer 1'] - r0['Layer 1'] + d, 1))
                check(T + 'the row stays under the finger', max(map(abs, off)) < 1, off); await W(300); r1 = await rows(); check(T + 'the row it passes steps aside', r1['Layer 2'] > r0['Layer 2'] + 30 and near(r1['Layer 4'], r0['Layer 4'], 1), [r0, r1]); await shot('live')
                px = (await pic()).getpixel((int(q[0]), int(q[1]))); check(T + 'the drawing changes while it is held', px[0] > px[2] + 60 and nm(await L()) == ['Layer 2', 'Layer 1', 'Layer 3', 'Layer 4'], [px, nm(await L())])
                await m.move(gx, gy, steps=4); await W(200); px = (await pic()).getpixel((int(q[0]), int(q[1]))); check(T + 'and changes back when it goes back', px[2] > px[0] + 60 and nm(await L()) == nm(l0), px)
                h = await ev('__H()'); await m.move(gx, gy - 400, steps=8); await W(100); r1 = await rows(); check(T + 'it stops at the top of the list', near(r1['Layer 1'], r0['Layer 4'], 1), [r0, r1]); await m.up(); await W(350); l1 = await L()
                check(T + 'let go, it lands there as one step', nm(l1) == ['Layer 2', 'Layer 3', 'Layer 4', 'Layer 1'] and await ev('__H()') == h + 1 and await pg.locator('.lrow.drag').count() == 0 and (await rows())['Layer 1'] == r0['Layer 4'], nm(l1))
                check(T + 'the current layer stays the same', [x['name'] for x in l1 if x['act']] == [x['name'] for x in l0 if x['act']], l1); await ev('__undo()'); check(T + 'undo puts it back', nm(await L()) == nm(l0), nm(await L()))
                g = await pg.locator('.lgrip').first.bounding_box(); await m.move(g['x'] + 14, g['y'] + 22); await m.down(); await m.move(g['x'] + 14, g['y'] + 90, steps=4); await ev("() => document.querySelector('.lrow.drag .lgrip').dispatchEvent(new PointerEvent('pointercancel', { pointerId: 1 }))"); await m.up(); await W(350); check(T + 'an interrupted drag changes nothing', nm(await L()) == nm(l0) and await ev('__H()') == h, nm(await L()))
                await act('sheetMenu', l0[0]['id']); a, c = await pg.locator('#sheetMenu').bounding_box(), await pg.locator('#sheets').bounding_box(); check(T + 'the menu leaves the list in view, with no Up or Down', a['x'] + a['width'] <= c['x'] and await pg.locator('[data-act=shMove]').count() == 0, [a, c])
                # Moving between layers at different heights leaves things where they are.
                await ev(f'__new({v3})'); await act('addSheet'); await ev('__lift(1, 4.5)'); await add(0, rect([4, 4], [9, 8])); await ev('__block(0, 6)'); await ev('__pickAll(0)'); await W(300)
                await pg.click('[data-act=selMore]'); await W(120); await pg.click('#selPop [data-act=selPopSheet]'); await W(150); await shot('picker'); await pg.click('#selPop [data-act=selToSheet] >> nth=0'); await W(400); l = await L()
                check(T + 'lines and block move to another layer and stay put', l[0]['n'] == 0 and l[1]['z'] == [0] and l[1]['b'] == [{'base': 0, 'h': 6, 'free': False, 'tied': True}], l); await ev('__undo()'); l = await L(); check(T + 'undo of the move', l[0]['b'] and l[0]['b'][0]['tied'] and l[1]['n'] == 0, l)
                await ev('__pickAll(0)'); await W(200); await pg.click('[data-act=selMore]'); await pg.click('#selPop [data-act=selPopSheet]'); await pg.click('#selPop [data-v=__new]'); await W(300); l = await L(); check(T + 'or to a new layer', len(l) == 3 and l[1]['n'] == 1 and len(l[1]['b']) == 1, l); await ev('__undo()'); check(T + 'undo takes the new layer too', len(await L()) == 2, '')
                # Blocks fade and hide with their layer.
                await slide(0, 30); vw = await ev('__view()'); check(T + 'a block fades with its layer', all(near(a, .3) and not s for a, s in vw['a']) and vw['a'], vw); await shot('block'); await ev("() => { const r = document.querySelector('[data-op]'); r.value = 100; r.dispatchEvent(new Event('input')); }"); vw = await ev('__view()'); check(T + 'and is solid again', vw['a'] == [[1, True]], vw)
                await act('eye', l[0]['id']); check(T + 'a block hides with its layer', (await ev('__view()'))['a'] == [], ''); await act('eye', l[0]['id'])
                # Copy, delete, undo.
                await act('sheetMenu', l[0]['id']); await shot('menu'); await act('shDup', l[0]['id']); l = await L(); check(T + 'a copied layer has its lines and blocks', len(l) == 3 and l[1]['name'] == 'Layer 1 copy' and l[1]['n'] == 1 and l[1]['b'][0]['tied'] and l[1]['h'] == 0, l)
                await act('sheetMenu', l[0]['id']); await act('shDel', l[0]['id']); await pg.click('[data-dlg=ok]'); await W(300); l = await L(); check(T + 'delete takes everything on it', len(l) == 2 and await ev('__strays()') == 0 and len(await ev('__blk()')) == 1, l)
                await ev('__undo()'); l = await L(); check(T + 'undo brings it all back', len(l) == 3 and l[0]['n'] == 1 and len(l[0]['b']) == 1, l); await ev('__undo()'); l = await L(); check(T + 'undo of the copy', len(l) == 2 and len(await ev('__blk()')) == 1, l)
                # Height, typed on the number pad.
                await act('sheetMenu', l[0]['id']); await pg.click('#layH'); await W(200); await shot('height'); await ev("() => { const i = document.querySelector('#layH'); i.value = 3; i.dispatchEvent(new Event('change')); __npc(); }"); await W(200); l = await L(); check(T + 'a layer\'s height lifts all on it', l[0]['z'] == [3] and l[0]['b'][0]['base'] == 3 and '+3 m' in await pg.inner_text('#sheets'), l)
                # The same outline at two heights on one layer.
                await ev(f'__new({v3})'); await add(0, rect([4, 4], [9, 8])); await add(0, rect([4, 4], [9, 8]), None, 6); await add(0, line([2, 6], [6, 6]), None, 3); l = await L(); check(T + 'lines at different heights make their own shapes', l[0]['shapes'] == 2 and l[0]['z'] == [0, 6, 3], l)
            if PART in ('', 'rest'):
                shot = lambda k: pg.screenshot(path=f'/tmp/ly_3d_{k}.png')
                # 3D, one layer with two outlines, the upper at 6 m.
                await ev('__new(true)'); await add(0, rect([4, 4], [9, 8]), None, 0); await add(0, rect([4, 12], [9, 16]), None, 6); await ev('__cam(.4, .8)'); await W(500); await shot('heights')
                check('3D: lines show at their own height', await dark(6.5, 16, 6) > 100 and await dark(6.5, 4, 0) > 100, [await dark(6.5, 16, 6), await dark(6.5, 4, 0)])
                await m.click(*await at(6.5, 14, 6)); await W(300); check('3D: a tap picks the upper shape', (await ev('__face()') or {}).get('z') == 6, await ev('__face()'))
                await ev('__pull(4)'); await W(200); check('3D: its block stands at 6 m', [(x['base'], x['h']) for x in await ev('__blk()')] == [(6, 4)], await ev('__blk()')); await shot('raised'); await ev('__undo()'); await W(200)
                await ev("__tool('cutter')"); q = await at(6.5, 14, 6); await pg.keyboard.down('Alt'); await m.click(*q); await pg.keyboard.up('Alt'); await W(300); s = await ev('__sel()'); check('3D: the selection tool picks it at its height', s and s['n'] == 1 and s['z'] == 6, s); await W(300); await shot('picked')
                check('3D: picked lines stay at their height', await dark(6.5, 16, 6) > 100, await dark(6.5, 16, 6))
                await ev('__pickAll(0)'); await W(500); im = await pic(); check('3D: picked together, each keeps its height', await dark(6.5, 16, 6, im) > 100 and await dark(6.5, 4, 0, im) > 100, [await dark(6.5, 16, 6, im), await dark(6.5, 4, 0, im)]); await shot('both'); await ev('__drop()')
                await ev("__tool('eraser')"); await pen([[6, 16], [7, 16]], 6, True); l = await L(); check('3D: the eraser works on the upper lines', l[0]['z'].count(6) != 1 and l[0]['z'].count(0) == 1, l)
                await ev("__tool('fineliner')"); await pen([[4, 10], [9, 10]], 0, True); l = await L(); check('3D: new lines go on the layer\'s own height', l[0]['z'].count(0) == 2, l)
                pid = await ev('__save()'); a = await L(); await pg.reload(); await W(1500); await ev('id => __open(id)', pid); await W(300); check('heights and layers are saved', await L() == a, '')
                # AK's own projects, from before layers.
                for f in sorted(os.listdir(os.path.join(HERE, 'fixtures'))):
                    d = json.load(open(os.path.join(HERE, 'fixtures', f))); d = d.get('project', d)
                    if not isinstance(d, dict) or 'sheets' not in d: continue
                    H = {s['id']: s['height'] for s in d['sheets']}; keep = json.loads(json.dumps(d)); await ev('p => __load(p)', d); await W(300); l = await L()
                    want = sorted((s['name'], s['height'], len([k for k in s['strokes']])) for s in keep['sheets']); got = sorted((x['name'], x['h'], x['n']) for x in l)
                    check(f + ': layers keep names, heights and lines', [w[:2] for w in want] == [g[:2] for g in got] and all(g[2] <= w[2] and g[2] >= w[2] - 20 for w, g in zip(want, got)) and [x['h'] for x in l] == sorted(x['h'] for x in l), [want, got])
                    bl = await ev('__blk()'); check(f + ': blocks stay at their height', [(x['base'], round(x['h'], 3)) for x in bl] == [(H[k['sheet']], round(k['h'], 3)) for k in keep.get('blocks', [])], bl)
            check('no errors', not errs, errs[:2]); await b.close()
    finally: srv.terminate(); os.remove(os.path.join(SITE, PAGE))
    print(f'\n{n[0] - len(fails)}/{n[0]} checks passed'); sys.exit(bool(fails))
asyncio.run(main())
