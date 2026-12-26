"""Site plan (0.9.45): an image and a PDF page brought in, their scale set by a known length or the sheet's own scale, moving
and turning, keeping, undo, project files. Pictures: OUT (default /tmp/cv)/*.png."""
import asyncio, io, os, subprocess, sys, time
from PIL import Image, ImageDraw
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8907); OUT = os.environ.get('OUT') or '/tmp/cv'
def plan_png(path):   # 1200 x 800, two red marks 600 apart, a black outline, the top left corner blue
    im = Image.new('RGB', (1200, 800), 'white'); d = ImageDraw.Draw(im); d.rectangle([100, 100, 1100, 700], outline='black', width=6); d.rectangle([500, 300, 900, 600], outline='black', width=4); d.rectangle([0, 0, 90, 90], fill='#2040E0')
    for x in (300, 900): d.ellipse([x - 7, 393, x + 7, 407], fill='#E02020')
    d.line([300, 400, 900, 400], fill='#E02020', width=2); im.save(path)
def plan_pdf(path):   # two pages: A4 upright, then A1 on its side with a 100 mm square
    from reportlab.pdfgen import canvas; from reportlab.lib.units import mm
    c = canvas.Canvas(path, pagesize=(210 * mm, 297 * mm)); c.setFont('Helvetica', 40); c.drawString(60, 400, 'Cover'); c.showPage(); c.setPageSize((841 * mm, 594 * mm)); c.setLineWidth(3); c.rect(100 * mm, 100 * mm, 100 * mm, 100 * mm); c.setFont('Helvetica', 60); c.drawString(300 * mm, 300 * mm, 'Site plan 1:200'); c.save()
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert mk in src; page = 'st.html'
    open(os.path.join(SITE, page), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1)); plan_png(OUT + '/site.png'); plan_pdf(OUT + '/site.pdf')
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    near = lambda a, b, t: abs(a - b) <= t
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1204, 'height': 1000}, has_touch=True, accept_downloads=True); pg = await ctx.new_page(); pg.set_default_timeout(6000); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            ev = lambda s: pg.evaluate('s => __in(s)', s); settle = lambda ms=350: pg.wait_for_timeout(ms); shot = lambda n: pg.screenshot(path=f'{OUT}/{n}.png'); site = lambda i=0: ev(f'P.site[{i}]')
            async def start():
                await pg.goto(f'http://localhost:{PORT}/{page}'); await pg.wait_for_timeout(1500)
            async def until(s, n=60):
                for _ in range(n):
                    if await ev(s): return True
                    await settle(150)
                return False
            async def drag(a, c, kind='touch', n=6):
                await pg.evaluate("""([a, c, kind, n]) => { const go = (t, x, y) => { const el = document.querySelector('#siteOv'); el.dispatchEvent(new PointerEvent(t, { bubbles: true, cancelable: true, pointerId: 31, pointerType: kind, isPrimary: true, button: t === 'pointermove' ? -1 : 0, buttons: 1, clientX: x, clientY: y })); };
                  go('pointerdown', a[0], a[1]); for (let i = 1; i <= n; i++) go('pointermove', a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n); if (window.__stay) return; go('pointerup', c[0], c[1]); }""", [a, c, kind, n]); await settle(150)
            async def typed(q, v): await pg.evaluate("([q, v]) => { const i = document.querySelector(q); i.value = v; i.dispatchEvent(new Event('input', { bubbles: true })); i.dispatchEvent(new Event('change', { bubbles: true })); }", [q, str(v)]); await settle(250)
            scr = lambda u, i=0: ev(f'onScr(sitePt(P.site[{i}], {u}))')
            async def pixel(x, y): im = Image.open(io.BytesIO(await pg.screenshot())).convert('RGB'); return im.getpixel((int(x), int(y)))
            menu = lambda: pg.click('#top [data-k=site]')
            await start(); check('the scene under the plan is as sharp as the screen', await ev('T.c.width') >= 1204, await ev('T.c.width'))
            # 1. An image, its scale by a known length
            await menu(); await settle(); check('the map button opens its menu', await pg.is_visible('#sitePop [data-act=siteFile]')); await shot('st-0-menu')
            await pg.set_input_files('#siteIn', OUT + '/site.png'); check('the image comes in, ready for its scale', await until("!!st && st.mode === 'scale'")); await settle(); check('the top bar makes way', not await pg.is_visible('#top') and await pg.is_visible('#stLen')); check('no PDF scale for an image', not await pg.locator('#stOne').count())
            m1, m2 = [0.25, 0.5], [0.75, 0.5]; await ev("(st.a = [0.1, 0.2], st.b = [0.9, 0.8], placeSiteTool())"); A, B = await scr([0.1, 0.2]), await scr([0.9, 0.8]); t1, t2 = await scr(m1), await scr(m2)
            await drag([A[0] + 6, A[1] + 5], [t1[0] + 6, t1[1] + 5]); await pg.evaluate('window.__stay = 1'); await drag(B, t2); await shot('st-1-ends'); check('a magnifier shows while an end is dragged', await pg.is_visible('#loupe')); await pg.evaluate("() => { delete window.__stay; document.querySelector('#siteOv').dispatchEvent(new PointerEvent('pointerup', { bubbles: true, pointerId: 31, pointerType: 'touch' })); }"); await settle()
            ab = await ev('[st.a, st.b]'); check('the ends land where they are dropped', all(near(x, y, 0.004) for q, r in zip(ab, (m1, m2)) for x, y in zip(q, r)), ab); check('and the magnifier goes', not await pg.is_visible('#loupe'))
            await ev('(st.a = [0.25, 0.5], st.b = [0.75, 0.5], placeSiteTool())'); s0 = await scr([0, 0]); await typed('#stLen', 45); s = await site(); s1 = await scr([0, 0]); check('600 of 1200 across is 45 m, so 90 m wide', near(s['w'] / 24, 90, 0.001) and s['set'], s['w'] / 24); check('the picture stays put on the screen', near(s0[0], s1[0], 0.5) and near(s0[1], s1[1], 0.5), (s0, s1)); check('the box shows the length', await pg.input_value('#stLen') == '45')
            await typed('#stLen', '0'); check('nothing by nought', near((await site())['w'] / 24, 90, 0.001)); await shot('st-2-scaled')
            q = await scr([0.02, 0.02]); c = await pixel(*q); check('it is drawn there (its blue corner)', c[2] > c[0] + 60, c)
            # The Pencil draws the length afresh
            a, d = await scr([5 / 12, 3 / 8]), await scr([9 / 12, 3 / 8]); await drag(a, d, 'pen'); l = await ev('siteLen()'); check('the Pencil draws a new length: 30 m between those walls', near(l, 30, 0.35), l)
            await pg.click('[data-act=siteDone]'); await settle(); check('done: the bars are back', await pg.is_visible('#top') and not await pg.is_visible('#siteBar') and await ev('st === null'))
            # Undo: the scale, then the picture
            n = await ev('H.length'); await ev('undo()'); await settle(); check('undo takes the scale back', not (await site()).get('set'), await site()); await ev('undo()'); await settle(); check('then the picture', await ev('P.site.length') == 0); await ev('(redo(), redo())'); await settle(); check('redo brings both back', await ev('P.site.length') == 1 and near((await site())['w'] / 24, 90, 0.001))
            # A 90 m wide plan under a drawn block, plan and 3D
            await ev("(() => { const s = P.site[0]; P.blocks = [withFloors({ id: 'k', sheet: P.sheets[0].id, src: 'k', free: true, pts: [[-7.5, -7.5], [22.5, -7.5], [22.5, 15], [-7.5, 15]].map(q => [s.x + q[0] * PXM, s.y + q[1] * PXM]), clean: true, fit: true, h: 0.1, name: 'Block 1' }, 4)]; build3D(); need(); })()"); await settle(500); await shot('st-3-plan')
            c = await pixel(*await scr([0.5, 0.45])); check('in plan a block covers the picture', max(c) - min(c) < 40, c); await pg.click('[data-act=plan]'); await pg.wait_for_timeout(1500); await ev("(Object.assign(T.cam, { th: -0.5, ph: 0.9, d: 150, tx: P.site[0].x / PXM - 12, tz: P.site[0].y / PXM, ty: 0 }), placeCamera(), render3D())"); await settle(700); await shot('st-4-3d')
            c = await ev("(() => { const w = sitePt(P.site[0], [0.03, 0.05]); return project3(toV(T.THREE, w[0], w[1], 0)).slice(0, 2); })()"); q = await pixel(*c); check('and in 3D it lies on the ground', q[2] > q[0] + 60, (c, q))
            # Move and turn, from 3D
            await menu(); await settle(); await shot('st-5-menu'); await pg.click('#sitePop [data-act=siteMove]'); check('moving happens in plan', await until("!v3d && !!st && st.mode === 'move'")); await settle(600); s0 = await site(); at = await scr([0.5, 0.1]); z = await ev('V.z'); await drag(at, [at[0] + 60, at[1] - 30]); s = await site(); check('it follows the finger', near(s['x'] - s0['x'], 60 / z, 0.5) and near(s['y'] - s0['y'], -30 / z, 0.5), (s0['x'], s['x']))
            await typed('#stTurn', 30); await shot('st-6-turn'); check('turned 30 degrees clockwise', (await site())['a'] == 30); q = await ev('(() => { const s = P.site[0], c = sitePt(s, [1, 0.5]); return Math.atan2(c[1] - s.y, c[0] - s.x) * 180 / Math.PI; })()'); check('its right side turns down', near(q, 30, 0.001), q); await ev('(V.y += 90, V.x += 40, viewChanged())'); await settle(500); c = await pixel(*await scr([0.03, 0.05])); check('drawn turned', c[2] > c[0] + 60, c)
            v = await ev('V.z'); out = await scr([0.5, 1.4]); s0 = await site(); await drag([20, 980], [80, 940]); check('off the picture, the finger moves the view', (await site())['x'] == s0['x']); await pg.click('[data-act=siteDone]'); await ev('undo()'); await settle(); check('one undo for the whole move', (await site())['a'] == 0)
            # Opacity, hide, remove
            await menu(); await settle(); await pg.evaluate("() => { const i = document.querySelector('[data-sop]'); i.value = 30; i.dispatchEvent(new Event('input')); }"); check('opacity by its slider', (await site())['op'] == 0.3); await pg.click('[data-act=siteEye]'); await settle(); check('hidden', not (await site())['on'] and await ev('T.gSite.children.length') == 0); await pg.click('[data-act=siteEye]'); await settle(); await pg.click('[data-act=siteDel]'); await settle(); check('removed', await ev('P.site.length') == 0); await ev('undo()'); await settle(); check('and back by undo', await ev('T.gSite.children.length') == 1)
            # 2. A PDF: which page, then the sheet's own scale
            await pg.set_input_files('#siteIn', OUT + '/site.pdf'); await pg.wait_for_selector('#dlgBody .pages canvas', timeout=20000); await settle(1200); check('two pages to choose from', await pg.locator('#dlgBody .pages button').count() == 2); await shot('st-7-pages'); await pg.click('#dlgBody .pages [data-dlg="2"]'); check('the page comes in', await until("!!st && P.site.length === 2", 100)); await settle(); s = await site(1); check('an A1 sheet, 841 mm wide', near(s['paper'], 0.841, 0.0005), s['paper'])
            await typed('#stOne', 200); s = await site(1); check('at 1:200 it is 168.2 m wide', near(s['w'] / 24, 168.2, 0.1), s['w'] / 24); await ev('(st.a = [100 / 841, 394 / 594], st.b = [200 / 841, 394 / 594])'); check('its 100 mm square measures 20 m', near(await ev('siteLen()'), 20, 0.02)); await settle(500); await shot('st-8-pdf')
            r = await ev("(() => { const c = picCanvas(P.site[1].pic), x = c.getContext('2d'), k = c.width / 841, d = x.getImageData(0, Math.round(444 * k), c.width, 1).data, l = []; for (let i = 0; i < c.width; i++) if (d[i * 4] < 120) l.push(i / k); return [l[0], l[l.length - 1], c.width]; })()"); check('and is drawn where the sheet has it', near(r[0], 100, 0.8) and near(r[1], 200, 0.8), r); await pg.click('[data-act=siteDone]')
            await pg.set_input_files('#siteIn', {'name': 'bad.pdf', 'mimeType': 'application/pdf', 'buffer': b'nonsense'}); await settle(1200); check('a broken PDF is turned away', await ev('P.site.length') == 2 and "couldn't" in await pg.inner_text('#toast'))
            # 3. Kept: after a reload, and in a project file
            await ev('saveNow()'); await settle(500); size = await ev('JSON.stringify(P).length'); check('the project itself stays small', size < 60000, size); f = await ev("withPics(serial(P)).then(p => { p.id = 'copy1'; p.name = 'From a file'; return JSON.stringify(p); })"); await start(); check('after a reload both are there', await until('P.site.length === 2 && P.site.every(s => (pics.get(s.pic) || {}).cv)') and await ev('T.gSite.children.length') == 2)
            await ev("picStore('readwrite', os => os.clear())"); await ev('pics.clear()'); await pg.set_input_files('#fileIn', {'name': 'a.ideate', 'mimeType': 'application/json', 'buffer': f.encode()}); check('a project file carries its pictures', await until("P.name === 'From a file' && P.site.every(s => (pics.get(s.pic) || {}).cv)")); check('without leaving them in the project', await ev('P.pics === undefined'))
            r = await ev("(() => { const n = Date.now(); return sweepPics([]).then(() => picStore('readonly', os => os.getAllKeys())); })()"); check('pictures in use are not swept away', len(r) == 2, r); await ev("putPic(new Blob(['x'], { type: 'image/png' }), 'stray').then(() => { pics.delete('stray'); return sweepPics([]); })"); check('a stray one is', 'stray' not in await ev("picStore('readonly', os => os.getAllKeys())"))
            await ev('(P.site[1].on = false, P.site[0].op = 1, 1)'); r = await ev("(() => { const b = extents(P), c = renderPicture(600, 400, 1, b, false), d = c.getContext('2d').getImageData(0, 0, 600, 400).data; let n = 0; for (let i = 0; i < d.length; i += 4) if (d[i + 2] > d[i] + 35) n++; return n; })()"); check('pictures sent out show it', r > 20, r)
            # 4. Narrow and wide windows, and dark
            await ev("(P.site[0].set = false, siteChanged(), 1)")
            for w, h in ((694, 1000), (834, 1112), (1366, 1024)):
                await pg.set_viewport_size({'width': w, 'height': h}); await settle(500); await ev("startSiteTool(P.site[1].id, 'scale')"); await settle(500)
                r = await pg.evaluate("() => { const b = document.querySelector('#siteBar').getBoundingClientRect(), o = [...document.querySelectorAll('#tl, #tr')].map(e => e.getBoundingClientRect()); return [b.left >= 0 && b.right <= innerWidth && o.every(r => r.right <= b.left || r.left >= b.right || r.bottom <= b.top), b.left, b.right, b.top]; }"); check(f'{w} wide: the scale bar is clear of the corners', r[0], r); await shot(f'st-h-{w}'); await pg.click('[data-act=siteDone]')
            await pg.emulate_media(color_scheme='dark'); await menu(); await settle(500); await shot('st-i-dark')
            check('no errors on the page', not errs, errs[:3]); await b.close()
    finally: srv.kill(); os.remove(os.path.join(SITE, page))
    print('\n' + ('all passed' if not fails else str(len(fails)) + ' FAILED: ' + '; '.join(fails))); sys.exit(1 if fails else 0)
asyncio.run(main())
