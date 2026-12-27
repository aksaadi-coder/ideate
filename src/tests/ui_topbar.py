"""The top bar is in groups with a hairline between them (0.9.25), with room between the buttons and none that does nothing (0.9.46).
 1. The groups and their order; every button is there once.
 2. The gap between two groups is wider than the gap inside one, and no hairline is left with nothing beside it.
 3. The bar clears both corners on each iPad size, in plan and 3D, and every working button can be tapped.
 4. Grid and Export open under their own button; the switches still switch.
Pictures: OUT (default /tmp/tb)/*.png."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8837; OUT = os.environ.get('OUT') or '/tmp/tb'
WANT = [['layers'], ['snap', 'grid'], ['floors', 'areas', 'dims'], ['views', 'sun', 'site'], ['export']]
SIZES = [(1366, 1024), (1204, 1000), (1194, 834), (1041, 800), (1040, 800), (1024, 1366), (834, 1194), (821, 1180), (820, 1180), (880, 1000), (819, 1000), (761, 1000), (744, 1133), (694, 834)]
BAR = """() => { const box = q => { const r = document.querySelector(q).getBoundingClientRect(); return [r.left, r.right]; };
  const bs = [...document.querySelectorAll('#top .ib')].map(b => { const r = b.getBoundingClientRect(); return { k: b.dataset.k, g: [...document.querySelectorAll('#top .tgrp')].indexOf(b.closest('.tgrp')), l: r.left, r: r.right, w: r.width, hit: r.width > 0 && b.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)) }; });
  return { tl: box('#tl'), top: box('#top'), tr: box('#tr'), bs }; }"""
async def main():
    os.makedirs(OUT, exist_ok=True)
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1204, 'height': 1000}, has_touch=True, device_scale_factor=2); pg = await ctx.new_page(); pg.set_default_timeout(8000); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/index.html'); await pg.wait_for_timeout(1500)
            got = await pg.evaluate("[...document.querySelectorAll('#top .tgrp')].map(g => [...g.querySelectorAll('.ib')].map(b => b.dataset.k))"); check('the groups and their order', got == WANT, got)
            check('every group has a name for screen readers', bool(got) and await pg.evaluate("[...document.querySelectorAll('#top .tgrp')].every(g => g.getAttribute('role') === 'group' && g.getAttribute('aria-label'))"))
            for in3d in (False, True):
                if in3d: await pg.click('#planBtn'); await pg.wait_for_timeout(1200)
                for w, h in SIZES:
                    await pg.set_viewport_size({'width': w, 'height': h}); await pg.wait_for_timeout(200); r = await pg.evaluate(BAR); n = f'{w} wide, {"3D" if in3d else "plan"}: '; vis = [x for x in r['bs'] if x['w']]
                    check(n + 'clears both corners', r['tl'][1] + 4 <= r['top'][0] and r['top'][1] + 4 <= r['tr'][0], (r['tl'], r['top'], r['tr']))
                    check(n + 'every button can be tapped', all(x['hit'] and x['w'] >= 37 for x in vis), vis)
                    gaps = [(a['g'] != c['g'], c['l'] - a['r']) for a, c in zip(vis, vis[1:])]; inside = [g for s, g in gaps if not s]; between = [g for s, g in gaps if s]
                    check(n + 'groups stand apart', len(between) == 4 and min(between) >= max(inside) + 4, gaps)
                    if w >= 820: check(n + 'buttons side by side have room between them', min(inside) >= 5, inside)
                    if not in3d: await pg.screenshot(path=f'{OUT}/bar_{w}.png', clip={'x': 0, 'y': 0, 'width': w, 'height': 90})
                await pg.set_viewport_size({'width': 1204, 'height': 1000})
            for k, pop in (('snap', '#snapPop'), ('grid', '#gridPop'), ('export', '#exportPop')):
                await pg.click(f'#top [data-k={k}]'); await pg.wait_for_timeout(400); r = await pg.evaluate("([k, p]) => { const a = document.querySelector(`#top [data-k=${k}]`).getBoundingClientRect(), q = document.querySelector(p).getBoundingClientRect(); return [a.left + a.width / 2, q.left, q.right]; }", [k, pop])
                check(f'{k} opens under its button', await pg.is_visible(pop) and r[1] < r[0] < r[2], r); await pg.click(f'#top [data-k={k}]')
            for k in ('floors', 'dims', 'layers'):   # the magnet opens a menu: ui_snap.py
                on = lambda: pg.evaluate("k => document.querySelector(`#top [data-k=${k}]`).classList.contains('on')", k); a = await on(); await pg.click(f'#top [data-k={k}]'); c = await on(); await pg.click(f'#top [data-k={k}]'); check(f'{k} switches and switches back', a != c and await on() == a, (a, c))
            await pg.click('#planBtn'); await pg.wait_for_timeout(900)
            for th in ('light', 'dark'):
                await pg.emulate_media(color_scheme=th); await pg.wait_for_timeout(300); await pg.screenshot(path=f'{OUT}/screen_{th}.png')
            check('no errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
