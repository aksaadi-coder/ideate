"""Run the Ideate geometry suite in headless Chromium.
Usage: python3 tests/run_suite.py [dist/site] [scenario ...]
Serves the built site, injects tests/geom_suite.js, prints one line per check, exits 1 on any failure."""
import asyncio, json, os, sys, subprocess, time, re
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]) else os.path.join(HERE, '..', 'dist', 'site')
ONLY = [a for a in sys.argv[1:] if not os.path.isdir(a)]
PORT = 8799

def make_page():
    src = open(os.path.join(SITE, 'index.html')).read()
    suite = open(os.environ.get('SUITE_JS') or os.path.join(HERE, 'geom_suite.js')).read()
    marker = '/* ---------- Start ---------- */'
    assert marker in src, 'start marker missing'
    src = src.replace(marker, suite + '\n' + marker, 1)
    open(os.path.join(SITE, 'suite.html'), 'w').write(src)

async def main():
    make_page()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1366, 'height': 1024})
            errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/suite.html'); await pg.wait_for_timeout(1500)
            await pg.evaluate("ensureManifold()"); await pg.wait_for_timeout(1500)
            if os.environ.get('VERBOSE'): await pg.evaluate("window.__verbose = true")
            if os.environ.get('EDGES'): await pg.evaluate("window.__edges = true")
            akf = os.environ.get('AKFILE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'ak_concept_study_2026-12-22.json')
            if os.path.exists(akf): await pg.evaluate(f"window.__akfile = {open(akf).read()}")
            aku = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'ak_u_block_2026-12-22.json')
            if os.path.exists(aku): await pg.evaluate(f"window.__akfileU = {open(aku).read()}")
            if os.environ.get('RAW'): await pg.evaluate("window.__raw = true")
            if os.environ.get('NOSEAM'): await pg.evaluate("window.__noseam = true")
            if os.environ.get('FUZZ'): await pg.evaluate(f"window.__fuzzRuns = {int(os.environ['FUZZ'])}")
            if os.environ.get('REPLAY'): await pg.evaluate(f"window.__replay = {open(os.environ['REPLAY']).read()}")
            res = await pg.evaluate(f"__suite({json.dumps(ONLY) if ONLY else 'null'})")
            shots = os.environ.get('SHOTS')
            if shots:
                # Final state of each named scenario, square footprint, seen from the south-east.
                os.makedirs(shots, exist_ok=True)
                for name in (ONLY or []):
                    await pg.evaluate(f"__suite({json.dumps([name])}, 'square')")
                    sv = os.environ.get('SHOTVIEW')   # th,ph,d,tx,ty,tz for one extra view of your own
                    views = [0.55, 0.55 + 3.1416] + ([sv] if sv else [])
                    for k, th in enumerate(views):
                        if isinstance(th, str): a, b, c, x, y, z = [float(q) for q in th.split(',')]; await pg.evaluate(f"__view({a}, {{ ph: {b}, d: {c}, tx: {x}, ty: {y}, tz: {z} }})")
                        else: await pg.evaluate(f"__view({th})")
                        await pg.wait_for_timeout(900)
                        await pg.screenshot(path=os.path.join(shots, f'{name}_{k}.png'))
            if os.environ.get('PROBE'):
                await pg.evaluate(f"__suite({json.dumps(ONLY)}, {json.dumps(os.environ.get('FOOT', 'square'))})"); print(json.dumps(await pg.evaluate("__probe()"))[:3000])
            bad = 0
            fails = [r for r in res if not r['ok'] and r.get('replay')]
            if fails: json.dump([r['replay'] for r in fails], open('/tmp/replays.json', 'w'))
            for r in res:
                if not r['ok']: bad += 1
                print(('ok  ' if r['ok'] else 'FAIL') + f"  {r['foot']:7} {r['name']}" + ('' if r['ok'] else '  -> ' + '; '.join(r['fails'])))
            print(f"\n{len(res) - bad}/{len(res)} checks passed" + (f"; page errors: {errs}" if errs else ''))
            await b.close()
            return 1 if bad or errs else 0
    finally:
        srv.terminate(); os.remove(os.path.join(SITE, 'suite.html'))

sys.exit(asyncio.run(main()))
