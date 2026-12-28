"""Leaning walls and curved roofs (0.9.56), driven through the screen as a hand would.
 1. The Shape button opens a bar and a dot: dragged, it leans all the walls; a tapped wall leans on its own; sizes are typed.
 2. Arched, swept and dipped roofs, raised by their dot, turned, typed. Floors and areas are counted.
 3. Faces of a leaning block are drawn on, pushed and split; its floors are picked; undo and reload keep it all.
 4. Snapping marks, the elevation, the PDF sheets and both export files take the new shapes.
Pictures: OUT (default /tmp/fm)/*.png."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 9006); OUT = os.environ.get('OUT') or '/tmp/fm'
HELP = r"""
window.__drag = (type, a, b, n = 12) => { const c = T.c, go = (t, q) => c.dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerType: type, pointerId: 21, isPrimary: true, button: t === 'pointermove' ? -1 : 0, buttons: 1, clientX: q[0], clientY: q[1], pressure: 0.5 }));
  go('pointerdown', a); for (let i = 1; i <= n; i++) go('pointermove', [a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n]); go('pointerup', b); };
window.__tap = (type, a) => __drag(type, a, a, 0);
window.__at = (x, y, z) => project3(toThree(T.THREE, [x, y, z])).slice(0, 2);
window.__mk = (id, x, y, w, d, n) => withFloors({ id, sheet: P.sheets[0].id, src: 't' + id, free: true, pts: [[x, y], [x + w, y], [x + w, y + d], [x, y + d]].map(q => q.map(v => v * PXM)), clean: true, fit: true, h: 0.1, name: 'Block ' + id }, n);
window.__set = l => { faceEd = null; blkSel = null; P.blocks = l; H.length = 0; F.length = 0; clearSel(); build3D(); refreshPill(); };
window.__cam = o => { Object.assign(T.cam, { th: 0.5, ph: 1.05, d: 42, tx: 6, ty: 5, tz: 4, axo: false, elev: null, two: false }, o || {}); placeCamera(); render3D(); refreshPill(); };
window.__v = () => blocks().map(b => Math.round(volumeOf(b) * 100) / 100);
"""
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src
    open(os.path.join(SITE, 'fm.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1204, 'height': 1000}, has_touch=True); pg = await ctx.new_page(); pg.set_default_timeout(4000); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            ev = lambda s: pg.evaluate('s => __in(s)', s); settle = lambda ms=350: pg.wait_for_timeout(ms); shot = lambda n: pg.screenshot(path=f'{OUT}/{n}.png')
            async def start():
                await pg.goto(f'http://localhost:{PORT}/fm.html'); await pg.wait_for_timeout(1500); await ev('ensureManifold().then(() => 1)'); await ev('(() => {' + HELP + '})()')
            await start(); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1600)
            tap = lambda a, k='touch': ev(f"__tap('{k}', __at({a}))"); vol = lambda: ev('__v()'); one = lambda: ev("JSON.parse(JSON.stringify(blocks()[0]))")
            async def fresh(l="[__mk('1', 0, 0, 12, 8, 3)]", cam=''): await ev(f"(() => {{ __set({l}); __cam({cam}); }})()"); await settle()
            async def dot(k): bx = await pg.locator(f'.fmDot[data-k={k}]').bounding_box(); return bx['x'] + 22, bx['y'] + 22
            async def drag(k, w):   # w: metres along x, y, z in the model, from where the dot is
                x, y = await dot(k); d = await ev(f"(() => {{ const q = formDots().find(d => d.k === '{k}').p, a = __at(...q), c = __at(q[0] + {w[0]}, q[1] + {w[1]}, q[2] + {w[2]}); return [c[0] - a[0], c[1] - a[1]]; }})()")
                await pg.mouse.move(x, y); await pg.mouse.down(); 
                for i in range(1, 9): await pg.mouse.move(x + d[0] * i / 8, y + d[1] * i / 8)
                await settle(100); await shot('live-' + k); await pg.mouse.up(); await settle()
            async def typed(k, txt):
                await pg.click(f'#fmBar [data-fm={k}]'); await settle(200); await pg.keyboard.type(txt); await pg.keyboard.press('Enter'); await settle()
            bar = lambda k: pg.locator(f'#fmBar [data-fm={k}]').inner_text(); near = lambda a, c, t=0.02: abs(a - c) < t
            H = 13.5; V = 96 * H
            fr = lambda a, c, h, ta, tb: h / 6 * (a * c + 4 * (a - ta * h / 2) * (c - tb * h / 2) + (a - ta * h) * (c - tb * h))
            # 1. Leaning
            await fresh(); await tap('6, 4, 13.5'); await settle(500); await shot('0-pill'); n = await pg.locator('#hp').bounding_box(); check('the block menu keeps to one row', n['height'] < 60, n)
            await pg.click('#hp [data-act=blkShape]'); await settle(); await shot('1-bar'); check('the bar opens and the menu goes', await pg.locator('#fmBar').is_visible() and not await pg.locator('#hp').is_visible()); check('one dot for all the walls', await pg.locator('.fmDot').count() == 1)
            k = await pg.locator('.fmDot').get_attribute('data-k'); way = {'w0': (0, 2, 0), 'w1': (-2, 0, 0), 'w2': (0, -2, 0), 'w3': (2, 0, 0)}[k]; await drag(k, way); g = await one(); t = g.get('lean', 0); check('dragged in 2 m: all walls lean together', near(t * H, 2, 0.11), g); check('the volume is a tapered block', near((await vol())[0], fr(12, 8, H, 2 * t, 2 * t), 0.05), await vol()); await shot('2-tapered')
            await ev('undo()'); await settle(); check('undo stands it up, the tool stays', near((await vol())[0], V) and await pg.locator('#fmBar').is_visible()); await ev('redo()'); await settle()
            await typed('top', '1.35'); check('typed: top in 1.35 m', near((await one())['lean'], 0.1, 1e-9), await one()); check('the bar says so', await bar('top') == 'In 1.35 m' and await bar('deg') == 'In 5.7°', [await bar('top'), await bar('deg')])
            fa = await ev("floorAreas(blocks()[0]).map(v => Math.round(v * 10) / 10)"); check('each floor has its own area', fa == [96, 78.8, 63.2], fa)
            await pg.click('#fmBar [data-fm=deg]'); await settle(200); await pg.keyboard.type('10'); await pg.click('#numpad [data-np=neg]'); await pg.keyboard.press('Enter'); await settle(); g = await one(); check('minus leans out', near(g['lean'], -0.17633, 1e-4), g); await shot('3-out'); await typed('deg', '80'); await shot('4-ridge'); check('too far: the walls meet in a ridge and stop', near((await one())['lean'], 4 / H, 1e-5), await one())
            await typed('deg', '0'); check('nothing typed in: upright again', near((await vol())[0], V) and 'lean' not in await one(), await one())
            await tap('6, 8, 6'); await settle(); await shot('5-one'); check('a tapped wall is picked on its own', await ev('fm.wall') == 2 and await pg.locator('.fmDot').count() == 4, [await ev('fm.wall'), await pg.locator('.fmDot').count()])
            await drag('w2', (0, -3, 0)); g = await one(); check('only that wall leans', g['lean'][0] == 0 and g['lean'][1] == 0 and near(g['lean'][2] * H, 3, 0.11), g); await shot('6-one-leans')
            await drag('w1', (1, 0, 0)); g = await one(); check('another wall by its own dot, outwards', near(g['lean'][1] * H, -1, 0.11) and near(g['lean'][2] * H, 3, 0.11), g); await pg.click('#fmBar [data-fm=all]'); await settle(); check('all together again: Mixed until set', await bar('deg') == 'Mixed', await bar('deg')); await shot('7-mixed'); await typed('deg', '0')
            # 2. Roofs
            for r, pic in [('arch', '8-arch'), ('sweep', '9-sweep'), ('dip', '10-dip')]:
                await pg.click(f'#fmBar [data-fm=roof][data-v={r}]'); await settle(); await shot(pic); g = await one(); check(f'{r}: a curve on top', g['roof']['k'] == r and near(g['roof']['r'], 1.5) and (await vol())[0] > V + 1, g)
                check(f'{r}: floors and areas as before', await ev("floorsOf(blocks()[0]) === 3 && Math.abs(gfaOf(blocks()[0]) - 288) < 0.01"))
            await pg.click('#fmBar [data-fm=roof][data-v=arch]'); await settle(); await drag('r', (0, 0, 2)); check('its dot raises it 2 m', near((await one())['roof']['r'], 3.5, 0.11), await one()); await typed('rise', '3'); check('rise typed', (await one())['roof']['r'] == 3 and await bar('rise') == '↑ 3 m', await bar('rise')); a = (await one())['roof']['a']; await pg.click('#fmBar [data-fm=turn]'); await settle(); check('turned a quarter', near((await one())['roof']['a'] - a, 1.5708, 1e-3)); await shot('11-turned')
            await typed('top', '1'); await shot('12-both'); check('leaning walls under an arch', near((await one())['lean'] * H, 1)); await pg.click('#fmBar [data-fm=done]'); await settle(); await shot('13-done'); check('done: the menu is back', await pg.locator('#hp').is_visible() and not await pg.locator('#fmBar').is_visible() and await pg.locator('.fmDot').count() == 0 and not await ev("document.body.classList.contains('selon')"))
            await ev("__cam({ ph: 0.7 })"); await settle(); c = '6, 4, 16.5'; await tap(c); await settle(500); check('a tap on the curve opens the tool again', await ev('!!fm && !faceEd')); await tap('30, 30, 0'); await settle(); check('a tap beside the block closes it', await ev('!fm'))
            # 3. Working on a leaning wall
            await fresh("[reshaped(__mk('1', 0, 0, 12, 8, 3), 0.1)]"); await tap('6, 7.35, 6.5'); await settle(500); await tap('6, 7.35, 6.5'); await settle(500); await shot('14-face'); r = await ev("faceEd && [isWall(), faceEd.regions[faceEd.sel] && faceEd.regions[faceEd.sel].band]"); check('a floor of a leaning wall is picked', r == [True, 1], r)
            await pg.evaluate("() => { const i = document.querySelector('#fpIn'); i.value = '-1.5'; i.dispatchEvent(new Event('change')); }"); await settle(); await shot('15-pushed'); v = (await vol())[0]; check('pushed in 1.5 m', near(fr(12, 8, H, .2, .2) - v, 4.5 * (1.5 * 1.00499 * (12 - .2 * 6.75) + 2.25 * .01), 0.06), v)
            await pg.click('#hp [data-act=fDone]'); await settle(); await ev("startForm('1')"); await settle(); await typed('top', '2.7'); await shot('16-leaned-after'); check('leaned further: the recess goes with the wall', near(await ev("blocks()[0].ops[0].N[2]"), 0.2 / 1.0198, 1e-3)); await ev('endForm()')
            await fresh("[reshaped(__mk('1', 0, 0, 12, 8, 3), 0.1)]"); await ev("(() => { blkSel = '1'; floorSel = { id: '1', i: 1 }; build3D(); refreshPill(); })()"); await settle(); await shot('17-floor')
            await ev("(() => { floorSel = null; blkSel = null; undo; })()"); before = await ev("JSON.stringify(blocks())"); await ev("saveNow()"); await settle(600); back = await ev("(() => { const q = JSON.parse(JSON.stringify(P)); load(q); return JSON.stringify(blocks()); })()"); check('saved and opened: the same', back == before, back[:300])
            # 4. Everything that reads the model
            await start(); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1600); await fresh("[reshaped(__mk('1', 0, 0, 12, 8, 3), 0.1), reshaped(__mk('2', 16, 0, 10, 8, 2), undefined, { k: 'arch', r: 3, a: Math.PI / 2 }), reshaped(__mk('3', 0, 14, 26, 8, 1), [0, 0, 0.2, 0], { k: 'sweep', r: 3, a: 0 })]", "{ d: 75, tx: 13, ty: 3, tz: 10 }"); await settle(500); await shot('18-three')
            r = await ev("blocks().map(b => geoOf(b).pts.map(p => p.map(v => Math.round(v * 1000) / 1000)))"); check('snapping has the leaning corners', any(abs(q[0] - 1.35) < .002 and abs(q[1] - 1.35) < .002 and q[2] == 13.5 for q in r[0]), r[0]); print('      corners to snap to:', [len(x) for x in r])
            check('a leaning wall counts as no upright wall in an elevation', await ev("wallFaces(blocks()[0], Math.PI, 8).length + wallFaces(blocks()[0], 0, 0).length") == 0)
            r = await ev("blocks().map(b => { const q = blockBody(b); return [q.closed, Math.abs(bodyVolume(q) - volumeOf(b)) < 0.01]; })"); check('bodies for export close', all(x == [True, True] for x in r), r)
            t = await ev("(() => { const t = performance.now(); for (let i = 0; i < 10; i++) { P.blocks = blocks().map(b => reshaped(b, b.lean, b.roof && Object.assign({}, b.roof, { r: 2 + i / 10 }))); solidCache.clear(); blocks().forEach(solidOf); } return (performance.now() - t) / 10; })()"); print('      three shaped blocks worked out in', round(t), 'ms'); check('quick enough to drag', t < 80, t)
            for i, th in enumerate(['N', 'E', 'S', 'W']):
                if i in (0, 2): await ev(f"goElev('{th}')"); await settle(1500); await shot('19-elev-' + th)
            check('no page errors', not errs, errs); await b.close()
    finally:
        srv.terminate(); os.remove(os.path.join(SITE, 'fm.html'))
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' FAILED'}"); return 1 if fails else 0
sys.exit(asyncio.run(main()))
