"""Sun and shadows (0.9.43): where the sun stands against another library, the shadows it throws on the ground, the menu, the
day played through, saved views. Pictures: OUT (default /tmp/cv)/*.png."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8906); OUT = os.environ.get('OUT') or '/tmp/cv'
HELP = r"""
window.__drag = (type, a, b, n = 12) => { const c = T.c, go = (t, q) => c.dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerType: type, pointerId: 21, isPrimary: true, button: t === 'pointermove' ? -1 : 0, buttons: 1, clientX: q[0], clientY: q[1], pressure: 0.5 }));
  go('pointerdown', a); for (let i = 1; i <= n; i++) go('pointermove', [a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n]); go('pointerup', b); };
window.__tap = (type, a) => __drag(type, a, a, 0);
window.__at = (x, y, z) => project3(toThree(T.THREE, [x, y, z])).slice(0, 2);
window.__mk = (id, x, y, w, d, n) => withFloors({ id, sheet: P.sheets[0].id, src: 't' + id, free: true, pts: [[x, y], [x + w, y], [x + w, y + d], [x, y + d]].map(q => q.map(v => v * PXM)), clean: true, fit: true, h: 0.1, name: 'Block ' + id }, n);
window.__set = l => { faceEd = null; blkSel = null; P.blocks = l; H.length = 0; F.length = 0; clearSel(); build3D(); refreshPill(); };
window.__cam = o => { Object.assign(T.cam, { th: 0.5, ph: 1.05, d: 42, tx: 6, ty: 5, tz: 4, axo: false, elev: null, two: false }, o || {}); placeCamera(); render3D(); refreshPill(); };
window.__v = () => blocks().map(b => Math.round(volumeOf(b) * 100) / 100);
"""
# Worked out for 2026 with PyEphem, a separate astronomy library: place, month, day, (height, bearing) at 9:00, 12:00 and 15:30, sunrise and sunset in minutes.
KNOWN = [["Dubai", 3, 21, [[34.39, 108.44], [64.3, 164.8], [39.16, 248.01]], 382.1, 1110.4],
  ["Dubai", 6, 21, [[44.53, 81.15], [84.97, 109.41], [47.08, 278.02]], 329.4, 1151.9],
  ["Dubai", 12, 21, [[21.94, 131.52], [41.21, 174.85], [22.58, 227.83]], 419.8, 1054.0],
  ["London", 3, 21, [[25.45, 126.03], [38.83, 177.54], [23.65, 237.49]], 361.1, 1095.2],
  ["London", 6, 21, [[36.31, 97.5], [59.48, 150.98], [50.18, 239.34]], 283.1, 1281.6],
  ["London", 12, 21, [[5.6, 139.65], [15.11, 180.34], [2.21, 227.02]], 483.8, 953.4],
  ["Sydney", 3, 21, [[24.0, 72.48], [52.95, 26.52], [41.45, 306.79]], 418.7, 1145.6],
  ["Sydney", 6, 21, [[18.97, 42.56], [32.71, 359.15], [13.59, 310.86]], 419.9, 1013.8],
  ["Sydney", 12, 21, [[38.53, 94.47], [74.41, 51.46], [54.28, 276.47]], 340.6, 1205.4],
  ["New York", 3, 21, [[22.0, 109.75], [47.25, 156.39], [37.82, 229.18]], 417.6, 1149.2],
  ["New York", 6, 21, [[37.81, 90.18], [68.89, 140.47], [53.85, 253.26]], 325.1, 1230.7],
  ["New York", 12, 21, [[14.23, 139.32], [25.87, 181.48], [8.73, 228.6]], 436.6, 991.8],
  ["Singapore", 3, 21, [[27.03, 90.5], [71.98, 93.45], [55.48, 268.52]], 428.7, 1155.2],
  ["Singapore", 6, 21, [[26.49, 64.36], [62.67, 34.84], [48.83, 305.26]], 420.4, 1152.5],
  ["Singapore", 12, 21, [[26.16, 117.04], [60.92, 149.39], [46.47, 232.97]], 421.2, 1144.0]]
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src
    open(os.path.join(SITE, 'sn.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    near = lambda a, b, t=0.6: len(a) == len(b) and all(abs(x - y) < t for x, y in zip(a, b))
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1204, 'height': 1000}, has_touch=True); pg = await ctx.new_page(); pg.set_default_timeout(4000); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            ev = lambda s: pg.evaluate('s => __in(s)', s); settle = lambda ms=350: pg.wait_for_timeout(ms); shot = lambda n: pg.screenshot(path=f'{OUT}/{n}.png')
            async def start():
                await pg.goto(f'http://localhost:{PORT}/sn.html'); await pg.wait_for_timeout(1500); await ev('ensureManifold().then(() => 1)'); await ev('(() => {' + HELP + '})()')
            await start(); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1600)
            pen = lambda a, c: ev(f"__drag('pen', __at({a}), __at({c}))"); tap = lambda a, k='pen': ev(f"__tap('{k}', __at({a}))"); vol = lambda: ev('__v()'); act = lambda a, v=None: pg.click(f'#hp [data-act={a}]' + (f'[data-v={v}]' if v else ''))
            async def typed(d): await pg.evaluate(f"() => {{ const i = document.querySelector('#fpIn'); i.value = '{d}'; i.dispatchEvent(new Event('change')); }}"); await settle()
            V = 96 * 13.5
            async def fresh(l="[__mk('1', 0, 0, 12, 8, 3)]"): await ev(f"(() => {{ __set({l}); __cam(); }})()"); await settle()
            async def face(at): await tap(at, 'touch'); await settle(500); await tap(at, 'touch'); await settle(500)
            tap_sun = lambda: pg.click('#top [data-k=sun]')
            # 1. Where the sun stands, against another library
            worst = [0, 0]; edges = 0
            for name, m, d, hs, rise, set_ in KNOWN:
                r = await ev(f"(() => {{ const z = SUN_PLACES.find(q => q[0] === '{name}'); const u = {{ on: true, place: z[0], lat: z[1], lon: z[2], off: 0, m: {m}, d: {d}, min: 0 }}; const k = sunDay(u); return [[540, 720, 930].map(t => {{ const q = sunAt(sunMoment(u, t), u.lat, u.lon); return [q.alt, q.az]; }}), k.rise, k.set, sunYear]; }})()")
                for (a, z), (a2, z2) in zip(r[0], hs): worst = [max(worst[0], abs(a - a2)), max(worst[1], abs((z - z2 + 180) % 360 - 180) * __import__('math').cos(__import__('math').radians(a2)))]
                edges = max(edges, abs(r[1] - rise), abs(r[2] - set_))
            print('      furthest out: height', round(worst[0], 3), 'bearing', round(worst[1], 3), 'degrees; sunrise or sunset', round(edges, 2), 'minutes'); check('45 sun positions in 5 cities, within 0.3 degrees', max(worst) < 0.3, worst); check('30 sunrises and sunsets, within 1.5 minutes', edges < 1.5, edges)
            r = await ev("[sunDay({ place: 'Other', lat: 70, lon: 20, off: 1, m: 6, d: 21 }), sunDay({ place: 'Other', lat: 70, lon: 20, off: 1, m: 12, d: 21 })]"); check('far north: up all day in June, not at all in December', r[0].get('all') and r[1].get('none'), r)
            # 2. The menu
            await fresh("[__mk('1', 0, 0, 12, 8, 3), __mk('2', 18, 2, 6, 6, 6)]"); await shot('sn-0-before'); n0 = await ev('H.length'); await tap_sun(); await settle(); await ev("setSun({ place: 'Dubai', lat: 25.2, lon: 55.27, m: 12, d: 21, min: 930 }), renderSunPop()"); await settle(); await shot('sn-1-menu')
            check('the sun button opens its menu and is lit', await pg.is_visible('#sunPop') and await ev("P.sun.on && document.querySelector('#top [data-k=sun]').classList.contains('on')")); check('Dubai to begin with', await ev("P.sun.place") == 'Dubai'); r = await pg.inner_text('#sunPop'); check('it says where the sun is', '°' in r and 'high, in the south-west' in r and 'Sunrise 07:00' in r.replace('06:59', '07:00').replace('07:01', '07:00'), r)
            # A post's shadow on the ground, measured: as long and in the direction the sun says
            vec = lambda: ev("(() => { const d = new T.THREE.Vector3().subVectors(T.sun.position, T.sun.target.position).normalize(); return [d.x, d.y, d.z]; })()")
            import math
            k = await ev('sunNow()'); v = await vec(); check('the light comes from there: north is up the sheet', abs(math.degrees(math.asin(v[1])) - k['alt']) < 0.01 and abs((math.degrees(math.atan2(v[0], -v[2])) - k['az'] + 180) % 360 - 180) < 0.01, (v, k))
            shade = """(pts => { render3D(); const cv = T.r.domElement, cam = camNow(); T.r.render(T.scene, cam); const g = T.r.getContext(), w = g.drawingBufferWidth, h = g.drawingBufferHeight, px = new Uint8Array(4); return pts.map(q => { const s = project3(toThree(T.THREE, q)); g.readPixels(Math.round(s[0] / innerWidth * w), Math.round(h - s[1] / innerHeight * h), 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); return px[0] * px[3] / 255 + (255 - px[3]); }); })"""
            async def edge_ok(name):   # just inside and just outside the shadow of the far corner of the roof of block 1
                r = await ev("(() => { const w = sunDir(sunNow()), H = 13.5, cs = [[0, 0], [12, 0], [12, 8], [0, 8]].map(c => [c[0] - w[0] / w[1] * H, c[1] - w[2] / w[1] * H]); const m = [cs.reduce((t, c) => t + c[0], 0) / 4, cs.reduce((t, c) => t + c[1], 0) / 4]; const far = cs.slice().sort((a, b) => Math.hypot(b[0] - 6, b[1] - 4) - Math.hypot(a[0] - 6, a[1] - 4))[0], go = k => [m[0] + (far[0] - m[0]) * k, m[1] + (far[1] - m[1]) * k, 0]; T.cam.tx = far[0]; T.cam.tz = far[1]; T.cam.d = 50; placeCamera(); return [go(0.93), go(1.07)]; })()")
                q = await ev(shade + '(' + str(r) + ')'); check(name + ': the roof corner\'s shadow ends where it should', q[1] - q[0] > 12, (r, q))
            await fresh(); await ev('__cam({ ph: 0.35, d: 90, tx: 6, tz: 0, ty: 0 })'); await tap_sun() if await pg.is_visible('#sunPop') else None
            for m, t in ((12, 720), (12, 930), (6, 540), (3, 1020)):
                await ev(f'setSun({{ m: {m}, d: 21, min: {t} }})'); await settle(); await edge_ok(f'21/{m} at {t // 60}:{t % 60:02d}')
            await fresh("[__mk('1', 0, 0, 12, 8, 3)]"); await ev("(() => { __cam({ d: 12, tx: 12, tz: 8, ty: 0, th: 0.5 }); setSun({ m: 12, min: 930 }); })()"); await settle(500); r = await ev(shade + '([[12.04, 4, 0], [12.04, 6, 0], [12.3, 5, 0]])'); check('the shadow starts at the foot of the wall, with no strip of light', max(r) - min(r) < 12, r); await ev('__cam({ ph: 0.35, d: 90, tx: 6, tz: 0, ty: 0 })')
            await ev('(() => { P.north = 40; showSun(); renderCam(true); })()'); await settle(); await edge_ok('with north turned 40 degrees'); await shot('sn-2-north')
            # The north elevation is the side of the building that faces north most (it looks straight at the building), wherever north is
            for d in (0, 40, 250):
                r = await ev(f"(() => {{ P.north = {d}; T.cam.elev = 'N'; placeCamera(); const p = new T.THREE.Vector3().subVectors(T.ortho.position, new T.THREE.Vector3(T.cam.tx, T.cam.ty, T.cam.tz)).normalize(); T.cam.elev = null; const n = sunDir({{ az: 0, alt: 0 }}); VC.grp.rotation.y = -P.north * Math.PI / 180; const c = new T.THREE.Vector3(0, 0, -1).applyEuler(VC.grp.rotation); return [p.x * n[0] + p.z * n[2], c.x * n[0] + c.z * n[2]]; }})()"); check(f'north at {d}: the elevation is the side that faces north most, and the cube and the sun agree', r[0] > 0.7071 and r[1] > 0.9999, r)
            await ev('(() => { P.north = 0; __cam(); showSun(); })()')
            # 3. Typed and dragged
            async def key(sel, txt):
                await pg.click(sel); await settle(250); await pg.keyboard.type(txt); await pg.keyboard.press('Enter'); await settle()
            await tap_sun(); await settle(); await key('#sunH', '9'); await key('#sunM', '30'); await key('#sunD', '5'); await pg.select_option('#sunMo', '4'); await settle(); check('hour, minutes, day and month typed', await ev('[P.sun.min, P.sun.d, P.sun.m]') == [570, 5, 4], await ev('P.sun'))
            await pg.evaluate("() => { const s = document.querySelector('#sunT'); s.value = 840; s.dispatchEvent(new Event('input')); document.querySelector('#sunPop [data-act=sunDay][data-v=\"6\"]').click(); }"); await settle(); check('the time slider and the quick dates', await ev('[P.sun.min, P.sun.d, P.sun.m]') == [840, 21, 6] and await pg.input_value('#sunH') == '14', await ev('P.sun')); check('21 June is marked', await ev("document.querySelector('#sunPop [data-v=\"6\"]').classList.contains('on')"))
            await pg.select_option('#sunP', 'London'); await settle(); check('another place', await ev('[P.sun.place, P.sun.lat]') == ['London', 51.51]); await pg.select_option('#sunP', 'Other'); await settle(); check('a place of your own starts from the last one', await pg.is_visible('#sunLat') and await ev('P.sun.off') == 1, await ev('P.sun')); await key('#sunLat', '24.5'); await key('#sunOff', '4'); check('typed latitude and hours from UTC', await ev('[P.sun.lat, P.sun.off]') == [24.5, 4]); await shot('sn-3-other')
            await key('#northIn', '30'); check('north typed here', await ev('P.north') == 30); check('and its slider follows', await pg.input_value('#northS') == '30'); check('no slider for the date', await pg.locator('#sunPop input[type=range]').count() == 2)
            q = await pg.evaluate("() => { const r = document.querySelector('#northS').getBoundingClientRect(); return [r.x, r.y + r.height / 2, r.width]; }"); at = lambda d: q[0] + 8 + (q[2] - 16) * d / 360; v0 = await vec(); c0 = await ev('VC.grp.rotation.y')
            await pg.mouse.move(at(30), q[1]); await pg.mouse.down(); await pg.mouse.move(at(70), q[1], steps=4); await pg.mouse.move(at(120), q[1], steps=4); await settle(200); n = await ev('P.north'); v1 = await vec(); shown = await pg.input_value('#northIn')
            check('dragged: north follows, with the number, the light and the cube', 112 < n < 128 and shown == str(n) and abs(v1[0] - v0[0]) + abs(v1[2] - v0[2]) > 0.3 and abs(await ev('VC.grp.rotation.y') - c0) > 1, (n, shown, v0, v1)); await shot('sn-7-north'); await pg.mouse.move(at(91.5), q[1]); await settle(100); check('it catches on 90', await ev('P.north') == 90, await ev('P.north')); await pg.mouse.move(q[0] + q[2], q[1]); await pg.mouse.up(); await settle(); check('the far end is north again', await ev('P.north') == 0, await ev('P.north'))
            await ev('saveNow()'); await key('#northIn', '0'); await pg.select_option('#sunP', 'Dubai'); await key('#sunH', '22'); check('at night: no shadows, and it says so', 'below the horizon' in await pg.inner_text('#sunPop') and await ev('!T.ground.visible && T.sun.intensity === 0')); await shot('sn-4-night')
            # 4. Play a day
            await key('#sunH', '15'); await pg.click('#sunPop [data-act=sunPlay]'); await settle(1200); a = await ev('sunPlay && sunPlay.min'); await settle(1200); c = await ev('sunPlay && sunPlay.min'); check('play moves the sun through the day', a and c and c > a + 40, (a, c)); await pg.click('#sunPop [data-act=sunPlay]'); await settle(); check('stopped: back to the time that was set', await ev('!sunPlay && P.sun.min') == 900, await ev('P.sun.min'))
            t = await ev("(() => { const t = performance.now(); for (let i = 0; i < 20; i++) { setSun({ min: 600 + i }); sunLabels(); } return (performance.now() - t) / 20; })()"); print('      one step of the sun:', round(t, 1), 'ms'); check('light enough to drag', t < 8, t)
            # 5. Off, saved views, plan, reload
            await pg.click('#sunPop [data-act=sunOn]'); await settle(); v = await vec(); check('switched off: the light as it was', await ev('T.sun.intensity') == 0.62 and v[0] < 0 and v[2] > 0, v); await pg.click('#sunPop [data-act=sunOn]'); await settle()
            await ev("(() => { setSun({ m: 6, d: 21, min: 480 }); P.views = [{ id: 'v', name: 'Morning', cam: Object.assign({}, T.cam), line: false, sun: Object.assign({}, P.sun) }]; setSun({ min: 1000 }); })()"); await ev("closePops()"); await pg.click('#top [data-k=views]'); await settle(); await pg.click('#viewsPop [data-act=viewGo]'); await settle(); check('a saved view brings its sun back', await ev('P.sun.min') == 480)
            await pg.click('#viewsPop [data-act=lineStyle][data-v="1"]'); await settle(); await ev('closePops()'); await tap_sun(); await settle(); await key('#sunH', '9'); check('setting the sun leaves the line drawing, which has no shadows', await ev('!T.lineStyle')); await ev('closePops()')
            check('nothing of this is an undo step', await ev('H.length') == n0, (n0, await ev('H.length')))
            await ev('exit3D()'); await settle(1800); await shot('sn-5-plan'); await ev('saveNow()'); await settle(800); await start(); check('kept with the project', await ev('P.sun && P.sun.on && P.sun.place') == 'Dubai')
            # 6. Small windows, and dark
            for w, h in ((1010, 846), (834, 1194), (1194, 834)):
                await pg.set_viewport_size({'width': w, 'height': h}); await settle(500); await ev("closePops()"); await tap_sun(); await settle(); r = await ev("(() => { const e = document.querySelector('#sunPop'), r = e.getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom, e.scrollHeight - e.clientHeight]; })()"); check(f'{w} by {h}: the menu fits', r[0] >= 0 and r[1] <= w and r[3] <= h and r[4] <= 1, r)
            await ev("(() => { S.theme = 'dark'; applyTheme(); build3D(); renderTop(); })()"); await settle(500); await shot('sn-6-dark')
            check('no page errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
