"""Line edits show straight away (0.9.8).
 An offset or a wall was added to the drawing but not drawn until something else (turning the view, say) redrew the sheet.
 For an open line and a closed shape, in plan and in the tilted view: after Apply, and after undo, the screen must
 change and must already look exactly as it does after everything is drawn afresh.
Pictures: /tmp/rd_*.png."""
import asyncio, base64, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8814
HOOK = """window.__P = () => ({ V: [V.x, V.y, V.z], PXM, n: activeSheet().strokes.length, v3d });
window.__clear = () => { if (shEd) endShapeEdit(); clearSel(); activeSheet().strokes = []; P.blocks = []; H.length = 0; F = []; need(); if (T) build3D(); };
window.__add = g => { activeSheet().strokes.push(preciseStroke({ type: g.type, pts: g.pts.map(q => [q[0] * PXM, q[1] * PXM]) })); need(); if (T) build3D(); };
window.__selAll = () => { const sh = activeSheet(); sel = { sheet: sh.id, ids: new Set(sh.strokes.map(s => s.id)), blocks: new Set(), dx: 0, dy: 0, rot: 0, loop: null, mode: 'touch', xf: true, lines: false }; sel.pv = selCentre(); renderSelbar(); need(); };
window.__start = d => { startShapeEdit('offset'); shEd.d = d; renderEditBar(); need('live'); };
window.__tilt = async on => { if (on) { await enter3D(); T.cam.th = 0.5; T.cam.ph = 0.7; render3D(); } else if (v3d) { exit3D(); camFromPlan(); need(); } };
window.__fresh = () => { need(); if (v3d) sheets3Update(true); };
"""
# The drawing alone: panels and messages are hidden for the pictures, so only the sheet is compared.
HIDE = "body > *:not(#stage):not(canvas):not(:has(canvas)) { visibility: hidden !important } #toast { visibility: hidden !important }"
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'
    open(os.path.join(SITE, 'rd.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got))); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1366, 'height': 1024}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/rd.html'); await pg.wait_for_timeout(1500)
            async def pic(name=None):
                await pg.wait_for_timeout(900)
                st = await pg.add_style_tag(content=HIDE); s = await pg.screenshot(); await st.evaluate('e => e.remove()')
                if name: open(f'/tmp/rd_{name}.png', 'wb').write(s)
                return s
            # How many pixels differ between two pictures (worked out in the page, so no picture library is needed).
            async def diff(a, c):
                return await pg.evaluate("""async ([a, c]) => { const px = async s => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode(); const k = document.createElement('canvas'); k.width = i.width; k.height = i.height; const x = k.getContext('2d'); x.drawImage(i, 0, 0); return x.getImageData(0, 0, k.width, k.height).data; };
                  const p = await px(a), q = await px(c); let n = 0; for (let i = 0; i < p.length; i += 4) if (Math.abs(p[i] - q[i]) + Math.abs(p[i + 1] - q[i + 1]) + Math.abs(p[i + 2] - q[i + 2]) > 24) n++; return n; }""", [base64.b64encode(a).decode(), base64.b64encode(c).decode()])
            LINE = '{ type: "line", pts: [[3, 4], [10, 4]] }'; RECT = '{ type: "rect", pts: [[3, 3], [10, 7]] }'
            for view in ('plan', 'tilted'):
                for what, g, mode in (('line offset', LINE, None), ('line to wall', LINE, 'wall'), ('rectangle offset', RECT, None), ('rectangle to wall', RECT, 'wall')):
                    await pg.evaluate("__tilt(false)"); await pg.evaluate("__clear()"); await pg.evaluate(f"__add({g})")
                    if view == 'tilted': await pg.evaluate("__tilt(true)")
                    before = await pic()
                    await pg.evaluate("__selAll()"); await pg.evaluate("__start(1)"); await pg.wait_for_timeout(300)
                    if mode: await pg.click(f'#editBar [data-eb={mode}]')
                    await pg.click('#editBar [data-eb=apply]'); nm = f'{view}_{what}'.replace(' ', '_')
                    after = await pic(nm); await pg.evaluate("__fresh()"); fresh = await pic()
                    seen, stale = await diff(before, after), await diff(after, fresh)
                    check(f'{view}, {what}: shows as soon as it is applied', seen > 200 and stale == 0, f'{seen} px changed, {stale} px out of date')
                    await pg.evaluate("undo()"); back = await pic(); left = await diff(before, back)
                    check(f'{view}, {what}: undo shows straight away too', left == 0, f'{left} px left')
            check('no errors', not errs, errs)
            await b.close()
    finally:
        srv.terminate()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
