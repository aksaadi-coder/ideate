"""Repeating a shape on a face (0.9.42), driven through the screen: windows in a row and in a grid, columns in a ring, before and
after they are pushed or pulled; openings made earlier are picked again. Pictures: OUT (default /tmp/cv)/*.png."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8896); OUT = os.environ.get('OUT') or '/tmp/cv'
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
PART = sys.argv[1] if len(sys.argv) > 1 else ''   # 'a' the first half, 'b' the second, nothing for both
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src
    open(os.path.join(SITE, 'fr.html'), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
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
                await pg.goto(f'http://localhost:{PORT}/fr.html'); await pg.wait_for_timeout(1500); await ev('ensureManifold().then(() => 1)'); await ev('(() => {' + HELP + '})()')
            await start(); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1600)
            pen = lambda a, c: ev(f"__drag('pen', __at({a}), __at({c}))"); tap = lambda a, k='pen': ev(f"__tap('{k}', __at({a}))"); vol = lambda: ev('__v()'); act = lambda a, v=None: pg.click(f'#hp [data-act={a}]' + (f'[data-v={v}]' if v else ''))
            async def typed(d): await pg.evaluate(f"() => {{ const i = document.querySelector('#fpIn'); i.value = '{d}'; i.dispatchEvent(new Event('change')); }}"); await settle()
            V = 96 * 13.5
            async def fresh(l="[__mk('1', 0, 0, 12, 8, 3)]"): await ev(f"(() => {{ __set({l}); __cam(); }})()"); await settle()
            async def face(at): await tap(at, 'touch'); await settle(500); await tap(at, 'touch'); await settle(500)
            bar = lambda k: pg.click(f'#tfBar [data-tf={k}]')
            async def key(sel, txt):
                await pg.click(sel); await settle(250); await pg.keyboard.type(txt); await pg.keyboard.press('Enter'); await settle()
            loops = lambda: ev("faceEd.regions[faceEd.sel].length"); mids = lambda: ev("faceEd.regions[faceEd.sel].map(l => [0, 1].map(i => Math.round((Math.min(...l.map(q => q[i])) + Math.max(...l.map(q => q[i]))) * 50) / 100)).sort((a, b) => a[1] - b[1] || a[0] - b[0])")
            win = '1, 8, 1'; win2 = '2.5, 8, 3'
            async def window(): await fresh(); await face('6, 8, 6.7'); await act('fTool', 'rect'); await pen(win, win2); await settle()
            if PART != 'b':
                # 1. A window drawn on the wall, repeated in a row and then on every floor, before it is pushed in
                await window(); check('Repeat is offered for a drawn shape', await pg.locator('#hp [data-act=fRepeat]').count() == 1); await act('fRepeat'); await settle(); await shot('fr-1-row')
                check('three in a row to begin with, spaced along the wall', await loops() == 3 and len({m[1] for m in await mids()}) == 1, await mids()); check('the face menu, its arrow and the sizes step aside', await ev("!document.querySelector('#hp').classList.contains('open') && !T.gGizmo.visible && ['w', 'h'].every(k => document.querySelector('#fs-' + k).style.display === 'none')"))
                await key('#tfBar [data-tf=n]', '4'); await key('#tfBar [data-tf=v]', '2.8'); m = await mids(); check('4 typed, 2.8 m apart', [round(x[0] - m[0][0], 2) for x in m] == [0, 2.8, 5.6, 8.4], m)
                await bar('grid'); await settle(); m = await mids(); check('in a grid: a row for each of the three floors, a floor apart', len(m) == 12 and sorted({round(x[1] - m[0][1], 2) for x in m}) == [0, 4.5, 9], m); await shot('fr-2-grid')
                await bar('apply'); await settle(); check('the tick keeps them and the menu comes back', await loops() == 12 and await ev("!tf && document.querySelector('#hp').classList.contains('open')"))
                await typed(-0.4); v = await vol(); check('typed once, all 12 are pushed in', near(v, [V - 12 * 3 * 0.4], 0.02), v); await shot('fr-3-windows'); check('as one push', await ev("blocks()[0].ops.length") == 1)
                await pg.click('#fs-w input'); await settle(250); await pg.keyboard.type('2'); await pg.keyboard.press('Enter'); await settle(); v = await vol(); check('a new width goes to every one', near(v, [V - 12 * 4 * 0.4], 0.02), v)
                await ev('undo()'); await settle(); check('undone: all as before', near(await vol(), [V - 14.4], 0.02) and await loops() == 12, await vol()); await ev('undo()'); await settle(); check('undone again: the push', near(await vol(), [V], 0.02) and await loops() == 12); await ev('undo()'); await settle(); check('and again: back to one window', await loops() == 1); await act('fDone')
                # 2. An opening made earlier is picked again and repeated
                await window(); await typed(-0.4); await act('fDone'); await settle(); await ev("(() => { blkSel = null; refreshPill(); build3D(); })()"); await face('6, 8, 6.7'); await tap('1.6, 8, 1.8', 'touch'); await settle(500)
                r = await ev("[faceEd.d, faceEd.regions[faceEd.sel].band === undefined, document.querySelector('#fs-w input').value]"); check('a finished window is picked again, with its depth and sizes', r == [-0.4, True, '1.5'], r); await shot('fr-4-again')
                await act('fRepeat'); await settle(); await bar('grid'); await settle(); await key('#tfBar [data-tf=n]', '5'); v = await vol(); n = await loops(); check('the cuts show while they are set out', near(v, [V - n * 1.2], 0.02) and n > 6, (v, n))
                await bar('cancel'); await settle(); check('the cross puts one window back', near(await vol(), [V - 1.2], 0.02) and await loops() == 1 and await ev('H.length') == 1, await vol())
                await act('fRepeat'); await settle(); await key('#tfBar [data-tf=n]', '9'); await key('#tfBar [data-tf=v]', '2'); n = await loops(); await bar('apply'); await settle(150); t = await ev("document.querySelector('#toast') ? document.querySelector('#toast').textContent : ''"); check('copies past the end of the wall are left out, and it says so', n == 5 and '4 copies' in t, (n, t)); await settle()
                check('the ones that fit are cut', near(await vol(), [V - 5 * 1.2], 0.02), await vol()); await shot('fr-5-fit'); await ev('undo()'); await settle(); check('one undo takes the row back', near(await vol(), [V - 1.2], 0.02) and await loops() == 1, await vol()); await ev('redo()'); await settle(); check('and redo brings it', near(await vol(), [V - 6], 0.02) and await loops() == 5, await vol())
                await act('fRepeat'); await settle(); check('opened again, it has what was set', await ev("[tf.mode, tf.n, Math.abs(tf.v[0]) / PXM]") == ['row', 9, 2]); await bar('cancel'); await act('fDone'); await settle()
                await ev('saveNow()'); await settle(800); await start(); await ev('enter3D()'); await settle(1500); await ev('(() => { blkSel = null; __cam(); build3D(); })()'); await settle(); check('there after a reload', near(await vol(), [V - 6], 0.02), await vol()); await face('6, 8, 6.7'); await tap('1.6, 8, 1.8', 'touch'); await settle(500); check('and still picked as one', await loops() == 5 and await ev('faceEd.d') == -0.4)
                await typed(0); check('depth 0 closes them all up', near(await vol(), [V], 0.02), await vol()); await act('fDone')
            if PART != 'a':
                # 3. The dot, by hand
                await window(); await act('fRepeat'); await settle(); q = await ev("(() => { const r = document.querySelector('.tfDot').getBoundingClientRect(), a = __at(1.75, 8, 2), b = __at(3.75, 8, 2); return [r.x + 22, r.y + 22, b[0], b[1]]; })()"); r = await ev("(() => { const b = __at(1.75 + Math.abs(tf.v[0]) / PXM, 8, 2); return [b[0], b[1]]; })()"); check('the dot is on the next window', abs(q[0] - r[0]) + abs(q[1] - r[1]) < 3, (q, r))
                await pg.mouse.move(q[0], q[1]); await pg.mouse.down(); await pg.mouse.move((q[0] + q[2]) / 2, (q[1] + q[3]) / 2); await pg.mouse.move(q[2], q[3]); await pg.mouse.up(); await settle(); r = await ev("Math.abs(tf.v[0]) / PXM"); check('dragged to 2 m', abs(r - 2) < 0.11, r)
                th = await ev('T.cam.th'); await ev("__drag('touch', __at(8, 8, 9), (q => [q[0] + 90, q[1]])(__at(8, 8, 9)))"); await settle(); check('a finger beside the dot turns the model', abs(await ev('T.cam.th') - th) > 0.2 and await ev('!!tf'))
                await ev('undo()'); await settle(); check('undo puts the tool down', await ev('!tf') and await loops() == 1)
                await act('fRepeat'); await settle(); await ev('exit3D()'); await settle(1500); check('and so does going back to plan', await ev("!tf && !faceEd && document.querySelector('#tfBar').style.display === 'none' && !document.querySelector('.tfDot')")); await ev('enter3D()'); await settle(1500)
                # 4. Columns: circles pulled up around the middle of a roof
                await fresh("[__mk('1', 0, 0, 12, 12, 1)]"); await ev('__cam({ ph: 0.6, d: 40, ty: 3 })'); await face('6, 6, 4.5'); await act('fTool', 'circle'); await pen('6, 2, 4.5', '6.5, 2, 4.5'); await settle(); await act('fRepeat'); await settle(); await bar('ring'); await settle(); await key('#tfBar .pill[data-tf=ring]', '8')
                r = await ev("[tf.c[0] / PXM - tf.c0[0] / PXM, tf.c[1] / PXM - tf.c0[1] / PXM]"); check('around the middle of the roof', abs(r[0]) < 0.01 and abs(abs(r[1]) - 4) < 0.01, r); await shot('fr-6-ring'); await bar('apply'); await settle(); await typed(3); v = await vol(); a = 3.13655 * (await ev('faceEd.regions[faceEd.sel].shape.r')) ** 2; check('8 columns, 3 m high', near(v, [648 + 8 * a * 3], 0.02), v); await shot('fr-7-columns'); await act('fDone')
                # 5. Nothing where it makes no sense
                await fresh(); await face('6, 8, 6.7'); check('not offered for a floor of the wall', await pg.locator('#hp [data-act=fRepeat]').count() == 0)
                # 6. Ak's window size
                await pg.set_viewport_size({'width': 1010, 'height': 846}); await window(); await act('fRepeat'); await settle(); await bar('grid'); await settle(); await shot('fr-8-small'); r = await ev("(() => { const r = document.querySelector('#tfBar').getBoundingClientRect(), a = [...document.querySelectorAll('#areas, #cam, .panel')].filter(e => e.id !== 'tfBar' && e.offsetWidth).map(e => [e.id, e.getBoundingClientRect()]).filter(([i, q]) => q.x < r.right - 1 && q.right > r.x + 1 && q.y < r.bottom - 1 && q.bottom > r.y + 1).map(k => k[0]); return [r.x >= 0 && r.right <= innerWidth, a]; })()"); check('the bar fits and covers nothing', r[0] and not r[1], r); await bar('cancel')
                # 7. A large front
                r = await ev("(() => { __set([__mk('1', 0, 0, 60, 12, 20)]); const b = blocks()[0], ax = faceAxes([0, 1, 0]); const poly = []; for (let i = 0; i < 20; i++) for (let j = 0; j < 20; j++) { const x = -58 + i * 2.9, y = 1 + j * 4.5; poly.push([[x, y], [x + 1.5, y], [x + 1.5, y + 2], [x, y + 2]]); } const k = Object.assign({}, b, { ops: [{ id: 'w', U: ax.U, V: ax.V, N: ax.N, o: [0, 12, 0], top: false, poly, d: -0.4, h0: b.h }] }); P.blocks = [k]; const t = performance.now(); const v = solidOf(k).volume(), t1 = performance.now(); build3D(); return [Math.round(60 * 12 * 90 - v), Math.round(t1 - t), Math.round(performance.now() - t1)]; })()"); print('      400 windows: worked out in', r[1], 'ms, drawn in', r[2], 'ms'); check('400 windows', r[0] == 480, r); check('quick enough', r[1] + r[2] < 1500, r)
            check('no page errors', not errs, errs); await b.close()
    finally: srv.terminate()
    print(f"\n{'all passed' if not fails else str(len(fails)) + ' failed'}"); return 1 if fails else 0
if __name__ == '__main__': sys.exit(asyncio.run(main()))
