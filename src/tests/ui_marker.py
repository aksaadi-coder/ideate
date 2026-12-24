"""The marker's flat tip (0.9.31).
 1. Both ends are cut straight across, at any angle; other pens keep round ends, and so do marker strokes drawn before.
 2. The Pencil's pressure sets the strength: a light start is faint, a press is strong, with no sudden step between.
    A finger or a mouse gives full strength, and so does the Pencil with the switch off.
 3. The ink has a fine grain that stays put, and a stroke that crosses itself is no darker there.
 4. Hold to straighten, rubbing out a part, undo, reload and the 3D view all keep the look.
Pictures: OUT (default /tmp/mk)/*.png."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8843); OUT = os.environ.get('OUT') or '/tmp/mk'
HELP = r"""
window.__pen = (pts, type = 'pen', up = true) => { const s = document.querySelector('#stage'); const go = (t, q) => s.dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerType: type, pointerId: 11, isPrimary: true, button: 0, buttons: 1, clientX: q[0], clientY: q[1], pressure: q[2] })); go('pointerdown', pts[0]); pts.slice(1).forEach(q => go('pointermove', q)); if (up) go('pointerup', pts[pts.length - 1]); };
window.__line = (a, b, f, n = 60) => Array.from({ length: n + 1 }, (_, i) => { const t = i / n; return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, f(t)]; });
// Mean and spread of the ink's alpha in a small box round a point on screen.
window.__ink = (x, y, r = 5) => { const c = document.querySelector('#ink'), d = c.getContext('2d').getImageData((x - r) * 2, (y - r) * 2, r * 4, r * 4).data, a = []; for (let i = 3; i < d.length; i += 4) a.push(d[i] / 255); const m = a.reduce((p, q) => p + q, 0) / a.length; return [m, Math.sqrt(a.reduce((p, q) => p + (q - m) ** 2, 0) / a.length)]; };
"""
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src
    open(os.path.join(SITE, 'mk.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1204, 'height': 1000}, has_touch=True, device_scale_factor=2); pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/mk.html'); await pg.wait_for_timeout(1800); ev = lambda s: pg.evaluate('s => __in(s)', s); await pg.evaluate('() => {' + HELP + '}')
            settle = lambda ms=500: pg.wait_for_timeout(ms)
            await ev("(() => { S.theme = 'light'; applyTheme(); P.grid.style = 'none'; tool = 'marker'; P.pens.marker = { c: '#D9774B', s: 8, o: 1, sm: 0.4, pr: false, presets: [2, 3, 8] }; })()")
            await ev("setPen('marker', { pr: true, flat: true })")
            W = 8 * 2.835; ink = lambda x, y, r=5: ev(f'__ink({x}, {y}, {r})')
            # 1. Pencil, light to firm, level: x 300 to 700
            await ev("__pen(__line([300, 200], [700, 200], t => 0.05 + 0.75 * t))"); await settle()
            s = await ev("(() => { const s = activeSheet().strokes[0]; return [s.tip, s.pr, s.p[0][2], s.p[s.p.length - 1][2]]; })()"); check('pressure is kept with the stroke', s[0] == 'flat' and s[1] and s[2] < 0.1 and s[3] > 0.7, s)
            a, m, z = (await ink(312, 200))[0], (await ink(500, 200))[0], (await ink(690, 200))[0]; check('faint start, strong end', a < 0.35 and a < m < z and z > 0.75, (a, m, z))
            col = [(await ink(x, 200, 4))[0] for x in range(310, 696, 8)]; step = max(abs(q - r) for q, r in zip(col, col[1:])); check('no sudden step along the way', step < 0.07, step)
            col = [(await ink(x, 200, 2))[0] for x in range(320, 690, 3)]; d = [q - r for q, r in zip(col[1:], col)]; step = await ev("1 / INK_STEPS"); check('the fade is in fine steps, too small to see as bands', step <= 0.02, step)
            await ev("__pen(__line([300, 260], [700, 260], t => 0.9))"); await settle()
            n = W / 2 - 2.5; c0, c1 = (await ink(697, 260 - n, 1.5))[0], (await ink(697, 260 + n, 1.5))[0]; o = (await ink(704, 260, 2))[0]; check('the end is square: full corners, nothing past the end', min(c0, c1) > 0.5 and o < 0.05, (c0, c1, o))
            c0, c1 = (await ink(303, 260 - n, 1.5))[0], (await ink(303, 260 + n, 1.5))[0]; o = (await ink(296, 260, 2))[0]; check('the start is square too', min(c0, c1) > 0.5 and o < 0.05, (c0, c1, o))
            g = await ink(500, 260); check('a fine grain, not flat colour', 0.03 < g[1] < 0.15 and g[0] > 0.7, g)
            await ev("__pen(__line([320, 520], [640, 330], t => 0.25 + 0.4 * t).map((q, i) => [q[0], q[1] + Math.sin(i) * 0.8, q[2]]))"); await settle(); L = await ev("(() => { const f = geom(activeSheet().strokes[2]).flat.L, a = f[0], b = f[1]; return Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI; })()"); check('a shaky start is still cut square to the stroke (within 6 degrees)', abs(L + 30.7) < 6, L)
            # 2. Finger, and the switch
            await pg.mouse.move(800, 200); await pg.mouse.down()
            for i in range(1, 21): await pg.mouse.move(800 + i * 14, 200)
            await pg.mouse.up(); await settle(); q = [(await ink(x, 200))[0] for x in (815, 1060)]; check('a mouse gives full, even strength', min(q) > 0.7 and abs(q[0] - q[1]) < 0.05, q)
            await ev("(() => { panel = 'size'; renderPanel(); })()"); t = await pg.inner_text('#rp'); check('the switch is on the panel', 'Pressure changes strength' in t, t); await pg.screenshot(path=f'{OUT}/panel.png'); await pg.tap('#rp [data-act=pr]'); await ev("(() => { panel = null; renderPanel(); })()")
            await ev("__pen(__line([800, 260], [1080, 260], t => 0.1))"); await settle(); q = (await ink(940, 260))[0]; check('switch off: a light Pencil is full strength', q > 0.7, q); await ev("setPen('marker', { pr: true })")
            # 3. Crossing itself
            await ev("__pen(__line([800, 330], [1080, 480], t => 0.5, 40).concat(__line([1080, 480], [1080, 330], t => 0.5, 30), __line([1080, 330], [800, 480], t => 0.5, 40)))"); await settle(); x, y = (await ink(938, 404, 4))[0], (await ink(870, 367, 4))[0]; check('no darker where it crosses itself', abs(x - y) < 0.06, (x, y))
            # 4. Hold to straighten keeps the fade
            await ev("__pen(__line([320, 640], [660, 600], t => 0.05 + 0.75 * t).map((q, i) => [q[0], q[1] + Math.sin(i / 6) * 2, q[2]]), 'pen', false)"); await pg.wait_for_timeout(1500)
            await ev("document.querySelector('#stage').dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerType: 'pen', pointerId: 11, clientX: 660, clientY: 600 }))"); await settle()
            s = await ev("(() => { const s = activeSheet().strokes.at(-1); return [s.fit, s.tip, s.pr, s.p[0][2], s.p.at(-1)[2]]; })()"); check('held straight, it keeps its faint start', s[0] and s[1] == 'flat' and s[2] and s[3] < 0.15 and s[4] > 0.6, s)
            s = await ev("(() => { const [n] = [...cleanStrokes([activeSheet().strokes[2]]).values()]; return [n.t, n.tip, !!n.g, n.o]; })()"); check('cleaned up into an exact line, it is still the flat marker at its average strength', s[:3] == ['marker', 'flat', True] and 0.4 < s[3] < 0.8, s)
            # A dot, and an old stroke
            await ev("__pen([[340, 720, 0.6], [340, 720, 0.6]])"); await settle(); q = (await ink(340, 720, 3))[0]; check('a tap leaves a dab', q > 0.4, q)
            await ev("(() => { const a = toWorld(500, 720), b = toWorld(760, 720); activeSheet().strokes.push({ id: 'old', t: 'marker', c: '#8C8A85', w: 22.68, o: 0.6, pr: false, k: 'line', crisp: false, p: [[...a, 0.5], [(a[0] + b[0]) / 2, a[1], 0.5], [...b, 0.5]] }); need(); })()"); await settle(); q = (await ink(766, 720, 2))[0]; check('a stroke drawn before keeps its round end', q > 0.5, q)
            await pg.screenshot(path=f'{OUT}/plan.png')
            # Grain stays with the drawing when the view moves
            grab = "(() => { const o = [Math.round(V.x * 2), Math.round(V.y * 2)]; const d = document.querySelector('#ink').getContext('2d').getImageData(o[0] + %d, o[1] + %d, 60, 24).data; return [...d].filter((_, i) => i %% 4 === 3); })()"
            off = await ev("[Math.round((500 - V.x) * 2), Math.round((254 - V.y) * 2)]"); g0 = await ev(grab % tuple(off)); await ev("(() => { V.x += 37; V.y += 21; need(); })()"); await settle(); g1 = await ev(grab % tuple(off)); d = max(abs(u - v) for u, v in zip(g0, g1)); check('the grain moves with the drawing', d <= 3, d); await ev("(() => { V.x -= 37; V.y -= 21; need(); })()")
            # Rubbing out a part
            n0 = await ev("activeSheet().strokes.length"); await ev("(() => { setPen('eraser', { pr: true, s: 6 }); tool = 'eraser'; })()"); await ev("__pen(__line([500, 180], [500, 220], t => 0.5, 12))"); await settle(); s = await ev("activeSheet().strokes.filter(s => s.tip && s.pr).length"); n1 = await ev("activeSheet().strokes.length"); q = [(await ink(312, 200))[0], (await ink(690, 200))[0], (await ink(500, 200, 2))[0]]; check('rubbed in two, each piece keeps its strength', n1 == n0 + 1 and q[0] < 0.35 and q[1] > 0.75 and q[2] < 0.02, (n0, n1, q)); await pg.screenshot(path=f'{OUT}/rubbed.png')
            await ev("document.querySelector('[data-act=undo]').click()"); await settle(); check('undo brings it back whole', await ev("activeSheet().strokes.length") == n0)
            # Dark paper, zoomed, and 3D
            await ev("(() => { tool = 'marker'; S.theme = 'dark'; applyTheme(); })()"); await settle(700); await pg.screenshot(path=f'{OUT}/dark.png'); await ev("(() => { zoomAt(320, 420, 3); need(); })()"); await settle(700); await pg.screenshot(path=f'{OUT}/zoom.png'); await ev("(() => { zoomAt(320, 420, 1 / 3); S.theme = 'light'; applyTheme(); })()")
            await ev("enterUnified(false)"); await settle(1500); await pg.screenshot(path=f'{OUT}/3d.png')
            q = await ev("(() => { const o = [...S3.sheets.values()].find(e => e.near.m.visible), c = o.near.cv, d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 40) n++; return n; })()"); check('the marker shows in 3D', q > 20000, q)
            await ev("backToPlan()"); await settle(1500)
            # Speed: 60 long pressed strokes, moved and zoomed; the live stroke
            t = await ev("""(() => { const sh = activeSheet(), keep = sh.strokes.slice(); for (let i = 0; i < 60; i++) { const p = []; for (let j = 0; j < 150; j++) p.push([-400 + j * 5, -300 + i * 9 + Math.sin(j / 9) * 40, 0.1 + 0.7 * j / 150]); sh.strokes.push({ id: 'z' + i, t: 'marker', tip: 'flat', c: '#D9774B', w: 8.5, o: 0.6, pr: true, k: 'line', crisp: false, p }); }
              const run = f => { const t = performance.now(); f(); needMain = true; frame(); cx.getImageData(0, 0, 1, 1); return Math.round(performance.now() - t); }; const r = [run(() => {}), run(() => { V.x += 9; }), run(() => zoomAt(400, 400, 1.1))]; window.__keep = keep; return r; })()""")
            print('      60 long strokes, ms: first', t[0], 'moving', t[1], 'zooming', t[2]); check('moving and zooming are quicker than drawing afresh', max(t[1:]) < t[0], t)
            await settle(3000); q = await ev("[flatPx <= FLAT_MAX, activeSheet().strokes.slice(-60).filter(s => { const f = geom(s).flat; return f.pic && Math.abs(f.k - V.z * DPR) > 1e-6; }).length]"); check('sharp again once the zoom rests, within the memory set aside', q[0] and q[1] == 0, q); await ev("(() => { activeSheet().strokes = window.__keep; zoomAt(400, 400, 1 / 1.1); V.x -= 9; need(); })()")
            t = await ev("(() => { const p = []; for (let j = 0; j < 800; j++) p.push([-300 + 300 * Math.cos(j / 60) * j / 800, 200 * Math.sin(j / 40), 0.1 + 0.7 * j / 800]); live = { kind: 'ink', pred: [], stroke: makeStroke('marker', p, { pr: true }) }; const t = performance.now(); for (let i = 0; i < 5; i++) { drawLive(); lx.getImageData(0, 0, 1, 1); } live = null; need(); return Math.round((performance.now() - t) / 5); })()"); print('      an 800-point stroke being drawn, ms a frame:', t)
            # 5. No lag (0.9.34): real hands hook at the ends; the live stroke adds only its end; heavy work waits for the pen
            await ev("(() => { window.__keep = activeSheet().strokes; activeSheet().strokes = []; S.theme = 'light'; applyTheme(); setPen('marker', { s: 8, o: 1 }); __pen(__line([304, 306], [300, 312], t => 0.6, 4).concat(__line([300, 312], [650, 200], t => 0.6, 80), __line([650, 200], [656, 206], t => 0.6, 4), __line([656, 206], [648, 214], t => 0.6, 4))); })()"); await settle()
            q = await ev("(() => { const L = geom(activeSheet().strokes[0]).flat.L, n = L.length, g = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / Math.PI; let turn = 0; for (let i = 2; i < n; i++) { const d = Math.abs(((g(L[i - 1], L[i]) - g(L[i - 2], L[i - 1]) + 540) % 360) - 180); if (D(L[i][0] - L[n - 1][0], L[i][1] - L[n - 1][1]) < 25 || D(L[i][0] - L[0][0], L[i][1] - L[0][1]) < 25) turn = Math.max(turn, d); } return [turn, g(L[0], L[1]), g(L[n - 2], L[n - 1])]; })()"); check('a hook at either end is left out: both cuts are square to the stroke', q[0] < 20 and abs(q[1] + 17.7) < 9 and abs(q[2] + 17.7) < 9, q)
            await ev("(() => { activeSheet().strokes = []; needMain = true; frame(); const q = __line([260, 640], [760, 420], t => 0.1 + 0.6 * Math.sin(t * 3), 100); window.__q = q; __pen(q.slice(0, 60), 'pen', false); drawLive(); drawLive(); })()")
            q = await ev("""(() => { const go = (t, q) => document.querySelector('#stage').dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerType: 'pen', pointerId: 11, isPrimary: true, button: 0, buttons: 1, clientX: q[0], clientY: q[1], pressure: q[2] })), px = c => c.getContext('2d').getImageData(480, 780, 1100, 560).data; for (let i = 60; i <= 100; i++) { go('pointermove', __q[i]); if (i % 4 === 0) drawLive(); } drawLive(); const part = flatLive.n, a = px(lv); flatLive.key = ''; drawLive(); const b = px(lv); let d = 0, far = 0, ink = 0; const at = (x, y) => (y * 1100 + x) * 4 + 3; for (let y = 2; y < 558; y++) for (let x = 2; x < 1098; x++) { const i = at(x, y), e = Math.abs(a[i] - b[i]); if (b[i]) ink++; if (e > 12) far++; if (b[at(x - 2, y)] && b[at(x + 2, y)] && b[at(x, y - 2)] && b[at(x, y + 2)]) d = Math.max(d, e); } return [part, geom(live.stroke).flat.L.length, d, far / ink]; })()"""); check('drawn bit by bit, it is the same stroke as drawn whole (its soft outline aside)', q[0] > q[1] * 0.6 and q[2] <= 12 and q[3] < 0.002, q)
            q = await ev("(async () => { const was = sheets3Update, sv = saveNow; let n = 0; sheets3Update = (...a) => { n++; return was(...a); }; saveNow = () => { n++; return sv(); }; dirty(); need(); await new Promise(r => setTimeout(r, 1300)); const held = n; document.querySelector('#stage').dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerType: 'pen', pointerId: 11, clientX: 760, clientY: 420 })); await new Promise(r => setTimeout(r, 1900)); sheets3Update = was; saveNow = sv; return [held, n]; })()"); check('the 3D sheets and saving wait until the pen lifts, then happen', q[0] == 0 and q[1] >= 2, q)
            await ev("(() => { activeSheet().strokes = window.__keep; need(); })()"); await settle()
            await ev("(() => { P.pens.marker = { c: '#D9774B', s: 8, o: 1, sm: 0.4, pr: false, presets: [2, 3, 8] }; dirty(); })()"); await pg.wait_for_timeout(1500); await pg.reload(); await pg.wait_for_timeout(1800); check('kept after a reload', await ev("activeSheet().strokes.filter(s => s.tip === 'flat').length") >= 6)
            q = await ev("pen('marker')"); check('marker settings saved before this get pressure, and keep the rest', q['pr'] and q['s'] == 8, q)
            check('no page errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
