"""The bars for a selection, offset, corners, polylines, floors and faces use icons, not words (0.9.11).
 1. Every button in them is an icon, at least 40 px each way, with a name for screen readers. Only values and the sheet's own name stay as text.
 2. Holding a button with a finger shows its name and does nothing else; a tap still works, also right after a hold.
 3. Every bar stays on the screen on an iPad in portrait.
Pictures: OUT (default /tmp/ic)/*.png, light and dark."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8821; OUT = os.environ.get('OUT') or '/tmp/ic'
HOOK = """window.__reset = async in3d => { if (faceEd) exitFace(); if (shEd) endShapeEdit(); sel = null; blkSel = faceSel = floorSel = null; draft = null; renderShapeBar(); if (v3d) { exit3D(); camFromPlan(); }
  const M = PXM, sh = P.sheets[0]; sh.strokes = [preciseStroke({ type: 'rect', pts: [[3 * M, 3 * M], [10 * M, 7 * M]] })]; P.blocks = []; H.length = 0; need();
  if (in3d) { const c = shapeRegions(sh)[0]; P.blocks = [withFloors({ id: 'b1', sheet: sh.id, src: c.src, pts: c.pts, clean: true, fit: true, h: .1, name: 'Block 1' }, 3)]; await ensureManifold(); await enter3D(); Object.assign(T.cam, { th: .6, ph: .95, d: 45 }); placeCamera(); build3D(); } };
window.__sel = (xf, blk) => { tool = 'cutter'; const sh = P.sheets[0]; sel = { sheet: sh.id, ids: new Set(blk ? [] : sh.strokes.map(s => s.id)), blocks: new Set(blk ? ['b1'] : []), dx: 0, dy: 0, rot: 0, loop: null, mode: 'touch', xf, lines: false }; sel.pv = selCentre(); renderSelbar(); renderRail(); need(); $('#selbar').classList.add('open'); if (T) build3D(); };
window.__line = () => { const M = PXM, sh = P.sheets[0]; sh.strokes = [preciseStroke({ type: 'line', pts: [[3 * M, 3 * M], [10 * M, 3 * M]] })]; __sel(true); };
window.__poly = n => { S.mode = 'precise'; S.shape = 'poly'; tool = 'shape'; renderRail(); draft = { type: 'poly', pts: [[3, 3], [9, 3], [9, 8]].slice(0, n).map(q => q.map(v => v * PXM)) }; renderShapeBar(); need('live'); };
window.__floor = () => { blkSel = 'b1'; floorSel = { id: 'b1', i: 1 }; refreshPill(); };
window.__face = () => { const b = blocks()[0], mesh = T.gBlocks.children.find(o => o.userData.kind === 'block'), THREE = T.THREE, q = b.pts.map(v => [v[0] / PXM, v[1] / PXM]); mesh.updateMatrixWorld(true); const y = Math.min(...q.map(v => v[1])), x = q.reduce((t, v) => t + v[0], 0) / q.length, p = [x, y, b.h / 2], n = [0, -1, 0];
  const rc = new THREE.Raycaster(toThree(THREE, V3.add(p, V3.mul(n, 40))), toThree(THREE, V3.mul(n, -1)).normalize()); faceEd = null; enterFace(b, mesh, rc.intersectObject(mesh)[0]); build3D(); };
window.__st = () => ({ copy: !!(sel && sel.copy), sel: !!sel, shEd: shEd && { kind: shEd.kind, mode: shEd.mode, ch: shEd.chamfer }, n: P.sheets[0].strokes.length, draft: !!draft, floor: !!floorSel, face: !!faceEd });
window.__theme = m => { S.theme = m; applyTheme(); };
"""
AUDIT = """q => { const el = document.querySelector(q), r = el.getBoundingClientRect(), bad = [], names = []; if (!r.width) return { bad: ['bar not shown'], names };
  if (r.left < 0 || r.right > innerWidth) bad.push('off the screen: ' + Math.round(r.left) + ' to ' + Math.round(r.right));
  for (const b of el.querySelectorAll('button')) { const t = b.textContent.trim(), n = b.getAttribute('aria-label'), c = b.getBoundingClientRect(); if (b.dataset.eb === 'val' || b.matches('.shc')) continue; names.push(n || t);
    if (getComputedStyle(b).color === getComputedStyle(b).backgroundColor) bad.push('icon the same colour as its button: ' + (n || t));
    if (/[a-z]/i.test(t)) bad.push('word: ' + t); if (!n) bad.push('no name: ' + (t || b.outerHTML.slice(0, 60))); if (c.width < 40 || c.height < 40) bad.push('small: ' + n + ' ' + c.width + 'x' + c.height); }
  return { bad, names }; }"""
async def main():
    os.makedirs(OUT, exist_ok=True)
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'
    open(os.path.join(SITE, 'ic.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 834, 'height': 1112}, has_touch=True, device_scale_factor=2); pg = await ctx.new_page(); pg.set_default_timeout(8000); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/ic.html'); await pg.wait_for_timeout(1500); cdp = await ctx.new_cdp_session(pg); st = lambda: pg.evaluate('__st()')
            async def bar(name, q):
                await pg.wait_for_timeout(350); r = await pg.evaluate(AUDIT, q); check(f'{name}: icons only, named, big enough, on the screen', not r['bad'], r['bad'])
                for th in ('light', 'dark'):
                    await pg.evaluate(f"__theme('{th}')"); await pg.wait_for_timeout(120)
                    if await pg.is_visible(q): await pg.locator(q).screenshot(path=f'{OUT}/{name.replace(" ", "_")}_{th}.png')
                await pg.evaluate("__theme('light')")
                return r['names']
            async def hold(q, ms):
                r = await pg.locator(q).bounding_box(); pt = {'x': r['x'] + r['width'] / 2, 'y': r['y'] + r['height'] / 2}
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [pt]}); await pg.wait_for_timeout(ms)
                tip = await pg.evaluate("(() => { const t = document.querySelector('#holdTip.show'); return t && t.textContent; })()"); await pg.screenshot(path=f'{OUT}/hold.png')
                await cdp.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []}); await pg.wait_for_timeout(200); return tip
            await pg.evaluate('__reset(false)'); await pg.evaluate('__sel(true)'); await bar('selection', '#selbar')
            tip = await hold('[data-act=selFillet]', 700); s = await st(); check('holding Fillet shows its name and does not start it', tip == 'Fillet' and not s['shEd'], (tip, s))
            if s['shEd']: await pg.evaluate('__reset(false)'); await pg.evaluate('__sel(true)')
            check('the name goes when the finger lifts', not await pg.evaluate("!!document.querySelector('#holdTip.show')"))
            await pg.tap('#selbar [data-act=selCopy]'); s = await st(); check('a tap right after a hold works: Copy turns on', s['copy'] and await pg.get_attribute('#selbar [data-act=selCopy]', 'aria-pressed') == 'true', s); await bar('selection copy on', '#selbar')
            await pg.tap('[data-act=selOffset]'); await bar('offset out', '#editBar'); await pg.tap('[data-eb=in]'); await bar('offset in', '#editBar'); await pg.tap('[data-eb=wall]'); await bar('offset wall', '#editBar'); s = await st(); check('Wall is chosen', s['shEd'] and s['shEd']['mode'] == 'wall', s)
            await pg.tap('[data-eb=cancel]'); s = await st(); check('the cross cancels the offset', not s['shEd'] and s['n'] == 1, s)
            await pg.evaluate('__sel(true)'); await pg.tap('[data-act=selOffset]'); await pg.tap('[data-eb=out]'); await pg.tap('[data-eb=apply]'); s = await st(); check('the tick applies the offset', not s['shEd'] and s['n'] == 2, s)
            await pg.evaluate('__line()'); await pg.tap('[data-act=selOffset]'); await bar('offset a line', '#editBar'); await pg.tap('[data-eb=cancel]')
            await pg.evaluate('__reset(false)'); await pg.evaluate('__sel(true)'); await pg.tap('[data-act=selFillet]'); await bar('corners fillet', '#editBar'); await pg.tap('[data-eb=cha]'); await bar('corners chamfer', '#editBar')
            await pg.tap('[data-eb=all]'); await pg.tap('[data-eb=done]'); s = await st(); check('the tick closes the corners bar', not s['shEd'], s)
            await pg.evaluate('__sel(true)'); await pg.tap('#selDone'); s = await st(); check('the tick lets go of the selection', not s['sel'], s)
            await pg.evaluate('__reset(false)'); await pg.evaluate('__poly(2)'); check('Close waits for three points', await pg.is_disabled('[data-sb=close]')); await pg.evaluate('__poly(3)'); await bar('polyline', '#shapeBar')
            await pg.tap('[data-sb=close]'); s = await st(); check('Close closes the shape', not s['draft'] and s['n'] == 2, s)
            await pg.evaluate('__reset(true)'); await pg.wait_for_timeout(900); await pg.evaluate('__sel(true, true)'); await bar('selected block', '#selbar'); await pg.evaluate('clearSel()')
            await pg.evaluate('__floor()'); await bar('one floor', '#hp'); await pg.tap('[data-act=floorDone]'); s = await st(); check('the block icon goes back to the whole block', not s['floor'], s); await bar('block', '#hp')
            await pg.evaluate('__face()'); await bar('face', '#hp'); await pg.screenshot(path=f'{OUT}/face_screen.png')
            await pg.tap('[data-act=fDone]'); s = await st(); check('the tick finishes the face', not s['face'], s)
            check('no errors', not errs, errs); await b.close()
    finally:
        srv.terminate()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
