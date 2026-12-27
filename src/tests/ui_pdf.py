"""PDF sheets (0.9.55): made through the real menu and measured in other software (pip install pymupdf pikepdf): page sizes,
true lengths at several scales, lines that are lines, hidden edges left out, north up, faded layers, several sheets, and the
screen as it was afterwards. Files and pictures: OUT/."""
import asyncio, math, os, subprocess, sys, time
import pymupdf, pikepdf
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 9053); OUT = os.environ.get('OUT') or '/tmp/pdf'; PAGE = 'pdf.html'
fails = []; errs = []; MM = 25.4 / 72
def check(name, ok, got=''):
    print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:600]), flush=True); ok or fails.append(name)
def lines(page, width=None, col=None):
    "Straight pieces on a page in mm: (x0, y0, x1, y1, width mm, colour)."
    r = []
    for d in page.get_drawings():
        if d.get('color') is None or width and abs((d['width'] or 0) * MM - width) > 0.02: continue
        for it in d['items']:
            if it[0] == 'l': r.append(tuple(v * MM for v in (it[1].x, it[1].y, it[2].x, it[2].y)) + ((d['width'] or 0) * MM, d['color']))
    return [l for l in r if col is None or all(abs(a - b) < 0.02 for a, b in zip(l[5], col))]
def words(page): return {w[4]: [v * MM for v in w[:4]] for w in page.get_text('words')}
def box(ls): return [min(min(l[0], l[2]) for l in ls), min(min(l[1], l[3]) for l in ls), max(max(l[0], l[2]) for l in ls), max(max(l[1], l[3]) for l in ls)]
near = lambda a, b, t=0.02: abs(a - b) <= t
MODEL = """(async () => { if (wl) endWall(); if (v3d) { exit3D(); camFromPlan(); } clearSel(); blkSel = faceSel = faceEd = null; load(blank('My house')); const m = PXM;
  P.sheets = [{ id: 'a', name: 'Ground', height: 0, visible: true, strokes: STROKES }, { id: 'f', name: 'Faded', height: 0, op: 0.4, visible: true, strokes: FADED }, { id: 'o', name: 'Off', height: 0, visible: false, strokes: [preciseStroke({ type: 'line', pts: [[-90 * m, 0], [90 * m, 0]] })] }]; P.active = 'a'; P.north = NORTH;
  const b = (id, h, x, y, w, d) => ({ id, sheet: 'a', src: 'x', free: true, clean: true, fit: true, name: id, h, pts: [[x, y], [x + w, y], [x + w, y + d], [x, y + d]].map(q => [q[0] * m, q[1] * m]) });
  P.blocks = BLOCKS; H = []; F = []; EXTRA; renderAll(); await loadThree(); if (!T) init3D(); build3D(); need(); return 1; })()"""
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert src.count(mk) == 1
    open(os.path.join(SITE, PAGE), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist']); cx = await b.new_context(viewport={'width': 1106, 'height': 846}, accept_downloads=True)
            pg = await cx.new_page(); pg.set_default_timeout(20000); pg.on('pageerror', lambda e: errs.append(str(e.stack)[:400])); pg.on('console', lambda m: errs.append(m.text[:300]) if m.type == 'error' and 'manifest' not in m.text else None)
            await pg.goto(f'http://localhost:{PORT}/{PAGE}'); await pg.wait_for_timeout(1400); ev = lambda s: pg.evaluate('s => __in(s)', s); await ev('ensureManifold().then(() => 1)')
            idle = lambda: pg.wait_for_function("__in('pdfNow && !pdfNow.busy && !!pdfNow.q')")
            model = lambda blocks="[b('house', 6, 0, 0, 10, 8)]", strokes='[]', north=0, extra='', faded='[]': ev(MODEL.replace('BLOCKS', blocks).replace('STROKES', strokes).replace('NORTH', str(north)).replace('EXTRA', extra).replace('FADED', faded))
            async def open_(): await ev('(closeModals(), closePops(), 1)'); await pg.click('[data-act=top][data-k=export]'); await pg.click('[data-act=exPdf]'); await idle()
            async def tap(act, v=None): await pg.click(f'#pdf [data-act={act}]' + (f'[data-v="{v}"]' if v is not None else '')); await idle()
            async def only(*keys):
                for k in await ev('pdfNow.views.map(v => v.key)'):
                    if (k in keys) != (await ev(f'!pdfOpt().off.includes("{k}")')): await tap('pdfPick', k)
            async def scale(n):
                await pg.click('#pdfScale')
                for k in list(str(n)) + ['ok']: await pg.click(f'#numpad [data-np="{k}"]')
                await idle()
            async def save(name):
                async with pg.expect_download() as d:
                    await pg.click('#pdfSave'); await idle()
                    if 'tap' in await pg.inner_text('#pdfSave'): await pg.click('#pdfSave')
                path = f'{OUT}/{name}.pdf'; await (await d.value).save_as(path); doc = pymupdf.open(path)
                for i, g in enumerate(doc): g.get_pixmap(dpi=80).save(f'{OUT}/{name}-{i + 1}.png')
                with pikepdf.open(path) as q: bad = q.check_pdf_syntax() if hasattr(q, 'check_pdf_syntax') else q.check()
                if bad or doc.is_repaired: fails.append(name + ' is not a sound PDF: ' + str(bad))
                return doc
            FL = "Object.assign(preciseStroke({ type: 'line', pts: [[-3 * m, 12 * m], [7 * m, 12 * m]] }), { c: '#C8372D', w: 0.5 * 2.835 })"; RED = (200 / 255, 55 / 255, 45 / 255)
            # A 10 x 8 m house, 6 m high, and a red line of exactly 10 m.
            await model(strokes=f'[{FL}]'); before = await ev('JSON.stringify([P.sheets, P.blocks, P.north, P.grid])'); await open_()
            check('everything is offered: the plan, four elevations and the 3D view', await ev('pdfNow.views.map(v => v.key).join()') == 'plan,N,E,S,W,now', await ev('pdfNow.views.map(v => v.key).join()'))
            check('Fit puts them all on one A3 sheet', await ev('pdfNow.q.pages.length') == 1 and await ev('pdfNow.q.auto && !pdfNow.q.cut'))
            await pg.screenshot(path=f'{OUT}/panel.png')
            for n in (100, 200, 50, 125):
                await only('plan'); await scale(n); d = await save(f'plan-{n}'); g = d[0]; e = lines(g, 0.25, (29 / 255, 29 / 255, 31 / 255)); r = lines(g, None, RED); bb = box([l for l in e if l[1] < 270])
                check(f'1:{n}: the house measures {10000 / n:g} x {8000 / n:g} mm, the line {10000 / n:g} mm', near(bb[2] - bb[0], 10000 / n) and near(bb[3] - bb[1], 8000 / n) and len(r) == 1 and near(r[0][2] - r[0][0], 10000 / n), (bb, r))
                check(f'1:{n}: the pen line is 0.5 mm thick, the house where the line says it is', near(r[0][4], 0.5) and near(bb[0] - r[0][0], 3000 / n) and near(r[0][1] - bb[1], 12000 / n), (r, bb))
            check('the page is A3 landscape, and says its name and scale', near(g.rect.width * MM, 420) and near(g.rect.height * MM, 297) and all(w in words(g) for w in ('My', 'house', 'Plan', '1:125', 'N')), (g.rect, words(g)))
            check('it holds its scale for the measuring tools of PDF readers', '/Measure' in d.xref_object(g.xref) or 'Measure' in str(d.xref_object(g.xref)), d.xref_object(g.xref)[:300])
            # The scale bar: its two ends are as far apart as it says.
            ws = words(g); u = [x for x in g.get_text('words') if x[4] == 'm']; bar = [dd['rect'] for dd in g.get_drawings() if dd['type'] in ('fs', 's') and dd['rect'].y0 * MM > 270 and 0.5 < dd['rect'].height * MM < 3]; L = (max(q.x1 for q in bar) - min(q.x0 for q in bar)) * MM
            num = [x for x in g.get_text('words') if x[4] in ('1', '2', '5', '10', '20', '50') and x[1] * MM > 270]; check('the scale bar is as long as it says', num and near(L, float(num[-1][4]) * 1000 / 125, 0.4), (L, num))
            await tap('pdfScaleTo', 100); await only('E', 'S'); d = await save('elevations'); g = d[0]; e = [l for l in lines(g, 0.25) if l[1] < 265]; xs = sorted({round(l[0], 2) for l in e if near(l[0], l[2])})
            check('elevations: 8 m and 10 m wide, 6 m high, at 1:100', len(xs) == 4 and near(xs[1] - xs[0], 80) and near(xs[3] - xs[2], 100) and near(box(e)[3] - box(e)[1], 60), xs)
            check('one floor line each, thinner', len(lines(g, 0.1)) == 2, lines(g, 0.1))
            await pg.click('#pdf [data-act=close]'); check('nothing in the project changed, and the plan is back', before == await ev('JSON.stringify([P.sheets, P.blocks, P.north, P.grid])') and not await ev('v3d || pdfBusy'))
            # What stands behind something is left out: a tall block behind a low one, and a gap between.
            await model("[b('low', 3, 0, 5, 10, 4), b('tall', 9, 3, 0, 4, 4)]"); await open_(); await tap('pdfScaleTo', 100); await only('S'); g = (await save('hidden'))[0]; e = [l for l in lines(g, 0.25) if l[1] < 265]; bb = box(e); v = [l for l in e if near(l[0], l[2])]; hi = [l for l in v if near(l[0], bb[0] + 30) or near(l[0], bb[0] + 70)]
            check('the tall block shows only above the low one', near(bb[2] - bb[0], 100) and near(bb[3] - bb[1], 90) and len(hi) == 2 and all(near(abs(l[1] - l[3]), 60, 0.05) for l in hi), (bb, hi))
            await only('now'); g = (await save('view3d'))[0]; e = [l for l in lines(g, 0.25) if l[1] < 265]; check('the 3D view is lines too, and has no scale', len(e) > 12 and '1:100' not in ''.join(words(g)), (len(e), words(g)))
            px = g.get_pixmap(dpi=60); check('the 3D view is shaded', len({px.pixel(x, y) for x in range(0, px.width, 7) for y in range(0, px.height, 7)}) > 3)
            # North is up: turned by 30 degrees on the sheet, square on the paper.
            t = "[[0, 0], [10, 0], [10, 8], [0, 8]].map(q => { const a = 30 * Math.PI / 180; return [(q[0] * Math.cos(a) - q[1] * Math.sin(a)) * m, (q[0] * Math.sin(a) + q[1] * Math.cos(a)) * m]; })"
            await model(f"[Object.assign(b('house', 6, 0, 0, 1, 1), {{ pts: {t} }})]", north=30); await open_(); await tap('pdfScaleTo', 100); await only('plan'); g = (await save('north'))[0]; e = [l for l in lines(g, 0.25) if l[1] < 265]; bb = box(e)
            check('the plan is turned so north is up', near(bb[2] - bb[0], 100) and near(bb[3] - bb[1], 80), bb)
            # Round, carved and leaning blocks; marker, watercolour and pencil; faded and hidden layers.
            soft = "[['marker', '#E8A33D', 1.2], ['tone', '#4A7FB5', 1.6], ['pencil', '#1D1D1F', 0]].map(([t, c, w], k) => Object.assign(makeStroke(t, Array.from({ length: 20 }, (_, i) => [i * m, (11 + k * 2 + Math.sin(i / 2) * 0.3) * m, 0.6])), { c, id: uid() }, w ? { w: w * m } : {}, t === 'tone' ? { tip: 'wash' } : {}))"
            drum = "Object.assign(b('drum', 9, 0, 0, 1, 1), { pts: Array.from({ length: 48 }, (_, i) => [(15 + 3 * Math.cos(i * Math.PI / 24)) * m, (4 + 3 * Math.sin(i * Math.PI / 24)) * m]) })"
            lean = "Object.assign(b('lean', 2, 20, 0, 5, 5), { tilt: [1, 0, 0, 0, Math.cos(0.4), -Math.sin(0.4), 0, Math.sin(0.4), Math.cos(0.4)] })"
            fd = "[preciseStroke({ type: 'circle', c: [15 * m, 4 * m], r: 5 * m })]"
            await model(f"[b('house', 6, 0, 0, 10, 8), {drum}, {lean}]", strokes=soft, faded=fd); await open_(); await tap('pdfScaleTo', 200); await only('plan', 'S'); d = await save('mixed'); g = d[0]
            check('a hidden layer is not on the sheet (it would be 180 m wide)', await ev('pdfNow.q.pages[0][0].v.box[2] - pdfNow.q.pages[0][0].v.box[0]') < 40)
            check('marker, watercolour and pencil are pictures on the sheet, the faded circle is lines', len(g.get_images()) >= 4 and any(it[0] == 'c' for dd in g.get_drawings() for it in dd['items']), len(g.get_images()))
            pc = [l for l in lines(g, 0.25) if l[1] < 265 and near(l[0], l[2]) and near(abs(l[1] - l[3]), 45, 0.1)]; check('a round tower shows only its two sides in elevation, 6 m apart', len(pc) == 2 and near(abs(pc[0][0] - pc[1][0]), 30, 0.1), pc)
            # Sheets: one drawing on each, other papers, too large a scale.
            await only('plan', 'N', 'E', 'S', 'W', 'now'); await tap('pdfFit'); await tap('pdfEach', '1'); await tap('pdfPaper', 'A4'); await tap('pdfTall', '1'); d = await save('each'); check('one a sheet: six A4 portrait pages, numbered', len(d) == 6 and all(near(q.rect.width * MM, 210) and near(q.rect.height * MM, 297) for q in d) and '6' in words(d[5]), len(d))
            check('each shows in the preview', await pg.locator('#pdfView canvas').count() == 6)
            await tap('pdfScaleTo', 50); check('too large a scale is said so', 'Too big' in await pg.inner_text('#pdfSet')); await tap('pdfFit'); await tap('pdfEach', '0'); await tap('pdfPaper', 'A1'); await tap('pdfTall', '0'); g = (await save('a1'))[0]; check('A1', near(g.rect.width * MM, 841) and near(g.rect.height * MM, 594), g.rect)
            for k in ('plan', 'N', 'E', 'S', 'W', 'now'): await ev(f"(pdfOpt().off.includes('{k}') || pdfOpt().off.push('{k}'), 1)")
            await ev('(pdfChanged(), 1)'); await idle(); check('nothing picked: nothing to save', await pg.is_disabled('#pdfSave') and 'Pick at least one' in await pg.inner_text('#pdfSet'))
            await ev('(pdfOpt().off = [], pdfChanged(), 1)'); await idle(); check('the choices are kept with the project', await ev('JSON.stringify(serial(P).pdf)') == '{"paper":"A1","tall":false,"each":false,"scale":0,"off":[]}', await ev('JSON.stringify(P.pdf)')); await pg.click('#pdf [data-act=close]')
            # Leaning walls and a curved roof: the outline of each in the elevation, to size, and none of the steps of the curve.
            await model("[Object.assign(b('lean', 6, 0, 0, 10, 8), { lean: 0.25 }), Object.assign(b('arch', 6, 20, 0, 10, 8), { roof: { k: 'arch', r: 2, a: Math.PI / 2 } })]"); await open_(); await tap('pdfScaleTo', 100); await only('S'); g = (await save('leaning'))[0]; r = [l for l in lines(g, 0.25) if l[1] < 200]; bx = box([l for l in r if abs(l[0] - l[2]) > 1 or abs(l[1] - l[3]) > 1]); slope = [l for l in r if near(abs(l[1] - l[3]), 60, 0.1) and near(abs(l[0] - l[2]), 15, 0.1)]
            check('a wall leaning in 1.5 m over 6 m, at 1:100', len(slope) == 2, slope); top = min(min(q[1], q[3]) for q in slope); arc = [l for l in r if 0.2 < abs(l[0] - l[2]) < 5 and min(l[1], l[3]) < top - 0.05]; check('the arch is drawn 2 m above the walls', len(arc) > 20 and near(top - min(min(l[1], l[3]) for l in arc), 20), (len(arc), bx))
            check('and only its outline', not [l for l in r if min(l[1], l[3]) < top - 0.5 and abs(l[0] - l[2]) > 5], [l[:4] for l in r][:12]); await pg.click('#pdf [data-act=close]')
            # From 3D in dark mode: the sheet is white, and the screen as it was.
            await model(); await ev("(S.theme = 'dark', applyTheme(), enter3D(), 1)"); await pg.wait_for_timeout(1500); s0 = await pg.screenshot(path=f'{OUT}/dark-before.png'); cam = await ev('JSON.stringify(T.cam)'); await open_(); g = (await save('dark'))[0]; pm = g.get_pixmap(dpi=40)
            check('dark mode: the sheet is white, and lines are dark', pm.pixel(3, 3) == (255, 255, 255) and len(lines(g, 0.25)) > 12); await pg.click('#pdf [data-act=close]'); await pg.wait_for_timeout(4500); await pg.screenshot(path=f'{OUT}/dark-after.png')
            a, c = pymupdf.Pixmap(f'{OUT}/dark-before.png'), pymupdf.Pixmap(f'{OUT}/dark-after.png'); df = sum(1 for x in range(100, 900, 6) for y in range(90, 760, 6) if max(abs(i - j) for i, j in zip(a.pixel(x, y)[:3], c.pixel(x, y)[:3])) > 12)
            check('the 3D view is as it was', df < 30 and cam == await ev('JSON.stringify(T.cam)') and await ev('dark && v3d'), (df, cam, await ev('JSON.stringify(T.cam)')))
            # From an elevation that is open for drawing: what is drawn there is on the sheet, and it opens again.
            await ev("(S.theme = 'light', applyTheme(), goElev('S'), 1)"); await pg.wait_for_timeout(1500); on = await ev('!!wl'); await ev("(wl && wl.sh.strokes.push(Object.assign(preciseStroke({ type: 'line', pts: [[2 * PXM, -1 * PXM], [6 * PXM, -1 * PXM]] }), { c: '#C8372D', z: 8 })), 1)"); await open_(); await tap('pdfScaleTo', 100); await only('S'); g = (await save('drawn'))[0]; r = lines(g, None, RED)
            check('a line drawn on the south side, 4 m long, 1 m up', on and len(r) == 1 and near(r[0][2] - r[0][0], 40) and near([l for l in lines(g, 0.5) if l[2] - l[0] > 100][0][1] - r[0][1], 10), (on, r)); await pg.click('#pdf [data-act=close]'); await pg.wait_for_timeout(1500)
            check('the elevation is open for drawing again', await ev("!!wl && T.cam.elev === 'S'"))
            await b.close()
    finally: srv.terminate(); os.remove(os.path.join(SITE, PAGE))
    print('errors on the page:', errs); print(f'{len(fails)} failed'); sys.exit(1 if fails or errs else 0)
asyncio.run(main())
