"""Diagrams over a 3D view (0.9.47): the view locks, the pens, notes and symbols draw on it, it is kept with its saved view,
fades as the camera leaves and comes back, shows in pictures; and leader lines and symbols on the plan. Pictures: OUT/*.png."""
import asyncio, io, os, subprocess, sys, time
from PIL import Image
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8909); OUT = os.environ.get('OUT') or '/tmp/dg'
MODEL = """(() => { const c = toWorld(W / 2, Hh / 2), m = (i, x, y, w, d, h) => withFloors({ id: i, sheet: P.sheets[0].id, src: i, free: true, pts: [[x, y], [x + w, y], [x + w, y + d], [x, y + d]].map(q => [c[0] + q[0] * PXM, c[1] + q[1] * PXM]), clean: true, fit: true, h }, h);
  P.north = 0; P.blocks = [m('a', -15, -10, 14, 20, 24), m('b', 4, -8, 18, 12, 9)]; renderAreas(); build3D(); need(); return 1; })()"""
CAM = "JSON.stringify([T.cam.th, T.cam.ph, T.cam.d, T.cam.tx, T.cam.ty, T.cam.tz, T.cam.axo, T.cam.two, T.cam.elev])"
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src; page = 'dg.html'
    open(os.path.join(SITE, page), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:400]), flush=True); ok or fails.append(name)
    near = lambda a, b, t: abs(a - b) <= t
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1106, 'height': 846}, has_touch=True); pg = await ctx.new_page(); pg.set_default_timeout(6000); errs = []; pg.on('pageerror', lambda e: errs.append(e.stack[:300]))
            ev = lambda s: pg.evaluate('s => __in(s)', s); settle = lambda ms=250: pg.wait_for_timeout(ms); shot = lambda n: pg.screenshot(path=f'{OUT}/{n}.png')
            async def start(): await pg.goto(f'http://localhost:{PORT}/{page}'); await pg.wait_for_timeout(1500)
            async def draw(*q, kind='pen', ids=1, el='#stage'):   # one stroke; with ids 2, two fingers side by side
                await pg.evaluate("""async ([q, kind, ids, el]) => { const e = document.querySelector(el), go = (t, x, y, i) => e.dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerId: 40 + i, pointerType: kind, isPrimary: !i, button: 0, buttons: t === 'pointerup' ? 0 : 1, pressure: t === 'pointerup' ? 0 : .5, clientX: x + i * 60, clientY: y }));
                  const all = f => { for (let i = 0; i < ids; i++) f(i); }; all(i => go('pointerdown', q[0][0], q[0][1], i));
                  for (let k = 1; k < q.length; k++) for (let j = 1; j <= 8; j++) all(i => go('pointermove', q[k - 1][0] + (q[k][0] - q[k - 1][0]) * j / 8, q[k - 1][1] + (q[k][1] - q[k - 1][1]) * j / 8, i));
                  all(i => go('pointerup', q[q.length - 1][0], q[q.length - 1][1], i)); }""", [list(q), kind, ids, el]); await settle(150)
            async def words(t): await pg.wait_for_selector('#noteIn'); await pg.fill('#noteIn', t); await pg.click('[data-dlg=ok]'); await settle(150)
            async def pix(x, y): return Image.open(io.BytesIO(await pg.screenshot())).convert('RGB').getpixel((int(x), int(y)))
            red = lambda c: c[0] > c[1] + 60 and c[0] > c[2] + 60
            strokes = lambda: ev('dg.sh.strokes.length'); alpha = lambda: ev('diaNow ? diaNow.a : 0')
            open_ = lambda: pg.click('#vcube [data-act=dia]'); done = lambda: pg.click('[data-act=diaDone]')
            async def cam(s): await ev(f'({s}, render3D(), 1)'); await settle(300)
            await start(); await ev("(takeNote('symbol'), renderRail(), 1)"); await pg.click('[data-act=noteBtn]'); await settle(); await shot('0-plan-notes'); await ev('closePops()'); await ev("(tool = 'fineliner', renderRail(), 1)"); await ev(MODEL); check('in plan the button is not there', not await pg.is_visible('[data-act=dia]')); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1300); await cam('T.cam.d = 110')
            # 1. The view locks
            c0 = await ev(CAM); model = await ev('JSON.stringify([P.blocks, P.sheets])'); await ev("(H.push({ mark: 1 }), renderTL(), 1)"); await pg.click('#vcube [data-act=dia]'); await settle(500)
            check('the bar shows, and the rest makes way', await pg.is_visible('#diaBar') and await pg.is_visible('#rail') and not any([await pg.is_visible(q) for q in ('#top', '#tr', '#vcube', '#sheets', '#areas')])); await shot('0-open')
            await draw([400, 300], [600, 420], kind='touch'); await draw([400, 500], [400, 300], kind='touch', ids=2); await pg.mouse.move(500, 400); await pg.mouse.wheel(0, 200); await settle(300)
            check('fingers and the wheel leave the view where it is', await ev(CAM) == c0 and await ev('V.z') == 1 and await ev('!v3d && !!dg')); check('and it says why', 'locked' in await pg.inner_text('#toast'))
            # 2. Drawing on it
            await ev("(tool = 'fineliner', setPen('fineliner', { c: '#C8372D', s: 2, pr: false }), 1)"); await draw([250, 620], [450, 620]); check('a pen line', await strokes() == 1 and red(await pix(350, 620)), await pix(350, 620))
            await ev("(tool = 'marker', setPen('marker', { c: '#5F8FCB' }), 1)"); await draw([250, 680], [450, 680]); await ev("(tool = 'tone', 1)"); await draw([500, 700], [700, 700]); check('marker and watercolour', await strokes() == 3)
            check('notes hold no dimension here', await ev("noteTools().join()") == 'text,arrow,symbol' and await ev('lastNote') != 'dimension')
            await ev("takeNote('text')"); await draw([600, 300], [760, 200]); await words('Podium'); s = await ev('dg.sh.strokes[3]'); f = await ev('leaderOf(dg.sh.strokes[3])')
            check('a note with its leader line, to the right', s['txt'] == 'Podium' and len(s['p']) == 5 and near(s['p'][4][0], 600 - 553, 1) and near(s['p'][0][0], 760 - 553, 1) and f[0][0] < s['p'][0][0], (s, f))
            await draw([500, 300], [380, 180]); await words('Tower,\nset back'); s = await ev('dg.sh.strokes[4]'); check('and to the left: it ends at the line', near(s['p'][1][0], 380 - 553, 1) and s['p'][0][0] < s['p'][1][0] - 30 and (await ev('leaderOf(dg.sh.strokes[4])'))[0][0] > s['p'][1][0], s)
            await draw([370, 181]); await pg.wait_for_selector('#noteIn'); check('a tap on it changes the words', await pg.input_value('#noteIn') == 'Tower,\nset back'); await words('A much longer label'); s2 = await ev('dg.sh.strokes[4]'); check('still ending at its line', near(s2['p'][1][0], s['p'][1][0], 0.5) and s2['p'][4] == s['p'][4], s2)
            await draw([200, 260]); await words('Plain'); check('a tap: text alone', len((await ev('dg.sh.strokes[5]'))['p']) == 4)
            await ev("(takeNote('symbol'), 1)"); await pg.click('[data-act=noteBtn]'); await settle(); check('five symbols to pick from', await pg.locator('#rp .syms button').count() == 5); await shot('1-symbols')
            await pg.click('#rp [data-v=north]'); await draw([820, 160]); th = await ev('T.cam.th'); s = await ev('dg.sh.strokes[6]'); up = [s['p'][0][0] - s['p'][3][0], s['p'][0][1] - s['p'][3][1]]
            q = await ev("[0, 5].map(l => project3(new T.THREE.Vector3(T.cam.tx, T.cam.ty, T.cam.tz - l)))"); d = [q[1][0] - q[0][0], q[1][1] - q[0][1]]; L = lambda v: (v[0] ** 2 + v[1] ** 2) ** .5
            check('the north point turns to north as the view shows it', s['sym'] == 'north' and (up[0] * d[0] + up[1] * d[1]) / L(up) / L(d) > 0.9999, (up, d, th))
            for k, a, t in (('sun', [900, 120], None), ('wind', [180, 420], [250, 420]), ('entrance', [640, 640], [640, 560]), ('cone', [300, 760], [400, 760])):
                await ev(f"setPen('symbol', {{ k: '{k}' }})"); await draw(a, *([t] if t else []))
            s = await ev('dg.sh.strokes'); w = s[8]['p']; check('wind drawn to the right blows right', w[0][0] - w[3][0] > 50 and abs(w[0][1] - w[3][1]) < 0.01, w); k = s[10]['p']; m = [(k[2][0] + k[3][0]) / 2 + 553, (k[2][1] + k[3][1]) / 2 + 423]; check("the cone's eye is where the line began", near(m[0], 300 - 56.7 * .11, 1) and near(m[1], 760, 1), m); await shot('2-drawn')
            # 3. Changing it: undo, rub out, pick, move, resize
            n = await strokes(); await draw([500, 400], kind='touch', ids=2); check('two fingers undo', await strokes() == n - 1); await ev('redo()'); check('redo', await strokes() == n)
            await ev("(tool = 'eraser', setPen('eraser', { pr: false }), 1)"); await draw([680, 250]); check('a touch on a leader line rubs out the note', await strokes() == n - 1 and not await ev("dg.sh.strokes.some(s => s.txt === 'Podium')")); await ev('undo()')
            await ev("(tool = 'cutter', renderRail(), 1)"); await draw([900, 120]); check('a tap picks the sun', await ev("sel && selStrokes()[0].sym") == 'sun'); await settle(); t = await pg.inner_text('#selbar'); check('nothing in metres in its bar', 'm²' not in t, t); await pg.click('#rail [data-v=size]'); await settle(); check('its size has its name', 'Symbol size' in await pg.inner_text('#rp')); await ev('(selSize(40), selCommit(), 1)')
            s = await ev("dg.sh.strokes.find(s => s.sym === 'sun')"); check('40 mm across, about the same middle', near(s['p'][1][0] - s['p'][0][0], 113.4, 0.1) and near((s['p'][0][0] + s['p'][2][0]) / 2, 900 - 553, 0.5), s); await ev("(closePops(), 1)")
            check('no height to set', not await pg.is_visible('#gizLev')); await draw([870, 150], [870, 250]); await ev('clearSel()'); s = await ev("dg.sh.strokes.find(s => s.sym === 'sun')"); check('and it moves', near((s['p'][0][1] + s['p'][2][1]) / 2, 220 - 423, 3), s['p'])
            await draw([370, 181]); await ev("(document.querySelector('[data-act=selMore]').click(), 1)"); await settle(); t = await pg.inner_text('#selPop'); check('no layers to move to', 'layer' not in t and 'Scale' in t, t); await shot('3-picked'); await ev('clearSel()')
            s = await ev("(() => { const t = dg.sh.strokes.find(s => s.t === 'text' && s.p[4]), m = mapStroke(t, { a: -1, b: 0, c: 0, d: 1, e: 0, f: 0 }); return [t.p, m.p]; })()"); check('mirrored, a note reads on and its line follows', s[1][0][0] < s[1][1][0] and near(s[1][4][0], -s[0][4][0], 0.1), s)
            await ev("(S.mode = 'precise', S.shape = 'rect', tool = 'shape', renderRail(), 1)"); await draw([700, 480], [800, 540]); check('an exact shape, with no size in metres', await ev("!!dg.sh.strokes[dg.sh.strokes.length - 1].g") and not await pg.is_visible('#shapeChip')); await ev("(S.mode = 'sketch', tool = 'fineliner', renderRail(), 1)")
            # 4. Kept while it is drawn, the project untouched
            n = await strokes(); await ev('saveNow()'); await settle(400); r = await ev("getOne('projects', dg.real.id).then(p => [p.sheets.length, p.blocks.length, p.views.length, p.views[0].dg.strokes.length, p.grid.style])"); check('saved with the project while it is open', r == [1, 2, 1, n, 'dots'], r)
            for th in ('dark', 'light'): await pg.emulate_media(color_scheme=th); await settle(500); th == 'dark' and await shot('4-dark'); c = await pix(1090, 500); check(f'{th}: the model changes with it', (sum(c) < 200) == (th == 'dark'), c)
            await pg.emulate_media(color_scheme='dark'); await settle(400); await done(); await settle(500); await shot('4b-dark'); open(OUT + '/4c-export.png', 'wb').write(__import__('base64').b64decode((await ev("view3DCanvas().toDataURL()")).split(',')[1])); await pg.emulate_media(color_scheme='light'); await settle(400); check('done: back in 3D, same view, same model', await ev('v3d && !dg') and await ev(CAM) == c0 and await ev('JSON.stringify([P.blocks, P.sheets])') == model and await pg.is_visible('#top')); await shot('5-done')
            r = await ev("[P.views.length, P.views[0].name, P.views[0].dg.strokes.length, (P.views[0].thumb || '').length > 500, H.length]"); check('a view is kept with it, one step to undo', r == [1, 'Diagram 1', n, True, 2], r); check('it shows in place', await alpha() == 1 and red(await pix(350, 620)), await pix(350, 620))
            # 5. Fading and coming back
            await cam('T.cam.th += 0.08'); a = await alpha(); check('turning a little fades it', 0 < a < 0.95, a); await cam('T.cam.th += 0.5'); check('more, and it goes', await alpha() == 0 and not await pg.is_visible('#diaCv')); await cam('T.cam.th -= 0.58'); check('and comes back', await alpha() == 1)
            for s, u in (('T.cam.d *= 1.4', 'T.cam.d /= 1.4'), ('T.cam.tx += 20', 'T.cam.tx -= 20'), ('T.cam.axo = true', 'T.cam.axo = false'), ('setLens(70)', 'setLens(33)')): await cam(s); a = await alpha(); await cam(u); check('gone after ' + s, a < 0.35 and await alpha() == 1, (a, await alpha()))
            await cam('T.cam.th += 1'); await pg.click('#vcube [data-v=views]'); await settle(); await shot('6-views'); await pg.click('[data-act=viewGo]'); await settle(500); check('the saved view brings it back', await alpha() == 1); await ev('closePops()')
            # 6. In pictures
            r = await ev("(() => { const c = view3DCanvas(), k = c.height / innerHeight, d = c.getContext('2d').getImageData(350 * k, 620 * k, 1, 1).data; return [c !== T.c, ...d]; })()"); check('exported pictures have it', r[0] and red(r[1:4]) and r[4] == 255, r)
            # 7. Opened again, it is the same one; changes are one step
            await open_(); await settle(300); check('the same diagram opens', await strokes() == n and 'Diagram 1' in await pg.inner_text('#diaBar')); await draw([250, 580], [450, 580]); await done(); await settle(400); check('one more line, still one view', await ev('[P.views.length, P.views[0].dg.strokes.length].join()') == f'1,{n + 1}')
            await ev('undo()'); await settle(); check('undo in 3D takes the line back', await ev('P.views[0].dg.strokes.length') == n); await ev('redo()'); check('redo', await ev('P.views[0].dg.strokes.length') == n + 1)
            await open_(); await settle(300); await pg.click('[data-act=diaClear]'); check('rubbed out whole', await strokes() == 0); await ev('undo()'); check('and back', await strokes() == n + 1); await done(); await settle(300)
            # 8. Nothing drawn leaves nothing behind; a view saved by name takes the diagram
            await cam('T.cam.th += 1.2'); h = await ev('H.length'); await open_(); await settle(300); check('elsewhere, a new one', await strokes() == 0 and 'Diagram 2' in await pg.inner_text('#diaBar')); await done(); await settle(300); check('left empty: no view, no step', await ev('[P.views.length, H.length].join()') == f'1,{h}')
            await ev("(P.views = P.views.concat([viewHere('Corner', null)]), renderCam(true), 1)"); await cam('T.cam.th += 0.0005'); await open_(); await settle(300); check('at a saved view, it goes with that one', 'Corner' in await pg.inner_text('#diaBar')); await draw([250, 620], [450, 620]); await done(); await settle(300); check('two views, two diagrams', await ev("P.views.map(x => x.name + (x.dg ? x.dg.strokes.length : 0)).join()") == f'Diagram 1{n + 1},Corner1')
            await open_(); await settle(300); await pg.click('[data-act=diaClear]'); await done(); await settle(300); check('emptied, the named view stays', await ev("P.views[1].name === 'Corner' && !P.views[1].dg && !diaNow")); await ev('undo()'); await settle(); check('undo brings its diagram back', await ev('P.views[1].dg.strokes.length') == 1 and await alpha() == 1)
            await pg.click('#vcube [data-v=views]'); await settle(); await pg.locator('[data-act=viewDel]').first.click(); await settle(); check('a view removed', await ev('P.views.length') == 1); await ev('undo()'); check('undo brings it back, in its place', await ev("P.views.map(x => x.name).join()") == 'Diagram 1,Corner'); await ev('closePops()')
            # 9. Other views and windows
            for nm, s in (('two', "T.cam.two = true, T.cam.ph = 1.35"), ('axo', "T.cam.two = false, T.cam.axo = true, T.cam.ph = 0.9"), ('elev', "T.cam.axo = false, T.cam.elev = 'E'")):
                await cam(s); await open_(); await settle(300); await draw([300, 200], [700, 200]); await done(); await settle(300); a = await alpha(); await pg.set_viewport_size({'width': 846, 'height': 1106}); await settle(500); r = await ev("(() => { const g = $('#diaCv').getContext('2d'), d = g.getImageData(0, 0, W * DPR, Hh * DPR).data; let y = -1; for (let j = 0; j < Hh; j++) if (d[(Math.round(j * DPR) * Math.round(W * DPR) + Math.round(W / 2 * DPR)) * 4 + 3] > 100) { y = j; break; } return y; })()")
                check(nm + ': shown, and it keeps to the model in another window', a == 1 and await alpha() == 1 and near(r, 1106 / 846 * 200, 4), (a, await alpha(), r)); await pg.set_viewport_size({'width': 1106, 'height': 846}); await settle(500)
            await cam("T.cam.elev = null, T.cam.th = 0.7, T.cam.ph = 0.8"); await open_(); await settle(300)
            for w, h in ((694, 834), (834, 1112), (1366, 1024)):
                await pg.set_viewport_size({'width': w, 'height': h}); await settle(400); r = await pg.evaluate("() => { const b = document.querySelector('#diaBar').getBoundingClientRect(), t = document.querySelector('#tl').getBoundingClientRect(); return [t.right + 4 <= b.left, b.right <= innerWidth]; }"); z = await ev('[V.z * dg.h, V.x, V.y]'); check(f'{w} wide: the bar fits, the drawing keeps its place', all(r) and near(z[0], h, 0.5) and z[1] == w / 2, (r, z))
            await pg.set_viewport_size({'width': 1106, 'height': 846}); await settle(400); await draw([300, 200], [700, 200])
            # 10. Leaving some other way
            v = await ev('P.id'); await pg.click('[data-act=library]'); await settle(600); check('to the projects: it is finished and kept', await ev('!dg && P.views.length') == 6 and await pg.is_visible('#library'), await ev('P.views.length')); await ev('closeModals()')
            await open_(); await settle(300); await draw([300, 260], [700, 260]); await ev("(load(blank('Other')), 1)"); await settle(400); check('another project opens clean', await ev("P.name === 'Other' && !dg && !(P.views || []).length && !document.body.classList.contains('dia')")); await settle(500)
            r = await ev(f"getOne('projects', '{v}').then(p => p.views.map(x => x.dg ? x.dg.strokes.length : 0))"); check('and the first kept its last line', r[-1] == 2, r)
            await start(); await ev(f"getOne('projects', '{v}').then(p => (load(p), 1))"); await settle(900); await (pg.click('[data-act=plan]') if not await ev('v3d') else settle()); await settle(1300); await pg.click('#vcube [data-v=views]'); await settle(); await pg.locator('[data-act=viewGo]').first.click(); await settle(600); check('all there after a reload', await alpha() == 1 and await ev('diaNow.d.strokes.length') == n + 1); await ev('closePops()'); await shot('7-again')
            await pg.click('[data-act=plan]'); await settle(1300); check('in plan it is out of the way', not await pg.is_visible('#diaCv') and await ev('!v3d')); 
            # 11. Notes with leader lines and symbols on the plan
            await ev("(P.north = 90, takeNote('symbol'), setPen('symbol', { k: 'north' }), 1)"); await draw([300, 650]); s = await ev('activeSheet().strokes.slice(-1)[0]'); check('on the plan a north point follows north', s['sym'] == 'north' and s['p'][0][0] - s['p'][3][0] > 50 and near(s['p'][0][1], s['p'][3][1], 0.01), s)
            await ev("takeNote('text')"); await draw([500, 650], [600, 600]); await words('Gate'); check('and a note its line', len((await ev('activeSheet().strokes.slice(-1)[0]'))['p']) == 5); check('dimensions are there on the plan', await ev("noteTools().includes('dimension')")); await shot('8-plan')
            check('no errors on the page', not errs, errs[:3]); await b.close()
    finally: srv.kill(); os.remove(os.path.join(SITE, page))
    print('\n' + ('all passed' if not fails else str(len(fails)) + ' FAILED: ' + '; '.join(fails))); sys.exit(1 if fails else 0)
asyncio.run(main())
