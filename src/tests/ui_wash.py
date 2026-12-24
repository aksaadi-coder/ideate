"""Watercolour in place of Tone (0.9.32).
 1. A wash is soft inside, with a crisp ragged edge; it is deeper where the Pencil presses and where it goes over itself.
 2. Thin washes keep their hue. It looks the same after moving the view, undo, a reload, and it shows in 3D.
 3. In 3D, washes that cross make no shapes to raise and no angular patches, and don't cut up a shape they cross.
 4. Tone strokes drawn before are left as they were; saved pen settings carry over.
Pictures: OUT (default /tmp/ws)/*.png."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from ui_marker import HELP
SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8845); OUT = os.environ.get('OUT') or '/tmp/ws'
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src
    open(os.path.join(SITE, 'ws.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1204, 'height': 1000}, has_touch=True, device_scale_factor=2); pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/ws.html'); await pg.wait_for_timeout(1800); ev = lambda s: pg.evaluate('s => __in(s)', s); await pg.evaluate('() => {' + HELP + '}')
            settle = lambda ms=500: pg.wait_for_timeout(ms); ink = lambda x, y, r=5: ev(f'__ink({x}, {y}, {r})')
            await ev("(() => { S.theme = 'light'; applyTheme(); P.grid.style = 'none'; tool = 'tone'; setPen('tone', { c: '#E03A2E', s: 30, o: 1 }); panel = 'size'; renderPanel(); })()")
            check('its switch and name are on show', 'Pressure changes strength' in await pg.inner_text('#rp') and await ev("PENS.tone.title") == 'Watercolour'); await ev("(() => { panel = null; renderPanel(); })()")
            W = 30 * 2.835
            await ev("__pen(__line([260, 220], [700, 220], t => 0.08 + 0.7 * t))"); await settle()
            s = await ev("(() => { const s = activeSheet().strokes[0]; return [s.t, s.tip, s.pr, typeof s.seed]; })()"); check('drawn as a wash that felt the Pencil', s == ['tone', 'wash', True, 'number'], s)
            a, z = (await ink(320, 220))[0], (await ink(650, 220))[0]; check('light is pale, pressing is deep', a < z * 0.7 and a > 0.05 and z > 0.5, (a, z))
            m, e = (await ink(560, 220))[0], (await ink(560, 220 + W * 0.36, 3))[0]; check('it softens towards the edge', 0.05 < e < m * 0.85, (m, e))
            q = await ev("""(() => { const c = document.querySelector('#ink'), g = c.getContext('2d'), ys = [], jump = []; for (let x = 400; x < 660; x += 2) { const d = g.getImageData(x * 2, 440, 1, 180).data; let y = 179; while (y > 0 && d[y * 4 + 3] < 12) y--; ys.push(y); jump.push(d[Math.max(0, y - 5) * 4 + 3]); } const m = ys.reduce((a, b) => a + b) / ys.length; return [Math.sqrt(ys.reduce((a, y) => a + (y - m) ** 2, 0) / ys.length), jump.reduce((a, b) => a + b) / jump.length]; })()"""); check('the edge is ragged, and crisp', 1.2 < q[0] < 14 and q[1] > 25, q)
            await ev("__pen(__line([260, 400], [560, 400], t => 0.3, 40))"); await ev("__pen(__line([260, 540], [560, 540], t => 0.3, 40).concat(__line([560, 540], [260, 540], t => 0.3, 40)))"); await settle(); q = [(await ink(410, y))[0] for y in (400, 540)]; check('going over it again deepens it', q[1] > q[0] * 1.2, q)
            hue = "(() => { const d = document.querySelector('#ink').getContext('2d').getImageData(%d, %d, 24, 24).data; let r = 0, g = 0, b = 0, a = 0; for (let i = 0; i < d.length; i += 4) { const w = d[i + 3]; r += d[i] * w; g += d[i + 1] * w; b += d[i + 2] * w; a += w; } return [r / a, g / a, b / a]; })()"
            h = await ev(hue % (600, 440)); check('a thin wash keeps its hue', max(abs(u - v) for u, v in zip(h, (224, 58, 46))) < 14, h)
            await ev("(() => { setPen('tone', { s: 16 }); __pen([[660, 420, 0.5], [660, 420, 0.5]]); })()"); await settle(); q = (await ink(660, 420, 3))[0]; check('a tap leaves a drop', q > 0.15, q)
            await pg.mouse.move(700, 540); await pg.mouse.down(); await pg.mouse.move(1000, 540, steps=20); await pg.mouse.up(); await settle(); q = (await ink(850, 540))[0]; check('a finger or mouse gives a middling wash', 0.3 < q < 0.9, q)
            await ev("(() => { const a = toWorld(700, 700), b = toWorld(950, 700); activeSheet().strokes.push({ id: 'old', t: 'tone', c: '#7FB37C', w: 56.7, o: 0.35, pr: false, k: 'line', crisp: false, p: [[...a, 0.5], [...b, 0.5]] }); need(); })()"); await settle(); q = [await ink(720, 700), await ink(930, 700)]; check('a tone stroke drawn before is unchanged: flat and even', all(abs(v[0] - 0.35) < 0.02 and v[1] < 0.01 for v in q), q)
            await pg.screenshot(path=f'{OUT}/plan.png')
            grab = "[...document.querySelector('#ink').getContext('2d').getImageData(%d, %d, 200, 160).data].filter((_, i) => i %% 4 === 3)"
            g0 = await ev(grab % (900, 360)); await ev("(() => { V.x += 40; V.y += 20; need(); })()"); await settle(); g1 = await ev(grab % (980, 400)); d = max(abs(u - v) for u, v in zip(g0, g1)); check('moving the view changes nothing in it', d <= 3, d); await ev("(() => { V.x -= 40; V.y -= 20; need(); })()")
            await ev("document.querySelector('[data-act=undo]').click()"); await ev("document.querySelector('[data-act=redo]').click()"); await settle()
            await ev("(() => { zoomAt(560, 300, 3); need(); })()"); await settle(700); await pg.screenshot(path=f'{OUT}/zoom.png'); await ev("(() => { zoomAt(560, 300, 1 / 3); need(); })()")
            await ev("(() => { window.__was = activeSheet().strokes; S.theme = 'dark'; applyTheme(); })()"); await settle(700); await pg.screenshot(path=f'{OUT}/dark.png'); await ev("(() => { S.theme = 'light'; applyTheme(); enterUnified(false); })()"); await settle(1500); await pg.screenshot(path=f'{OUT}/3d.png')
            q = await ev("(() => { const o = [...S3.sheets.values()].find(e => e.near.m.visible), c = o.near.cv, d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 40) n++; return n; })()"); check('it shows in 3D', q > 20000, q)
            # Ak's picture: washes gone over again in 3D, with a rectangle drawn in pen beneath them
            await ev("(() => { activeSheet().strokes = []; S.theme = 'dark'; applyTheme(); setPen('tone', { c: '#7FB37C', s: 20, o: 0.5 }); tool = 'tone'; const m = toWorld(560, 480), q = [[-110, -80], [110, -80], [110, 80], [-110, 80], [-110, -80]].map(v => [m[0] + v[0], m[1] + v[1], 0.5]); activeSheet().strokes.push({ id: 'box', t: 'fineliner', c: '#1D1D1F', w: 2, o: 1, pr: false, k: 'line', crisp: true, p: q }); activeSheet().strokes = activeSheet().strokes.slice(); need(); })()"); await settle(900)
            cands = "T.gCand.children.filter(m => m.userData.kind === 'cand').map(m => Math.round(regionArea(m.userData) * 100))"
            one = await ev(cands); check('a rectangle in pen is a shape to raise', len(one) == 1, one)
            for i in range(3): await ev(f"__pen(Array.from({{ length: 160 }}, (_, j) => [330 + j * 3 + 70 * Math.sin(j / 5 + {i}), 540 + {i} * 35 + 90 * Math.cos(j / 7 + {i} * 2), 0.5]))"); await settle(900)
            n = await ev("activeSheet().strokes.filter(s => s.tip === 'wash').length"); two = await ev(cands); await pg.screenshot(path=f'{OUT}/3d-over.png')
            check('washes over it in 3D add no patches and leave it whole', n == 3 and two == one, (n, one, two))
            await ev("(() => { activeSheet().strokes = window.__was; S.theme = 'light'; applyTheme(); need(); })()"); await ev("backToPlan()"); await settle(1500)
            t = await ev("""(() => { const all = []; for (let j = 0; j < 800; j++) all.push([-300 + 300 * Math.cos(j / 60) * j / 800, 200 * Math.sin(j / 40), 0.1 + 0.7 * j / 800]);
              live = { kind: 'ink', pred: [], stroke: makeStroke('tone', all.slice(0, 700), { pr: true, w: 85, o: 1 }) }; const shot = () => lx.getImageData(0, 0, lx.canvas.width, lx.canvas.height).data; drawLive(); drawLive(); shot();
              const t = performance.now(); for (let i = 700; i < 800; i += 10) { live.stroke.p.push(...all.slice(i, i + 10)); drawLive(); lx.getImageData(0, 0, 1, 1); } const ms = Math.round((performance.now() - t) / 10);
              const a = shot(); washLive.key = ''; drawLive(); const b = shot(); let d = 0; for (let i = 3; i < a.length; i += 4) d = Math.max(d, Math.abs(a[i] - b[i])); live = null; need(); return [ms, d]; })()"""); print('      a long wide wash being drawn, ms a frame:', t[0]); check('drawn bit by bit, it is the same wash as drawn whole', t[1] <= 3, t)
            await ev("(() => { P.pens.tone = { c: '#123456', s: 33, o: 0.35, pr: false, sm: 0.5, presets: [10, 20, 33] }; dirty(); })()"); await settle(1500); await pg.reload(); await pg.wait_for_timeout(1800); q = await ev("pen('tone')"); check('settings saved for Tone carry over, with pressure on', q['pr'] and q['s'] == 33 and q['c'] == '#123456' and q['o'] == 0.5, q)
            check('washes kept after a reload', await ev("activeSheet().strokes.filter(s => s.tip === 'wash').length") == 5); check('no page errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
