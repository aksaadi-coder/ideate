"""The tool bar on the left (0.9.50): colour, size, strength and guides sit under the pen, and no button moves when the tool
changes; what they act on. Pictures: OUT/*.png."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8959); OUT = os.environ.get('OUT') or '/tmp/ra'
TOPS = "() => [...document.querySelectorAll('#rail .tool, #rail .gb')].map(b => [b.dataset.act + ':' + (b.dataset.v || ''), Math.round(b.getBoundingClientRect().top)])"
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src; page = 'ra.html'
    open(os.path.join(SITE, page), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:400]), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist']); errs = []
            pg = await b.new_page(viewport={'width': 1106, 'height': 760}); pg.set_default_timeout(6000); pg.on('pageerror', lambda e: errs.append(str(e))); ev = lambda s: pg.evaluate('s => __in(s)', s)
            await pg.goto(f'http://localhost:{PORT}/{page}'); await pg.wait_for_timeout(1500); await ev("(S.theme = 'light', applyTheme(), tool = 'fineliner', renderRail(), 1)")
            t0 = await pg.evaluate(TOPS); acts = [q[0] for q in t0]; print('   ', acts); check('guides come before notes, the library, the eraser and the lasso', acts == ['penBtn:', 'panel:guides', 'noteBtn:', 'shelfBtn:', 'quick:eraser', 'quick:cutter'], acts)
            y = await pg.evaluate("() => ['penBtn', 'colour', 'size', 'opacity', 'guides'].map(k => document.querySelector(`#rail [data-act=${k}], #rail [data-v=${k}]`).getBoundingClientRect().top)"); check('under the pen: colour, size, strength, guides', y == sorted(y), y)
            async def drag(*q):
                await pg.mouse.move(*q[0]); await pg.mouse.down()
                for k in q[1:]: await pg.mouse.move(*k, steps=5)
                await pg.mouse.up(); await pg.wait_for_timeout(200)
            await drag([300, 300], [450, 300])
            async def still(name):
                await pg.wait_for_timeout(150); t = await pg.evaluate(TOPS); check(name + ': no button has moved', [q[1] for q in t] == [q[1] for q in t0], t); await pg.screenshot(path=f'{OUT}/{name}.png', clip={'x': 0, 'y': 80, 'width': 120, 'height': 680})
            await pg.click('#rail [data-v=eraser]'); await still('eraser'); check('the eraser has its two ways and a size', await pg.locator('#rail [data-act=eraseMode]').count() == 2 and await pg.locator('#rail [data-v=size]').is_enabled() and not await pg.locator('#rail [data-v=colour]').count())
            await pg.click('#rail [data-act=eraseMode][data-v=part]'); check('its way can be changed there', await ev("pen('eraser').pr") is True); await pg.click('#rail [data-act=eraseMode][data-v=whole]')
            await pg.click('#rail [data-v=cutter]'); await still('lasso'); check('nothing picked: the three are faint and off', await pg.locator('#rail .rb:disabled').count() == 3)
            await drag([270, 270], [480, 270], [480, 330], [270, 330], [270, 272]); await still('picked'); check('a line picked: they act on it', await pg.locator('#rail .rb:disabled').count() == 0 and 'Selection' in await pg.inner_text('#rail'))
            await pg.click('#rail [data-v=colour]'); check('and its colour opens', await pg.is_visible('#rp')); await ev('(closePops(), clearSel(), 1)')
            await pg.click('#rail [data-act=noteBtn]'); await still('notes'); await ev("(takeShelf('person', 'woman'), closePops(), 1)"); await still('people'); check('people: the size is a height', '1.68 m' in await pg.inner_text('#rail [data-v=size]'))
            await pg.click('#rail [data-act=drawMode][data-v=precise]'); await still('precise')
            r = await pg.evaluate("() => { const a = document.querySelector('#rail').getBoundingClientRect(); return [a.bottom, innerHeight]; }"); check('it fits a window 760 high', r[0] <= r[1] - 8, r); check('no errors in the page', not errs, errs[:3])
    finally:
        srv.terminate(); os.remove(os.path.join(SITE, page))
    print('all passed' if not fails else f'{len(fails)} FAILED: ' + '; '.join(fails)); sys.exit(bool(fails))
asyncio.run(main())
