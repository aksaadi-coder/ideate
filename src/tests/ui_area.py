"""Interface check for shape areas: draw a closed rectangle, pick it in 3D (the pull-up panel shows its area), pick its
lines with the lasso in plan (the selection bar shows its area), and check both against the block it becomes."""
import asyncio, os, re, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, '..', 'dist', 'site'); PORT = 8797
async def line(m, a, b, n=14):
    await m.move(*a); await m.down()
    for k in range(1, n + 1): await m.move(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
    await m.up()
def area(t):
    m = re.search(r'([\d,]+\.?\d*)\s*m²', t or ''); return float(m.group(1).replace(',', '')) if m else None
async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got))); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1366, 'height': 1024})
            errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/index.html'); await pg.wait_for_timeout(1500); m = pg.mouse
            for a, bb in [((500, 400), (740, 400)), ((740, 400), (740, 560)), ((740, 560), (500, 560)), ((500, 560), (500, 400))]: await line(m, a, bb)
            # Knife around the shape, in plan
            await pg.click('[data-act=quick][data-v=cutter]'); await pg.wait_for_timeout(200)
            pts = [(450, 350), (800, 350), (800, 620), (450, 620), (450, 352)]
            await m.move(*pts[0]); await m.down()
            for a, bb in zip(pts, pts[1:]):
                for k in range(1, 11): await m.move(a[0] + (bb[0] - a[0]) * k / 10, a[1] + (bb[1] - a[1]) * k / 10)
            await m.up(); await pg.wait_for_timeout(400)
            t = await pg.evaluate("(document.querySelector('#selbar .selArea') || {}).textContent || ''")
            a_sel = area(t); check('the selection bar shows the shape\'s area', a_sel is not None, t)
            await pg.screenshot(path='/tmp/ar1.png')
            # Pick lines that make no closed shape: no area
            await pg.click('[data-act=selDone]'); await pg.wait_for_timeout(200)
            pts = [(450, 380), (780, 380), (780, 420), (450, 420), (450, 382)]
            await m.move(*pts[0]); await m.down()
            for a, bb in zip(pts, pts[1:]):
                for k in range(1, 11): await m.move(a[0] + (bb[0] - a[0]) * k / 10, a[1] + (bb[1] - a[1]) * k / 10)
            await m.up(); await pg.wait_for_timeout(400)
            has = await pg.evaluate("!!document.querySelector('#selbar .selArea')")
            check('a pick that is not a closed shape shows no area', not has)
            if await pg.is_visible('[data-act=selDone]'): await pg.click('[data-act=selDone]')
            await pg.evaluate("document.querySelector('[data-act=quick]') && document.querySelector('[data-act=quick]').click()")
            # Pick the surface in 3D
            await pg.evaluate("document.getElementById('planBtn').click()"); await pg.wait_for_timeout(2200)
            for (x, y) in [(640, 470), (683, 512), (600, 450), (700, 520)]:
                await m.click(x, y); await pg.wait_for_timeout(300)
                if await pg.is_visible('#hpIn'): break
            t2 = await pg.inner_text('#hpFl'); a_face = area(t2)
            check('the pull-up panel shows the area of the picked shape', a_face is not None, t2)
            await pg.screenshot(path='/tmp/ar2.png')
            check('both show the same area', a_sel is not None and a_face is not None and abs(a_sel - a_face) < 0.05, (a_sel, a_face))
            await pg.click('#hpIn'); await pg.keyboard.type('4.5'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500)
            t3 = await pg.evaluate("document.querySelector('#areas') ? document.querySelector('#areas').innerText : document.body.innerText")
            gfa = area(re.search(r'[\d,.]+\s*m² GFA', t3).group(0)) if re.search(r'[\d,.]+\s*m² GFA', t3) else None
            check('the block it becomes has that area (one floor)', gfa is not None and a_face is not None and abs(gfa - round(a_face)) <= 1, (gfa, a_face))
            check('no page errors', not errs, errs)
            await b.close()
    finally:
        srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
sys.exit(asyncio.run(main()))
