"""Typed sizes for pens, rubber, notes and a selection (0.9.28).
 1. The size at the top of the panel opens the number pad and takes an exact figure, with sums and units in millimetres.
 2. A preset's own number is typed by tapping it when it is the one in use, or by holding it; it is kept after a reload.
 3. Figures outside the tool's limits stop at the limit and say so. Tapping away changes nothing.
 4. Opacity, smoothing and the size of a selection take typed figures; undo brings the selection's size back.
Pictures: OUT (default /tmp/sz)/*.png."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8841; OUT = os.environ.get('OUT') or '/tmp/sz'
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src
    open(os.path.join(SITE, 'sz.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))   # a test copy that lets the checks look inside the app
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1204, 'height': 1000}, has_touch=True, device_scale_factor=2); pg = await ctx.new_page(); pg.set_default_timeout(5000); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/sz.html'); await pg.wait_for_timeout(1500); ev = lambda s: pg.evaluate('s => __in(s)', s)
            async def tap(q): await pg.tap(q); await pg.wait_for_timeout(60)
            async def keys(*ks):
                for k in ks: await tap(f'#numpad [data-np="{k}"]')
            async def pad(): return await pg.is_visible('#numpad')
            async def pens(k): return await ev(f"pen('{k}')")
            async def hold(q):
                r = await pg.locator(q).bounding_box(); await pg.mouse.move(r['x'] + r['width'] / 2, r['y'] + r['height'] / 2); await pg.mouse.down(); await pg.wait_for_timeout(700); await pg.mouse.up(); await pg.wait_for_timeout(60)
            size = '#rail [data-act=panel][data-v=size]'
            await tap('#rail [data-v=eraser]'); await tap(size)
            if not await pg.locator('#szN').count(): check('the size can be typed', False, 'no field'); return 1
            await tap('#szN'); check('tapping the size opens the pad', await pad())
            gap = await ev("document.querySelector('#numpad').getBoundingClientRect().left - document.querySelector('#rp').getBoundingClientRect().right"); check('the pad is beside the panel, not over it', gap >= 0, gap)
            check('a line size offers mm and cm', await ev("[...document.querySelectorAll('#npU .u')].filter(b => !b.hidden).map(b => b.dataset.np).join()") == 'mm,cm')
            await pg.screenshot(path=f'{OUT}/size.png')
            await keys('1', '2', '.', '5', 'ok'); s = await pens('eraser'); check('rubber 12.5 mm', s['s'] == 12.5 and not await pad(), s)
            check('shown on the panel and the rail', await pg.input_value('#szN') == '12.5' and await pg.inner_text(size) == '12.5')
            await tap('#szN'); await keys('1', '.', '5', 'cm', 'ok'); s = await pens('eraser'); check('1.5 cm gives 15 mm', s['s'] == 15, s)
            await tap('#szN'); await keys('3', 'mm', '+', '4', 'ok'); s = await pens('eraser'); check('3 mm + 4 gives 7 mm', s['s'] == 7, s)
            await tap('#szN'); await keys('9', '0', 'ok'); s = await pens('eraser'); t = await pg.inner_text('#toast'); check('90 stops at 40 and says so', s['s'] == 40 and '2 to 40 mm' in t, (s, t))
            await tap('#rp .preset button:nth-child(2)'); s = await pens('eraser'); check('tapping a preset uses it', s['s'] == 10 and not await pad(), s)
            await tap('#rp .preset button:nth-child(2)'); check('tapping it again opens the pad', await pad() and await pg.inner_text('#npX') == '10')
            await pg.wait_for_timeout(300); await pg.screenshot(path=f'{OUT}/preset.png')
            await keys('1', '3', 'ok'); s = await pens('eraser'); check('its number becomes 13 and is used', s['presets'] == [4, 13, 24] and s['s'] == 13, s)
            await hold('#rp .preset button:nth-child(3)'); check('holding another opens the pad for that one', await pad() and await pg.inner_text('#npX') == '24')
            await keys('3', '0', 'ok'); s = await pens('eraser'); check('held preset typed', s['presets'] == [4, 13, 30] and s['s'] == 30, s)
            await tap('#rp .preset button:nth-child(3)'); await keys('8'); await tap('#rp .lbl'); s = await pens('eraser'); check('tapping away changes nothing', not await pad() and s['presets'][2] == 30 and await pg.locator('.preset .edit').count() == 0, s)
            await tap('#rail [data-act=penBtn]'); await tap(size); await tap('#szN'); await keys('0', '.', '2', '5', 'ok'); s = await pens('fineliner'); check('pen 0.25 mm; the rubber keeps its own', s['s'] == 0.25 and (await pens('eraser'))['s'] == 30, s)
            await tap('#szN'); await keys('1', '.', '2', '5', 'ok'); check('1.25 is shown as 1.25', await pg.inner_text(size) == '1.25' and await pg.input_value('#szN') == '1.25', await pg.inner_text(size)); await pg.screenshot(path=f'{OUT}/pen.png')
            await tap('#smN'); await keys('4', '2', 'ok'); s = await pens('fineliner'); check('smoothing 42%', s['sm'] == 0.42, s)
            await ev("(() => { const i = document.querySelector('#sz'); i.value = 500; i.dispatchEvent(new Event('input', { bubbles: true })); })()"); s = await pens('fineliner'); check('the slider still works and updates the figure', float(await pg.input_value('#szN')) == s['s'] != 1.25, s)
            await tap('#rail [data-v=opacity]'); await tap('#opN'); check('a percentage has no point or units', await ev("document.querySelector('[data-np=\".\"]').disabled && [...document.querySelectorAll('#npU .u')].every(b => b.hidden)"))
            await keys('6', '5', 'ok'); s = await pens('fineliner'); check('opacity 65%', s['o'] == 0.65, s)
            await tap('#rail [data-v=opacity]')
            for k in ('text', 'dimension', 'arrow', 'pencil', 'marker', 'tone', 'shape'):
                await ev(f"(() => {{ tool = '{k}'; panel = 'size'; renderRail(); renderPanel(); }})()"); await tap('#szN'); await keys('5', '.', '5', 'ok'); s = await pens(k); hi = await ev(f"PENS['{k}'].range"); w = min(5.5, hi[1]); check(f'{k}: 5.5 typed gives {w}', s['s'] == max(w, hi[0]), s)
            # A selection
            await ev("(() => { tool = 'fineliner'; panel = null; renderRail(); renderPanel(); })()"); m = pg.mouse; await m.move(500, 600); await m.down()
            for i in range(20): await m.move(500 + i * 15, 600 + (i % 5) * 6)
            await m.up(); await pg.wait_for_timeout(300)
            n = await ev("(() => { const sh = activeSheet(); return sh.strokes.length; })()"); check('a line is drawn', n == 1, n)
            await tap('#rail [data-v=cutter]'); await m.move(440, 540); await m.down()
            for q in [(860, 540), (860, 700), (440, 700), (440, 542)]: await m.move(*q, steps=8)
            await m.up(); await pg.wait_for_timeout(400); w0 = await ev("activeSheet().strokes[0].w"); await tap(size); await tap('#szN'); await keys('2', '.', '4', 'ok')
            w = await ev("activeSheet().strokes[0].w / 2.835"); check('selected line set to 2.4 mm', abs(w - 2.4) < 1e-6 and await pg.input_value('#szN') == '2.4', w); await pg.screenshot(path=f'{OUT}/selection.png')
            await ev("document.querySelector('[data-act=undo]').click()"); await pg.wait_for_timeout(300); w = await ev("activeSheet().strokes[0].w"); check('undo brings its size back', w == w0, (w, w0))
            await pg.wait_for_timeout(1500); await pg.reload(); await pg.wait_for_timeout(1800); s = await pens('eraser'); check('kept after a reload', s['presets'] == [4, 13, 30] and s['s'] == 30, s)
            # A narrow window has no room beside the panel: the pad must still be wholly on screen
            await pg.set_viewport_size({'width': 694, 'height': 834}); await tap('#rail [data-v=eraser]'); await tap(size); await tap('#szN'); r = await pg.locator('#numpad').bounding_box(); check('pad is on screen in a narrow window', r['x'] >= 0 and r['y'] >= 0 and r['x'] + r['width'] <= 694 and r['y'] + r['height'] <= 834, r); await pg.screenshot(path=f'{OUT}/narrow.png')
            check('no page errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
sys.exit(asyncio.run(main()))
