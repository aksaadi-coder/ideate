"""The lasso (0.9.21): whatever is drawn with it selects, and it never cuts a line. Real strokes with the real tool, in plan
and in 3D. Usage: ui_lasso.py. Pictures: /tmp/la_*.png."""
import asyncio, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8823
HOOK = """window.__reset = async in3d => { if (v3d) { exit3D(); camFromPlan(); } clearSel(); blkSel = faceSel = faceEd = null; P.sheets.length = 1; P.active = P.sheets[0].id; P.blocks = []; H.length = 0; F = []; V.z = 2; V.x = 60; V.y = 90;
  const ln = (a, b) => preciseStroke({ type: 'poly', closed: false, pts: [a, b].map(p => p.map(q => q * PXM)) });
  const mk = (id, s) => { s.id = id; return s; };
  P.sheets[0].strokes = [mk('A', ln([2, 3], [12, 3])), mk('B', ln([2, 5], [12, 5])), mk('C', ln([2, 7], [12, 7])),
    mk('F', makeStroke('fineliner', Array.from({ length: 30 }, (_, i) => [(2 + i / 3) * PXM, (10 + .3 * Math.sin(i / 3)) * PXM, .5])))];
  build3D(); need(); if (in3d) { await enter3D(); T.cam.th = .5; T.cam.ph = .8; render3D(); } tool = 'cutter'; renderRail(); };
window.__st = () => ({ ids: sel ? [...sel.ids].sort().join('') : '', mode: sel && sel.mode, all: activeSheet().strokes.map(s => s.id).join(''), n: activeSheet().strokes.map(s => s.p.length).join(), H: H.length });
window.__scr = (x, y) => v3d ? project3(toV(T.THREE, x * PXM, y * PXM, 0)).slice(0, 2) : [x * PXM * V.z + V.x, y * PXM * V.z + V.y];
window.__theme = d => { S.theme = d; applyTheme(); need(); };
"""
def arc(cx, cy, rx, ry, a0, a1, n=40): return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def seg(a, b, n=16): return [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
# name, path in metres (y down, so a rising angle is clockwise), what must be picked, and how
CASES = [
    ('a straight stroke across one line picks that line', seg((6, 2.2), (6.5, 3.9)), 'A', 'touch'),
    ('a stroke across three lines picks all three', seg((5, 2), (7, 8)), 'ABC', 'touch'),
    ('a stroke across a freehand line picks it', seg((6, 9), (6.4, 11)), 'F', 'touch'),
    ('a bent stroke across a line picks it', arc(6, 3, 1.5, 1, 200, 380), 'A', 'touch'),
    ('an unfinished clockwise loop round a line picks it', arc(7, 3, 6, 1.2, 0, 270), 'A', 'inside'),
    ('an unfinished loop the other way picks what it touches', arc(7, 4, 2, 1.6, 0, -260), 'AB', 'touch'),
    ('a closed clockwise loop picks only what is inside', arc(7, 4, 6.2, 2.2, 0, 358), 'AB', 'inside'),
    ('a closed loop the other way picks what it touches', arc(7, 6, 2, 1.6, 0, -358), 'BC', 'touch'),
    ('a stroke over nothing picks nothing', seg((13.5, 3), (14.5, 7)), '', None),
]
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'; assert src.count(mk) == 1
    open(os.path.join(SITE, 'la.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []; errs = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:500]), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1194, 'height': 834}, device_scale_factor=2); pg.on('pageerror', lambda e: errs.append(str(e))); m = pg.mouse
            await pg.goto(f'http://localhost:{PORT}/la.html'); await pg.wait_for_timeout(1500); ev = pg.evaluate
            async def draw(path, shot=None):
                q = [await ev('([x,y]) => __scr(x,y)', list(c)) for c in path]; await m.move(*q[0]); await (pg.keyboard.down('Alt') if in3d else pg.wait_for_timeout(0)); await m.down()
                for c in q[1:]: await m.move(*c)
                if shot: await pg.wait_for_timeout(250); await pg.screenshot(path=f'/tmp/la_{shot}.png')
                await m.up(); await pg.keyboard.up('Alt'); await pg.wait_for_timeout(300)
            for in3d in (False, True):
                v = '3D' if in3d else 'plan'
                for i, (name, path, want, mode) in enumerate(CASES):
                    await ev('d => __reset(d)', in3d); await pg.wait_for_timeout(400 if in3d else 150); s0 = await ev('__st()')
                    await draw(path, f'{v}_{i}' if i in (0, 4) else None); s = await ev('__st()')
                    check(f'{v}: {name}', s['ids'] == want and s['mode'] == mode, s)
                    check(f'{v}: ... and nothing is cut', (s['all'], s['n'], s['H']) == (s0['all'], s0['n'], s0['H']), (s0, s))
                    if i == 0: await pg.screenshot(path=f'/tmp/la_{v}_picked.png')
            await ev('__reset(false)'); btn = pg.locator('[data-act=quick][data-v=cutter]')
            check('the button is called Lasso', await btn.get_attribute('aria-label') == 'Lasso', await btn.get_attribute('aria-label'))
            for d in ('light', 'dark'): await ev('d => __theme(d)', d); await pg.wait_for_timeout(250); await pg.screenshot(path=f'/tmp/la_rail_{d}.png', clip={'x': 0, 'y': 80, 'width': 260, 'height': 640})
            check('no errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
