"""Rounding corners (0.9.6).
 1. Pencil: drag a corner dot of a precise rectangle and the corner rounds to where it is let go (R shown as you drag);
    typing a size then re-rounds that same corner; one undo takes it all back.
 2. Finger: with the selection tool a finger tap picks a shape, and a finger on a corner dot rounds it.
 4. (0.9.7) Holding the Pencil still on a corner with a pen left a dot-sized line there (both ends snapped to the
    corner). Such a stroke is now dropped, and the three in AK's file go when it opens.
 3. Two lines (Sketch or Precise) that meet, or nearly meet: Fillet joins them into one shape with the corner rounded,
    trimmed or extended to the corner; a drag sets the radius; R 0 just joins them. Lines that don't meet offer no Fillet.
Pictures: /tmp/fi*.png."""
import asyncio, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = 8812
HOOK = """window.__P = () => ({ V: [V.x, V.y, V.z], PXM, strokes: activeSheet().strokes.map(s => ({ id: s.id, g: s.g || null })), shEd: shEd && { kind: shEd.kind, r: shEd.r, n: filletHandles().length }, sel: sel && sel.ids.size, H: H.length });
window.__clear = () => { activeSheet().strokes = []; P.blocks = []; H.length = 0; need(); };
window.__rect = (x0, y0, x1, y1) => { activeSheet().strokes.push(preciseStroke({ type: 'rect', pts: [[x0 * PXM, y0 * PXM], [x1 * PXM, y1 * PXM]] })); need(); };
window.__sketch = (a, b, wob) => { const n = 30, p = []; for (let i = 0; i <= n; i++) { const t = i / n, x = a[0] + (b[0] - a[0]) * t, y = a[1] + (b[1] - a[1]) * t, w = Math.sin(t * 9) * (wob || 0);
  p.push([(x + (b[1] - a[1] ? w : 0)) * PXM, (y + (b[0] - a[0] ? w : 0)) * PXM, 0.5]); } const s = { id: uid(), t: 'fineliner', c: '#222', w: 1, o: 1, pr: false, k: 'line', p }; activeSheet().strokes.push(s); need(); return s.id; };
window.__pline = (a, b) => { const s = preciseStroke({ type: 'line', pts: [[a[0] * PXM, a[1] * PXM], [b[0] * PXM, b[1] * PXM]] }); activeSheet().strokes.push(s); need(); return s.id; };
window.__selAll = () => { const sh = activeSheet(); sel = { sheet: sh.id, ids: new Set(sh.strokes.map(s => s.id)), blocks: new Set(), dx: 0, dy: 0, rot: 0, loop: null, mode: 'touch', xf: true, lines: false }; sel.pv = selCentre(); renderSelbar(); need(); };
window.__load = p => load(p);
window.__last = () => { const x = activeSheet().strokes.slice(-1)[0]; return { t: x.t, crisp: x.crisp, fit: x.fit, n: x.p.length, span: fitSpan(x.p), tool }; };
window.__tinyFit = () => { const c = [2 * PXM, 8 * PXM], st = { id: uid(), t: 'fineliner', c: '#222', w: 1, o: 1, pr: false, k: 'line', p: [[c[0], c[1], 0.5], [c[0] + 3, c[1], 0.5], [c[0] + 6, c[1] + 6, 0.5], [c[0] + 1, c[1], 0.5]] };
  live = { kind: 'ink', stroke: st, pred: [] }; penDown = { id: 1, t: tool, snapped: false, screen: [] };
  applyFit({ pts: [c, [c[0] + 0.23, c[1]]], crisp: true, label: 'Line' }, true); const fitApplied = !!live.stroke.fit;
  live.stroke = Object.assign({}, st, { p: [[c[0], c[1], 0.55], [c[0] + 0.23, c[1], 0.55]], crisp: true, fit: true }); penDown.snapped = true;
  endPen(); return { fitApplied, after: activeSheet().strokes.length }; };
window.__count = () => activeSheet().strokes.length;
window.__marks = () => activeSheet().strokes.filter(x => x.crisp && x.fit && !x.g && fitSpan(x.p) < 0.05 * PXM).length;
window.__A = id => { const s = activeSheet().strokes.find(x => x.id === id); return polyArea(s.g.type === 'path' ? pathPoints(s.g) : geoPoints(s.g)) / (PXM * PXM); };
window.__len = id => { const s = activeSheet().strokes.find(x => x.id === id), q = pathPoints(s.g); let L = 0; for (let i = 1; i < q.length; i++) L += D(q[i][0] - q[i - 1][0], q[i][1] - q[i - 1][1]); return L / PXM; };
"""
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'
    open(os.path.join(SITE, 'fi.html'), 'w').write(src.replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got))); ok or fails.append(name)
    near = lambda a, b, t=1e-3: a is not None and abs(a - b) < t
    k = 1 - math.pi / 4
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            ctx = await b.new_context(viewport={'width': 1366, 'height': 1024}, has_touch=True); pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'http://localhost:{PORT}/fi.html'); await pg.wait_for_timeout(1500); m = pg.mouse; tch = pg.touchscreen
            await pg.evaluate("__clear()"); st = await pg.evaluate("__P()"); V = st['V']; PX = st['PXM']
            W = lambda x, y: (x * PX * V[2] + V[0], y * PX * V[2] + V[1])
            async def drag(a, c, n=12):
                await m.move(*a); await m.down()
                for i in range(1, n + 1): await m.move(a[0] + (c[0] - a[0]) * i / n, a[1] + (c[1] - a[1]) * i / n)
                await m.up(); await pg.wait_for_timeout(300)
            async def typeval(v):
                await pg.click('#editBar [data-eb=val]'); await pg.wait_for_timeout(200); await pg.keyboard.type(str(v)); await pg.keyboard.press('Enter'); await pg.wait_for_timeout(300)
            async def done():
                await pg.click('#editBar [data-eb=done]'); await pg.wait_for_timeout(200)
            # 1. Pencil drag on a rectangle corner
            await pg.evaluate("__rect(2, 2, 10, 7)")
            await pg.click('[data-act=quick][data-v=cutter]'); await pg.wait_for_timeout(150)
            await m.click(*W(6, 4.5)); await pg.wait_for_timeout(400)
            await pg.click('[data-act=selFillet]'); await pg.wait_for_timeout(200)
            st = await pg.evaluate("__P()"); check('Fillet shows a dot on each of the 4 corners', st['shEd'] and st['shEd']['n'] == 4, st['shEd'])
            a = W(2, 2); c = W(3.2, 2.02); await m.move(*a); await m.down()
            for i in range(1, 11): await m.move(a[0] + (c[0] - a[0]) * i / 10, a[1] + (c[1] - a[1]) * i / 10)
            await pg.screenshot(path='/tmp/fi1.png'); await m.up(); await pg.wait_for_timeout(300)
            st = await pg.evaluate("__P()"); s0 = st['strokes'][0]
            check('dragging the corner 1.2 m along the wall rounds it R 1.2', s0['g']['type'] == 'path' and near(await pg.evaluate(f"__A('{s0['id']}')"), 40 - k * 1.44) and near(st['shEd']['r'], 1.2, 1e-9), (s0['g']['type'], st['shEd']))
            await typeval(0.5); st = await pg.evaluate("__P()"); s0 = st['strokes'][0]
            check('typing 0.5 re-rounds that same corner R 0.5', len(st['strokes']) == 1 and sum(1 for x in s0['g']['b'] if x) == 1 and near(await pg.evaluate(f"__A('{s0['id']}')"), 40 - k * 0.25), s0['g'])
            await drag(W(2, 2), W(2, 3.0)); st = await pg.evaluate("__P()"); s0 = st['strokes'][0]
            check('dragging the same corner again changes it to R 1', sum(1 for x in s0['g']['b'] if x) == 1 and near(await pg.evaluate(f"__A('{s0['id']}')"), 40 - k), s0['g'])
            await done(); await pg.click('[data-act=undo]') if await pg.is_visible('[data-act=undo]') else await pg.evaluate("undo()"); await pg.wait_for_timeout(300)
            st = await pg.evaluate("__P()"); check('one undo gives back the square corner', st['strokes'][0]['g']['type'] == 'rect', st['strokes'][0]['g'])
            # 2. Finger
            await pg.evaluate("__clear()"); await pg.evaluate("__rect(2, 2, 10, 7)")
            await tch.tap(*W(6, 4.5)); await pg.wait_for_timeout(500)
            st = await pg.evaluate("__P()"); check('a finger tap with the selection tool picks the rectangle', st['sel'] == 1, st['sel'])
            await pg.tap('[data-act=selFillet]'); await pg.wait_for_timeout(200); await typeval(1)
            await tch.tap(*W(10, 7)); await pg.wait_for_timeout(400)
            st = await pg.evaluate("__P()"); s0 = st['strokes'][0]
            check('a finger tap on a corner dot rounds it R 1', s0['g']['type'] == 'path' and near(await pg.evaluate(f"__A('{s0['id']}')"), 40 - k), s0['g'])
            await done(); await pg.wait_for_timeout(600); await pg.screenshot(path='/tmp/fi_after_rect.png')
            # 3. Two Sketch lines with a gap at the corner
            await pg.evaluate("__clear()")
            await pg.evaluate("__sketch([2, 2], [2, 7.6], 0.03)"); await pg.evaluate("__sketch([2.3, 8], [10, 8], 0.03)"); await pg.evaluate("__selAll()"); await pg.wait_for_timeout(300)
            check('two Sketch lines that nearly meet offer Fillet (not Offset)', await pg.is_visible('[data-act=selFillet]') and not await pg.is_visible('[data-act=selOffset]'))
            await pg.click('[data-act=selFillet]'); await pg.wait_for_timeout(200)
            st = await pg.evaluate("__P()"); check('one corner dot, where the lines would meet', st['shEd'] and st['shEd']['n'] == 1, st['shEd'])
            await typeval(1); await pg.screenshot(path='/tmp/fi2.png')
            await m.click(*W(2, 8)); await pg.wait_for_timeout(400)
            st = await pg.evaluate("__P()"); ss = st['strokes']
            ln = await pg.evaluate(f"__len('{ss[0]['id']}')") if len(ss) == 1 and ss[0]['g'] else None
            check('tapping it joins them into one shape, corner R 1', len(ss) == 1 and ss[0]['g'] and ss[0]['g']['type'] == 'path' and near(ln, 6 + 8 - 2 + math.pi / 2, 0.05), (len(ss), ln))
            g = ss[0]['g'] if ss and ss[0]['g'] else {'pts': [[0, 0]]}; e0, e1 = g['pts'][0], g['pts'][-1]
            check('the far ends stay where they were drawn', near(e0[0] / PX, 2, 0.05) and near(e0[1] / PX, 2, 0.05) and near(e1[0] / PX, 10, 0.05) and near(e1[1] / PX, 8, 0.05), (e0, e1))
            await pg.screenshot(path='/tmp/fi3.png')
            await drag(W(2, 8), W(4, 8)); st = await pg.evaluate("__P()"); ss = st['strokes']
            check('dragging that corner makes it R 2', len(ss) == 1 and near(await pg.evaluate(f"__len('{ss[0]['id']}')"), 14 - 4 + math.pi, 0.05))
            await typeval(0); st = await pg.evaluate("__P()"); ss = st['strokes']
            L0 = await pg.evaluate(f"__len('{ss[0]['id']}')") if len(ss) == 1 else None
            check('R 0 leaves a sharp joined corner', near(L0, 14, 0.05), (len(ss), L0, st['shEd']))
            await done(); await pg.wait_for_timeout(600); await pg.screenshot(path='/tmp/fi_after_lines.png')
            # Precise lines crossing past the corner: trimmed
            await pg.evaluate("__clear()"); await pg.evaluate("__pline([2, 2], [2, 9])"); await pg.evaluate("__pline([1, 8], [10, 8])"); await pg.evaluate("__selAll()"); await pg.wait_for_timeout(300)
            await pg.click('[data-act=selFillet]'); await pg.wait_for_timeout(200); await typeval(1); await m.click(*W(2, 8)); await pg.wait_for_timeout(400)
            st = await pg.evaluate("__P()"); ss = st['strokes']
            check('lines that run past each other are trimmed to the corner', len(ss) == 1 and near(await pg.evaluate(f"__len('{ss[0]['id']}')"), 12 + math.pi / 2, 0.01), len(ss))
            await done()
            # Parallel lines: nothing to round
            await pg.evaluate("__clear()"); await pg.evaluate("__pline([2, 2], [10, 2])"); await pg.evaluate("__pline([2, 4], [10, 4])"); await pg.evaluate("__selAll()"); await pg.wait_for_timeout(300)
            check('parallel lines offer no Fillet', not await pg.is_visible('[data-act=selFillet]'))
            # 4. Holding the pen on a corner
            await pg.evaluate("__clear()"); await pg.evaluate("__pline([2, 2], [2, 8])"); await pg.evaluate("__pline([2, 8], [10, 8])")
            await pg.click('[data-act=drawMode][data-v=sketch]'); await pg.wait_for_timeout(150); await pg.click('[data-act=penBtn]'); await pg.wait_for_timeout(150); await pg.evaluate("closePops()")
            # A held stroke whose two ends snapped onto the same corner (how AK's three marks were made): the stroke ends as a
            # line a fraction of a millimetre long. It is now dropped, both when the hold fits it and when the Pencil lifts.
            n0 = await pg.evaluate("__count()"); r = await pg.evaluate("__tinyFit()")
            check('a line snapped onto one corner is not made', r['fitApplied'] is False and r['after'] == n0, (r, n0))
            FIX = os.path.join(HERE, 'fixtures', 'ak_fillet_marks_2026-12-22.json')
            await pg.evaluate(f"__load({open(FIX).read()})"); await pg.wait_for_timeout(600)
            check("AK's drawing opens without the three marks at the corner", await pg.evaluate("__marks()") == 0 and await pg.evaluate("__count()") == 45, (await pg.evaluate("__marks()"), await pg.evaluate("__count()")))
            check('no errors', not errs, errs)
            await b.close()
    finally:
        srv.terminate()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
