"""North is up on the plan (0.9.49): the whole sheet turns under the screen, and pens, shapes, snapping, picking, notes,
guides, the site plan, pictures and the way to 3D and back all follow. Pictures: OUT/*.png."""
import asyncio, io, math, os, subprocess, sys, time
from PIL import Image
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8929); OUT = os.environ.get('OUT') or '/tmp/nu'
START = """(() => { S.theme = 'light'; applyTheme(); P.north = 0; turnPlan(); const m = (i, x, y, w, d, n) => withFloors({ id: i, sheet: P.sheets[0].id, src: i, free: true, pts: [[x, y], [x + w, y], [x + w, y + d], [x, y + d]].map(q => [q[0] * PXM, q[1] * PXM]), clean: true, fit: true, h: 3 }, n);
  P.blocks = [m('a', -8, -5, 16, 10, 4)]; V.z = 1; lookAt([0, 0]); renderAreas(); build3D(); need(); return 1; })()"""
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src; page = 'nu.html'
    open(os.path.join(SITE, page), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:400]), flush=True); ok or fails.append(name)
    near = lambda a, b, t: abs(a - b) <= t; nearp = lambda a, b, t: max(abs(x - y) for x, y in zip(a, b)) <= t
    def turn(q, d): a = math.radians(d); return [q[0] * math.cos(a) - q[1] * math.sin(a), q[0] * math.sin(a) + q[1] * math.cos(a)]
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1106, 'height': 846}, has_touch=True); pg = await ctx.new_page(); pg.set_default_timeout(6000); errs = []; pg.on('pageerror', lambda e: errs.append(e.stack[:300]))
            ev = lambda s: pg.evaluate('s => __in(s)', s); settle = lambda ms=250: pg.wait_for_timeout(ms); shot = lambda n: pg.screenshot(path=f'{OUT}/{n}.png')
            async def pix(): return Image.open(io.BytesIO(await pg.screenshot())).convert('RGB')
            async def start(): await pg.goto(f'http://localhost:{PORT}/{page}'); await pg.wait_for_timeout(1500)
            async def draw(*q, kind='pen', hold=0):
                await pg.evaluate("""async ([q, kind, hold]) => { const e = document.querySelector('#stage'), go = (t, x, y) => e.dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerId: 40, pointerType: kind, isPrimary: true, button: 0, buttons: t === 'pointerup' ? 0 : 1, pressure: t === 'pointerup' ? 0 : .5, clientX: x, clientY: y }));
                  go('pointerdown', ...q[0]); for (let k = 1; k < q.length; k++) for (let j = 1; j <= 10; j++) { go('pointermove', q[k - 1][0] + (q[k][0] - q[k - 1][0]) * j / 10, q[k - 1][1] + (q[k][1] - q[k - 1][1]) * j / 10); await new Promise(r => setTimeout(r, 4)); }
                  go('pointerup', ...q[q.length - 1]); }""", [list(q), kind, hold]); await settle(150)
            async def north(d): await ev(f"(P.north = {d}, turnPlan(), viewChanged(), showSun(), renderCam(true), need(), 1)"); await settle(350)
            last = lambda: ev('activeSheet().strokes.slice(-1)[0]'); onscr = lambda q: ev(f'scr([{q[0]}, {q[1]}])')
            compass = "(() => { renderCam(true); VC.grp.updateMatrixWorld(true); return VC.grp.rotation.y; })()"
            await start(); await ev(START); await settle(600); M = [1106 / 2, 846 / 2]
            # 1. The block turns with north, and north is up
            for d in (0, 30, 90, 100, 180, 270, 335):
                await north(d); v = await ev('[V.r, V.x, V.y, V.z]'); n = await ev(f"(() => {{ const a = P.north * Math.PI / 180, o = scr([0, 0]), q = scr([Math.sin(a) * 100, -Math.cos(a) * 100]); return [q[0] - o[0], q[1] - o[1]]; }})()")
                check(f'north {d}: it points straight up, about the middle of the screen', nearp(n, [0, -100], .01) and nearp(v[1:3], M, .01), (n, v))
                im = await pix(); c = await ev('blocks().length'); inside, out = turn([180, 100], -d), turn([210, 0], -d); px = lambda q: im.getpixel((round(M[0] + q[0]), round(M[1] + q[1])))
                far = lambda a, z: sum(abs(i - j) for i, j in zip(a, z)); mid = px(turn([60, 30], -d)); check(f'north {d}: the block is drawn turned', far(px(inside), mid) < 30 and far(px(out), mid) > 40, (px(inside), px(out), mid))
            await north(100); cam = await ev('[T.cam.th, T.cam.tx, T.cam.tz]'); check('the scene under it is turned the same way', abs(math.remainder(cam[0] - math.radians(-100), 2 * math.pi)) < 1e-9, cam); await shot('0-north100')
            # The faces of the block in the scene (WebGL) land where the plan puts them
            q = await ev("[project3(new T.THREE.Vector3(-8, 0, -5)), scr([-8 * PXM, -5 * PXM])]"); check('a corner of the block is at the same spot in both', nearp(q[0], q[1], 1.2), q)
            # 2. Pens land under the Pencil, and shapes stay square to the building
            await ev("(tool = 'fineliner', magnet = false, renderRail(), 1)") if await ev("typeof magnet !== 'undefined'") else await ev("(tool = 'fineliner', renderRail(), 1)")
            a, z = [250, 640], [420, 700]; await draw(a, z); s = await last(); q0, q1 = await onscr(s['p'][0]), await onscr(s['p'][-1]); check('a line lands under the Pencil', nearp(q0, a, 1.5) and nearp(q1, z, 3), (q0, q1)); im = await pix(); check('and its ink is there', sum(im.getpixel((335, 670))) < 500 or min(sum(im.getpixel((335, y))) for y in range(664, 677)) < 500, im.getpixel((335, 670)))
            await ev("(pen('shape').k = 'rect', tool = 'shape', renderRail(), 1)"); n0 = await ev('activeSheet().strokes.length'); await draw([820, 600], [940, 720]); s = await last(); g = s.get('g') or {}; pts = await ev("geoPoints(activeSheet().strokes.slice(-1)[0].g).map(q => scr(q))") if g else []
            xs = [q[0] for q in pts]; ys = [q[1] for q in pts]; print('    rect', g.get('type'), [[round(v) for v in q] for q in pts[:5]])
            check('a rectangle goes from corner to corner under the Pencil', g and any(nearp(q, [820, 600], 8) for q in pts) and any(nearp(q, [940, 720], 8) for q in pts), pts)
            e = await ev("(() => { const q = geoPoints(activeSheet().strokes.slice(-1)[0].g); return Math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]) * 180 / Math.PI; })()"); check('and it is square to the building', near(math.remainder(e, 90), 0, .01), e)
            # 3. Snapping to the block's own corner, wherever it is on the screen
            c = await onscr([8 * 24, 5 * 24]); await ev("(pen('shape').k = 'line', renderRail(), 1)"); await draw([c[0] + 5, c[1] + 4], [c[0] + 160, c[1] + 60]); s = await last(); check('a line starts on the corner of the block', nearp(s['p'][0][:2], [192, 120], .01), s['p'][0]); await shot('1-drawn')
            # 4. Picking and moving with a finger and with the lasso
            await ev("(P.sheets.forEach(x => x.strokes = []), tool = 'fineliner', need(), 1)"); await draw([200, 250], [520, 250]); await draw([200, 700], [300, 700]); await ev("(tool = 'cutter', S.smart = false, renderRail(), 1)")
            await draw([170, 220], [550, 220], [550, 280], [170, 280], [170, 222]); check('the lasso picks what is inside it on the screen', await ev("sel && selStrokes().length") == 1, await ev("sel && selStrokes().length"))
            top = "activeSheet().strokes.map(s => s.p[0]).sort((a, b) => scr(a)[1] - scr(b)[1])[0]"
            for how, at in (('a finger drags it', [505, 250]), ('the square of its control drags it', None)):
                q0 = await onscr(await ev(top)); at = at or await ev("(() => { for (let y = 200; y < 420; y += 3) for (let x = 250; x < 560; x += 3) if (xfHit(x, y) === 'free') return [x + 6, y + 6]; return null; })()")
                if not at: check(how, False, await ev("(() => { const s = new Set(); for (let y = 200; y < 420; y += 3) for (let x = 250; x < 560; x += 3) s.add(String(xfHit(x, y))); return [...s]; })()")); continue
                await draw(at, [at[0] + 60, at[1] + 40], kind='touch'); await settle(300); q1 = await onscr(await ev(top)); check(how + ' the way it goes', nearp([q1[0] - q0[0], q1[1] - q0[1]], [60, 40], 1.5), (q0, q1))
            await ev("(S.smart = true, 1)"); await ev('(clearSel(), 1)')
            # 5. Notes: text level, a dimension the right way up, symbols
            await ev("(P.sheets.forEach(x => x.strokes = []), window.noteAsk0 = noteAsk, 1)")
            await ev("(() => { const up = upNow(), on = [-up[1], up[0]], w = toWorld(700, 200), s = makeStroke('text', [[w[0], w[1], .5], [w[0] + on[0], w[1] + on[1], .5]]); s.txt = 'Courtyard'; const f = fitText(s); activeSheet().strokes.push(f); need(); return 1; })()")
            q = await ev("activeSheet().strokes[0].p.slice(0, 3).map(q => scr(q))"); check('text runs level across the screen', near(q[0][1], q[1][1], .01) and q[1][0] > q[0][0] and q[2][1] > q[1][1], q)
            for d in (0, 100, 190, 280):
                await north(d); r = await ev("""(() => { const got = [], real = CanvasRenderingContext2D.prototype.fillText; CanvasRenderingContext2D.prototype.fillText = function (t) { const m = this.getTransform(); if (/Court|m$/.test(t)) got.push([t, Math.atan2(m.b, m.a) * 180 / Math.PI]); return real.apply(this, arguments); };
                  const s = makeStroke('dimension', [[-100, 180, .5], [-100, 200, .5], [100, 200, .5], [100, 180, .5]]), h = activeSheet().strokes; h[1] = s; try { drawScene(document.createElement('canvas').getContext('2d'), W, Hh, 1, V, {}); } finally { CanvasRenderingContext2D.prototype.fillText = real; } need(); return got; })()""")
                check(f'north {d}: text and sizes are never upside down', len(r) >= 1 and all(-90.01 <= x[1] <= 90.01 for x in r), r)
            await settle(200); await shot('2-notes'); await north(100)
            await ev("(P.sheets.forEach(x => x.strokes = []), takeShelf('symbol', 'north'), closePops(), 1)"); await draw([250, 300]); s = await last(); up = [s['p'][0][0] - s['p'][3][0], s['p'][0][1] - s['p'][3][1]]; q = turn(up, -100); check('a north point stands upright', near(q[0], 0, .1) and q[1] < 0, q)
            pos = "(() => { const s = activeSheet().strokes[0], q = (s.sym === 'north' && !s.aim ? symBox(s, midOf(s), upNow()) : s).p.map(q => scr(q)); return [q[0][0] - q[3][0], q[0][1] - q[3][1]]; })()"
            await north(20); q = await ev(pos); check('north changes: it still points north', near(q[0], 0, .1) and q[1] < 0, q); im = await pix(); await shot('3-symbol')
            await ev("(takeShelf('symbol', 'north'), closePops(), 1)"); await draw([250, 600], [330, 600]); s = await last(); check('one pointed by hand stays as it was pointed', s.get('aim') is True, s)
            await ev("(takeShelf('person', 'woman'), closePops(), 1)"); await draw([400, 700]); s = await last(); q = turn([s['p'][0][0] - s['p'][3][0], s['p'][0][1] - s['p'][3][1]], -20); check('people stand upright on the screen', near(q[0], 0, .1) and q[1] < 0, q)
            # 6. Guides read from the sheet
            await ev("(tool = 'fineliner', setGuide('ruler'), 1)"); await settle(200); await shot('4-ruler'); await ev("(setGuide(null), 1)")
            # 7. To 3D and back
            await ev("(P.sheets.forEach(x => x.strokes = []), takeShelf('symbol', 'north'), closePops(), P.north = 0, turnPlan(), activeSheet().strokes.push(symStroke([0, 200])), tool = 'fineliner', 1)"); await ev('(enterUnified(false), 1)'); await settle(700)
            key = "[...S3.sheets.values()].map(e => e.key).join()"; k0 = await ev(key); await ev('(P.north = 90, showSun(), sheets3Update(), 1)'); await settle(500); check('in 3D too, a north point follows a change of north', k0 != await ev(key)); await ev('(backToPlan(), 1)'); await settle(1500); await ev("(P.sheets.forEach(x => x.strokes = []), 1)")
            await north(100); await ev("(V.z = .8, lookAt([60, -40]), viewChanged(), 1)"); v0 = await ev('[V.r, V.x, V.y, V.z]'); await ev('(enterUnified(true), 1)'); await settle(1800); th = await ev('T.cam.th'); check('into 3D: a short turn from there', near(th, v0[0] - .55, .01), (th, v0)); await shot('5-3d')
            await ev('(backToPlan(), 1)'); await settle(2200); v1 = await ev('[V.r, V.x, V.y, V.z, v3d]'); check('and back to the same view', not v1[4] and nearp(v0, v1[:4], .6), (v0, v1))
            await ev('(enterUnified(true), 1)'); await settle(1500); await ev('(P.north = 200, showSun(), backToPlan(), 1)'); await settle(2200); check('north changed in 3D: up when back in plan', near(math.remainder(await ev('V.r') + math.radians(200), 2 * math.pi), 0, 1e-6) and not await ev('v3d'))
            # 8. Kept, and old projects open turned
            await north(100); await ev("(lookAt([60, -40]), viewChanged(), 1)"); await settle(900); await ev('saveNow()'); await settle(500); c0 = await ev('toWorld(W / 2, Hh / 2)'); await start(); await settle(600); c1 = await ev('toWorld(W / 2, Hh / 2)'); check('opened again: the same view, north up', nearp(c0, c1, .01) and near(await ev('V.r'), math.radians(-100), 1e-9), (c0, c1))
            await ev("(P.view = { x: -50, y: 30, z: 1 }, load(P), 1)"); await settle(500); c1 = await ev('toWorld(W / 2, Hh / 2)'); check('a project from before keeps the middle of its view', nearp(c1, [50, -30], .01) and near(await ev('V.r'), math.radians(-100), 1e-9), c1)
            # 9. Pictures come out north up
            await ev("(P.sheets.forEach(x => x.strokes = []), activeSheet().strokes.push(Object.assign(makeStroke('fineliner', [[0, 0, .5], [300, 0, .5]]), { c: '#C00000', w: 12 })), need(), 1)"); await north(90)
            r = await ev("(() => { const b = extents(P), [bw, bh] = sizeUp(b), c = renderPicture(400, 700, 1, b, false), d = c.getContext('2d').getImageData(0, 0, 400, 700).data; let x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1; for (let y = 0; y < 700; y++) for (let x = 0; x < 400; x++) { const i = (y * 400 + x) * 4; if (d[i] > 150 && d[i + 1] < 90 && d[i + 3] > 200) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); } } return [x0, x1, y0, y1, bw, bh]; })()")
            check('a line across the sheet stands up in the picture, whole', r[1] - r[0] < 40 and r[3] - r[2] > 250 and r[2] > 5 and r[3] < 695 and r[5] > r[4], r)
            # 10. The marker's kept picture is used on a turned plan, and looks as on a straight one
            await ev("(P.sheets.forEach(x => x.strokes = []), P.blocks = [], renderAreas(), build3D(), tool = 'marker', P.pens.marker = { c: '#D9774B', s: 8, o: 1, sm: 0.4, pr: true, flat: true, presets: [2, 3, 8] }, renderRail(), 1)"); await north(35); await draw([250, 300], [500, 420], [300, 600]); await settle(400)
            r = await ev("[...flatKept.values ? flatKept.values() : flatKept].map(f => f.turn !== undefined ? f.turn : null)"); check('its picture is kept for the turned plan', len(r) >= 1, r); im = await pix(); near_ink = min(sum(im.getpixel((375 + i, 360 + j))) for i in range(-3, 4) for j in range(-3, 4)); check('marker ink under the Pencil', near_ink < 640, near_ink); await shot('6-marker')
            t = await ev("(() => { const s = activeSheet().strokes[0]; for (let i = 0; i < 60; i++) activeSheet().strokes.push(Object.assign({}, s, { id: uid(), p: s.p.map(q => [q[0] + i * 4, q[1] - i * 3, q[2]]) })); const c = document.createElement('canvas'); c.width = W; c.height = Hh; const x = c.getContext('2d'), go = () => { const t = performance.now(); drawScene(x, W, Hh, 1, V, {}); x.getImageData(0, 0, 1, 1); return performance.now() - t; }, time = r => { V.r = r; go(); go(); go(); return Math.min(go(), go(), go()); }; const r = V.r, a = time(0), b = time(r); return [a, b]; })()"); print('    60 marker strokes, straight and turned, ms', t); check('turned is not much slower than straight', t[1] < t[0] * 2.5 + 6, t)
            # 11. The slider turns the plan as it goes
            await ev("(P.blocks = [], P.sheets.forEach(x => x.strokes = []), 1)"); await ev(START); await pg.click('#top [data-k=sun]'); await settle(400); await pg.evaluate("() => { const e = document.querySelector('#northS'); e.value = 45; e.dispatchEvent(new Event('input')); }"); await settle(300); check('the slider turns the plan', near(await ev('V.r'), -math.pi / 4, 1e-9) and nearp(await ev('toWorld(W / 2, Hh / 2)'), [0, 0], .01)); await ev("(tool = 'fineliner', S.theme = 'dark', applyTheme(), 1)"); await settle(500); await shot('7-dark')
            # 12. A site picture comes in upright, turns with the plan, and its scale tool works there
            await ev("(document.querySelectorAll('.pop.open').forEach(e => e.classList.remove('open')), S.theme = 'light', applyTheme(), 1)"); await ev(START); await north(60)
            await ev("(async () => { const c = document.createElement('canvas'); c.width = 600; c.height = 400; const x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, 600, 400); x.fillStyle = '#d02020'; x.fillRect(0, 0, 120, 80); x.fillStyle = '#2040e0'; x.fillRect(480, 320, 120, 80); const b = await new Promise(r => c.toBlob(r, 'image/png')); await bringSite(new File([b], 'site.png', { type: 'image/png' })); return 1; })()"); await settle(1500)
            q = await ev("[[0, 0], [1, 0], [0, 1]].map(k => scr(sitePt(P.site[0], k)))"); check('a site picture comes in upright', near(q[0][1], q[1][1], .1) and q[1][0] > q[0][0] and near(q[0][0], q[2][0], .1) and q[2][1] > q[0][1], q); await shot('8-site')
            im = await pix(); red = await ev("scr(sitePt(P.site[0], [.06, .06]))"); c = im.getpixel((round(red[0]), round(red[1]))); check('and is drawn there', c[0] > 150 and c[1] < 140, (red, c))
            await ev("startSiteTool(P.site[0].id, 'move')"); await settle(300); m0 = await ev("scr([P.site[0].x, P.site[0].y])"); x, y = [m0[0] + 150, m0[1] + 60]; await pg.mouse.move(x, y); await pg.mouse.down(); await pg.mouse.move(x + 30, y + 20, steps=3); await pg.mouse.move(x + 70, y + 40, steps=3); await pg.mouse.up(); m1 = await ev("scr([P.site[0].x, P.site[0].y])"); check('dragged, it goes the way of the Pencil', nearp([m1[0] - m0[0], m1[1] - m0[1]], [70, 40], 1), (m0, m1)); await ev('(endSiteTool(), 1)')
            check('no errors in the page', not errs, errs[:3])
    finally:
        srv.terminate(); os.remove(os.path.join(SITE, page))
    print('ALL OK' if not fails else f'{len(fails)} FAILED: ' + '; '.join(fails)); sys.exit(bool(fails))
asyncio.run(main())
