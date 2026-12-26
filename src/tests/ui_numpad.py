"""Interface check for the number pad: draw a block, open its height with a tap, type over the value, use a sum and
units, cancel by tapping away, use a hardware keyboard. Saves screenshots to /tmp/np*.png."""
import asyncio, json, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, '..', 'dist', 'site'); PORT = 8798
async def line(m, a, b, n=14):
    await m.move(*a); await m.down()
    for k in range(1, n + 1): await m.move(a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)
    await m.up()
async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got))); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1366, 'height': 1024}, has_touch=True)
            errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/index.html'); await pg.wait_for_timeout(1500); m = pg.mouse
            for a, bb in [((500, 400), (740, 400)), ((740, 400), (740, 560)), ((740, 560), (500, 560)), ((500, 560), (500, 400))]: await line(m, a, bb)
            await pg.evaluate("document.getElementById('planBtn').click()"); await pg.wait_for_timeout(2200)
            for (x, y) in [(640, 470), (683, 512), (600, 450), (700, 520)]:
                await m.click(x, y); await pg.wait_for_timeout(300)
                if await pg.is_visible('#hpIn'): break
            hp = await pg.query_selector('#hpIn'); box = await hp.bounding_box()
            check('height field is read-only to the system keyboard', await pg.evaluate("document.getElementById('hpIn').readOnly"))
            await pg.touchscreen.tap(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2); await pg.wait_for_timeout(300)
            check('tap opens the pad', await pg.is_visible('#numpad'))
            v0 = await pg.input_value('#hpIn'); x0 = await pg.inner_text('#npX')
            check('pad shows the current value, selected', x0 == v0 and await pg.evaluate("document.getElementById('npX').classList.contains('sel')"), (x0, v0))
            check('field is marked while editing', await pg.evaluate("document.getElementById('hpIn').classList.contains('npOn')"))
            await pg.screenshot(path='/tmp/np1.png')
            for k in ['1', '8']: await pg.click(f'#numpad [data-np="{k}"]')
            check('first key replaces the value', await pg.inner_text('#npX') == '18', await pg.inner_text('#npX'))
            await pg.click('#numpad [data-np="ok"]'); await pg.wait_for_timeout(400)
            h = await pg.evaluate("document.getElementById('hpIn') && document.getElementById('hpIn').value")
            check('tick applies it: height 18', h in ('18', '18.0'), h)
            check('pad closes after applying', not await pg.is_visible('#numpad'))
            # A sum with units: 3 x 450cm
            await pg.click('#hpIn'); await pg.wait_for_timeout(200)
            for k in ['3', '*', '4', '5', '0', 'cm']: await pg.click(f'#numpad [data-np="{k}"]')
            check('sum shows its result', '13.5' in await pg.inner_text('#npR'), await pg.inner_text('#npR'))
            await pg.screenshot(path='/tmp/np2.png')
            await pg.click('#numpad [data-np="ok"]'); await pg.wait_for_timeout(400)
            h = await pg.evaluate("document.getElementById('hpIn').value")
            check('3 x 450 cm gives 13.5 m', h in ('13.5',), h)
            # Tap away cancels
            await pg.click('#hpIn'); await pg.click('#numpad [data-np="9"]'); await m.click(1000, 800); await pg.wait_for_timeout(300)
            h = await pg.evaluate("document.getElementById('hpIn') ? document.getElementById('hpIn').value : 'gone'")
            check('tapping away cancels', not await pg.is_visible('#numpad') and h in ('13.5', 'gone'), h)
            # Hardware keyboard
            await pg.evaluate("Array.from(document.querySelectorAll('#tl button, #top button')).length")
            for (x, y) in [(640, 470), (683, 512), (600, 450)]:
                await m.click(x, y); await pg.wait_for_timeout(300)
                if await pg.is_visible('#hpIn'): break
            await pg.click('#hpIn'); await pg.keyboard.type('9'); await pg.keyboard.press('Backspace'); await pg.keyboard.type('6.5+2'); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(400)
            h = await pg.evaluate("document.getElementById('hpIn') ? document.getElementById('hpIn').value : 'gone'")
            check('keyboard typing and Return: 6.5+2 = 8.5', h == '8.5', h)
            # Bad input shakes and stays open
            await pg.click('#hpIn'); await pg.click('#numpad [data-np="+"]'); await pg.click('#numpad [data-np="ok"]'); await pg.wait_for_timeout(100)
            check('an unfinished sum keeps the pad open', await pg.is_visible('#numpad'))
            await pg.keyboard.press('Escape')
            # Every number field in the app gets the pad
            n = await pg.evaluate("(() => { const all = [...document.querySelectorAll('input[type=number]')]; return [all.length, all.filter(i => i.dataset.np === '1' && i.readOnly).length]; })()")
            check('every number field on screen uses the pad', n[0] == n[1], n)
            await pg.evaluate("document.querySelector('[data-act=settings]') && document.querySelector('[data-act=settings]').click()"); await pg.wait_for_timeout(500)
            n2 = await pg.evaluate("(() => { const all = [...document.querySelectorAll('input[type=number]')]; return [all.length, all.filter(i => i.dataset.np === '1' && i.readOnly).length]; })()")
            check('settings fields too (' + str(n2[0]) + ')', n2[0] == n2[1] and n2[0] > 0, n2)
            if n2[0]:
                await pg.evaluate("(() => { document.querySelector('#settings').classList.remove('open'); document.querySelector('#top [data-k=sun]').click(); })()"); await pg.wait_for_timeout(400)   # north is in the sun's menu
                await pg.click('#northIn'); await pg.wait_for_timeout(200); await pg.screenshot(path='/tmp/np3.png')
                hid = await pg.evaluate("[...document.querySelectorAll('#npU .u')].filter(b => !b.hidden).map(b => b.dataset.np)")
                check('an angle field offers degrees only', hid == ['deg'], hid)
                await pg.keyboard.press('Escape')
            check('no page errors', not errs, errs)
            await b.close()
    finally:
        srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
sys.exit(asyncio.run(main()))
