"""Copies and other edits to a selection show straight away (0.9.10).
 1. With Copy on, dragging hid the original until it was let go, in plan and in 3D.
 2. In 3D the selected lines were not drawn at all, only their dashed box, so a new copy stayed out of sight until it
    was let go of.
 3. In plan, undo and redo of an edit to blocks showed late or not at all; in 3D, the fills of closed shapes and the dial
    stayed behind after edits to lines alone.
 The app's own delayed redraws (50 ms and up) are held back while an edit is made: the screen must already be right
 without them, and stay the same once they run and after everything is drawn afresh.
Usage: ui_copy.py [plan|3d] (both by default). Pictures: /tmp/cp_*.png."""
import asyncio, base64, math, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site')
VIEWS = [a for a in sys.argv[1:] if a in ('plan', '3d')] or ['plan', '3d']; PORT = 8816 + (1 if VIEWS == ['3d'] else 0)
GATE = """<script>(() => { const st = setTimeout.bind(window), ct = clearTimeout.bind(window), q = new Map(); let hold = false, n = 1e9;
window.setTimeout = (f, ms, ...a) => { if (hold && ms >= 50) { q.set(++n, [f, ms, a]); return n; } return st(f, ms, ...a); };
window.clearTimeout = id => { if (!q.delete(id)) ct(id); };
window.__hold = v => { hold = v; if (!v) { for (const [f, ms, a] of q.values()) st(f, ms, ...a); q.clear(); } }; })();</script>"""
HOOK = """window.__set = async (k, in3d) => { if (v3d) { exit3D(); camFromPlan(); } if (shEd) endShapeEdit(); sel = null; blkSel = faceSel = faceEd = null; const sh = P.sheets[0], M = PXM; sh.strokes = []; P.blocks = []; H.length = 0; F = [];
  if (k === 'sketch') sh.strokes.push({ id: uid(), t: 'fineliner', c: '#222', w: 1, o: 1, pr: false, k: 'line', p: Array.from({ length: 30 }, (_, i) => [(3 + i * .24) * M, (4 + Math.sin(i / 4) * .3) * M, .5]) });
  else sh.strokes.push(preciseStroke({ type: 'rect', pts: [[3 * M, 3 * M], [10 * M, 7 * M]] }));
  if (k === 'block') { const c = shapeRegions(sh)[0]; P.blocks = [{ id: uid(), sheet: sh.id, src: c.src, pts: c.pts, clean: true, fit: true, h: 6, name: 'Block 1' }]; }
  build3D(); need(); if (in3d) { await enter3D(); T.cam.th = .5; T.cam.ph = .8; render3D(); } };
window.__sel = xf => { tool = 'cutter'; const sh = activeSheet(); sel = { sheet: sh.id, ids: new Set(sh.strokes.map(s => s.id)), blocks: new Set(blocks().map(b => b.id)), dx: 0, dy: 0, rot: 0, loop: null, mode: 'touch', xf, lines: false }; sel.pv = selCentre(); renderSelbar(); renderRail(); need(); build3D(); };
window.__dial = () => { if (!v3d) { const d = planDial(), a = d.r + Math.PI / 2, at = f => [d.s[0] + Math.cos(a) * PDIAL_PX * f, d.s[1] + Math.sin(a) * PDIAL_PX * f]; return [at(.6), at(1.3)]; }
  const g = T.gXf; g.updateMatrixWorld(true); return [.6, 1.3].map(z => project3(g.localToWorld(new T.THREE.Vector3(0, .005, z))).slice(0, 2)); };
// Where points along each line, and the middle of each block's roof, are on the screen.
window.__at = () => { const S = (x, y, h) => v3d ? project3(toV(T.THREE, x, y, h)).slice(0, 2) : [x * V.z + V.x, y * V.z + V.y], m = [0, 0];
  return { lines: activeSheet().strokes.map(s => { const p = s.g ? geoPoints(s.g) : s.p, out = []; for (let i = 1; i < p.length; i++) for (const t of s.g ? [.2, .4, .6, .8] : [.5]) out.push(S(p[i - 1][0] + (p[i][0] - p[i - 1][0]) * t, p[i - 1][1] + (p[i][1] - p[i - 1][1]) * t, 0)); return out; }),
    roofs: blocks().map(b => S(b.pts.reduce((t, q) => t + q[0], 0) / b.pts.length, b.pts.reduce((t, q) => t + q[1], 0) / b.pts.length * .98 + b.pts[0][1] * .02, b.h)) }; };
window.__undo = () => undo(); window.__redo = () => redo(); window.__round = () => { startShapeEdit('fillet'); shEd.r = 1; filletAt([0, 0], true); endShapeEdit(); };
window.__fresh = () => { build3D(); need(); if (v3d) sheets3Update(true); };
"""
JS = """window.__px = async s => { const i = new Image(); i.src = 'data:image/png;base64,' + s; await i.decode(); const k = document.createElement('canvas'); k.width = i.width; k.height = i.height; const x = k.getContext('2d'); x.drawImage(i, 0, 0); return x.getImageData(0, 0, k.width, k.height); };
window.__diff = async (a, b) => { const p = (await __px(a)).data, q = (await __px(b)).data; let n = 0; for (let i = 0; i < p.length; i += 4) if (Math.abs(p[i] - q[i]) + Math.abs(p[i + 1] - q[i + 1]) + Math.abs(p[i + 2] - q[i + 2]) > 24) n++; return n; };
// The share of the points with ink within 2 px of them.
window.__ink = async (s, pts) => { const d = await __px(s); let hit = 0; for (const [x, y] of pts) { let lo = 765; for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) { const k = ((Math.round(y) + j) * d.width + Math.round(x) + i) * 4; lo = Math.min(lo, d.data[k] + d.data[k + 1] + d.data[k + 2]); } if (lo < 600) hit++; } return hit / pts.length; };
window.__rgb = async (s, [x, y]) => { const d = await __px(s), k = (Math.round(y) * d.width + Math.round(x)) * 4; return [...d.data.slice(k, k + 3)]; };"""
HIDE = ".panel, #vcube, #toast, .xfLab, #fdim, #dims { visibility: hidden !important }"
async def main():
    src = open(os.path.join(SITE, 'index.html')).read(); mk = '/* ---------- Start ---------- */'; page = f'cp{PORT}.html'
    open(os.path.join(SITE, page), 'w').write(src.replace('<head>', '<head>' + GATE, 1).replace(mk, HOOK + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    fails = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1000, 'height': 760}); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); m = pg.mouse
            await pg.goto(f'http://localhost:{PORT}/{page}'); await pg.wait_for_timeout(1500); await pg.evaluate(JS + "; 0")
            async def pic(name=None):
                st = await pg.add_style_tag(content=HIDE); s = await pg.screenshot(); await st.evaluate('e => e.remove()')
                if name: open(f'/tmp/cp_{name}.png', 'wb').write(s)
                return base64.b64encode(s).decode()
            async def seen(shot, at):
                """Every line in at has ink along it, and every roof stands out from the paper."""
                bad = []
                for i, l in enumerate(at['lines']):
                    k = await pg.evaluate('([s, l]) => __ink(s, l)', [shot, l])
                    if k < 0.9 and not at['roofs']: bad.append(f'line {i + 1}: {k:.0%} drawn')
                paper = await pg.evaluate('s => __rgb(s, [30, 120])', shot)
                for i, r in enumerate(at['roofs']):
                    c = await pg.evaluate('([s, r]) => __rgb(s, r)', [shot, r])
                    if sum(abs(x - y) for x, y in zip(c, paper)) < 12: bad.append(f'block {i + 1} missing')
                return bad
            async def edit(name, act, tag):
                """Make an edit with the delayed redraws held back; the screen must be final already."""
                before = await pic(); await pg.evaluate('__hold(true)'); await act(); await pg.wait_for_timeout(300); now = await pic(tag)
                at = await pg.evaluate('__at()'); await pg.evaluate('__hold(false)'); await pg.wait_for_timeout(800); later = await pic(); await pg.evaluate('__fresh()'); await pg.wait_for_timeout(350); fresh = await pic()
                D = lambda x, y: pg.evaluate('([x, y]) => __diff(x, y)', [x, y]); ch, late, never = await D(before, now), await D(now, later), await D(later, fresh); miss = await seen(now, at)
                check(name, ch > 100 and late == 0 and never == 0 and not miss, f'{ch} px changed at once, {late} px late, {never} px not until redrawn, {miss}')
            async def dup(): await pg.click('[data-act=selMore]'); await pg.click('#selPop [data-act=selDup]')
            click = lambda a: (lambda: pg.click(f'[data-act={a}]'))
            for v in VIEWS:
                in3d = 'true' if v == '3d' else 'false'
                for k, what in (('sketch', 'a Sketch line'), ('rect', 'a rectangle'), ('block', 'a block with its lines')):
                    T = f'{v}, {what}: '; tag = f'{v}_{k}_'
                    await pg.evaluate(f"__set('{k}', {in3d})"); await pg.wait_for_timeout(400); await pg.evaluate('__sel(true)'); await pg.wait_for_timeout(900)
                    at0 = await pg.evaluate('__at()'); miss = await seen(await pic(), at0); check(T + 'shows while it is selected', not miss, miss)
                    await pg.click('[data-act=selCopy]'); a, c = await pg.evaluate('__dial()'); L = math.dist(a, c); e = [a[i] + (c[i] - a[i]) / L * 110 for i in (0, 1)]
                    async def drag():
                        await m.move(*a); await m.down()
                        for i in range(1, 9): await m.move(a[0] + (e[0] - a[0]) * i / 8, a[1] + (e[1] - a[1]) * i / 8)
                        await pg.wait_for_timeout(250); s = await pic(tag + 'dragging'); miss = await seen(s, at0); check(T + 'the original stays while a copy is dragged', not miss, miss); await m.up()
                    await edit(T + 'the copy shows as soon as it is let go', drag, tag + 'copied')
                    await edit(T + 'undo of the copy shows', lambda: pg.evaluate('__undo()'), tag + 'undo')
                    await edit(T + 'redo of the copy shows', lambda: pg.evaluate('__redo()'), tag + 'redo')
                    await pg.evaluate('__sel(false)'); await pg.wait_for_timeout(700)
                    await edit(T + 'Duplicate shows', dup, tag + 'dup')
                    await edit(T + 'Delete shows', click('selDel'), tag + 'del')
                    # A block follows its lines at once when they are rounded.
                    if k == 'block':
                        await pg.evaluate(f"__set('{k}', {in3d})"); await pg.evaluate('__sel(false)'); await pg.wait_for_timeout(900)
                        await edit(T + 'rounding its lines rounds the block', lambda: pg.evaluate('__round()'), tag + 'round')
            check('no errors', not errs, errs)
            await b.close()
    finally:
        srv.terminate()
    print('\n' + ('all passed' if not fails else f'{len(fails)} failed')); return 1 if fails else 0
sys.exit(asyncio.run(main()))
