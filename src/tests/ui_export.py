"""Exporting the 3D model (0.9.54): the Rhino and DXF files, made through the real menu and read back in other software
(pip install rhino3dm ezdxf): closed solids, volumes, corners, layers, units, not mirrored. Files and pictures: OUT/."""
import asyncio, glob, json, math, os, subprocess, sys, time, zipfile
import ezdxf, rhino3dm as rh
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 9043); OUT = os.environ.get('OUT') or '/tmp/ex'; PAGE = 'ex.html'
fails = []; errs = []
def check(name, ok, got=''):
    print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:600]), flush=True); ok or fails.append(name)
def P(p): return (p.X, p.Y, p.Z)
sub = lambda a, b: tuple(x - y for x, y in zip(a, b)); cross = lambda a, b: (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]); dot = lambda a, b: sum(x*y for x, y in zip(a, b))
def read3dm(path):
    f = rh.File3dm.Read(path); L = {i: f.Layers.FindIndex(i) for i in range(len(f.Layers))}; r = {'unit': str(f.Settings.ModelUnitSystem), 'layers': [l.FullPath for l in L.values()], 'solids': [], 'curves': [], 'other': [], 'min': None}
    for o in f.Objects:
        g = o.Geometry; lay = L[o.Attributes.LayerIndex].FullPath; bb = g.GetBoundingBox(True)
        if isinstance(g, rh.Brep): r['solids'].append({'name': o.Attributes.Name, 'layer': lay, 'ok': g.IsValid and g.IsSolid and g.IsManifold, 'faces': len(g.Faces), 'edges': len(g.Edges), 'min': P(bb.Min), 'max': P(bb.Max)})
        elif isinstance(g, rh.Curve): r['curves'].append({'layer': lay, 'type': type(g).__name__, 'ok': g.IsValid, 'a': P(g.PointAtStart), 'b': P(g.PointAtEnd), 'min': P(bb.Min), 'max': P(bb.Max), 'col': o.Attributes.ObjectColor[:3], 'closed': g.IsClosed})
        else: r['other'].append((type(g).__name__, lay))
    return r
def readdxf(path):
    d = ezdxf.readfile(path); a = d.audit(); r = {'errors': [str(e.message) for e in a.errors + a.fixes], 'unit': d.header['$INSUNITS'], 'layers': [l.dxf.name for l in d.layers], 'comps': [], 'curves': []}
    for e in d.modelspace():
        if e.dxftype() == 'INSERT':
            vol = 0; pts = []; edges = {}; n = 0
            for f in d.blocks[e.dxf.name]:
                n += 1; q = [tuple(f.dxf.get(k)) for k in ('vtx0', 'vtx1', 'vtx2', 'vtx3')]; q = q[:3] if q[2] == q[3] else q; pts += q; inv = f.dxf.get('invisible_edges', 0)
                for k in range(1, len(q) - 1): vol += dot(q[0], cross(q[k], q[k + 1])) / 6
                for k in range(len(q)):
                    i, j = [tuple(round(x, 5) for x in v) for v in (q[k], q[(k + 1) % len(q)])]; edges[(i, j)] = edges.get((i, j), 0) + 1
            r['comps'].append({'name': e.dxf.name, 'layer': e.dxf.layer, 'vol': vol, 'n': n, 'min': [min(p[i] for p in pts) for i in range(3)], 'max': [max(p[i] for p in pts) for i in range(3)], 'closed': all(edges.get((j, i), 0) == c for (i, j), c in edges.items())})
        else: r['curves'].append({'t': e.dxftype(), 'layer': e.dxf.layer, 'e': e})
    return r
near = lambda a, b, t=1e-4: all(abs(x - y) <= t for x, y in zip(a, b))
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert src.count(mk) == 1
    open(os.path.join(SITE, PAGE), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist']); cx = await b.new_context(viewport={'width': 1106, 'height': 846}, accept_downloads=True)
            pg = await cx.new_page(); pg.set_default_timeout(20000); pg.on('pageerror', lambda e: errs.append(str(e.stack)[:400])); pg.on('console', lambda m: errs.append(m.text[:300]) if m.type == 'error' and 'manifest' not in m.text else None)
            await pg.goto(f'http://localhost:{PORT}/{PAGE}'); await pg.wait_for_timeout(1400); ev = lambda s: pg.evaluate('s => __in(s)', s)
            await ev("ensureManifold().then(() => 1)")
            async def get(kind, name):
                await ev('(closePops(), 1)'); await pg.click('[data-act=top][data-k=export]'); await pg.wait_for_timeout(200)
                async with pg.expect_download() as d:
                    await pg.click('[data-act=ex3dm]' if kind == '3dm' else '[data-act=exDxf]')
                    for _ in range(80):
                        if await pg.is_visible('#dialog.open [data-dlg=ok]'): await pg.click('#dialog.open [data-dlg=ok]'); break
                        if await ev('!exporting'): await pg.wait_for_timeout(250); 
                        if await ev('!exporting') and not await pg.is_visible('#dialog.open'): break
                        await pg.wait_for_timeout(100)
                path = f'{OUT}/{name}.{kind}'; await (await d.value).save_as(path); return path, (await d.value).suggested_filename
            # A small model whose every number is known: 10 x 6 m, 4 high, 2 m to the right and 3 m down the sheet, beside others.
            fresh = lambda blocks, extra='': ev(f"""(async () => {{ if (wl) endWall(); if (v3d) {{ exit3D(); camFromPlan(); }} clearSel(); blkSel = faceSel = faceEd = null; load(blank('My house')); P.north = 0; const m = PXM; {extra or 'P.sheets = [{ id: "a", name: "Ground", height: 0, visible: true, strokes: [] }];'} P.active = P.sheets[0].id; P.blocks = {blocks}; H = []; F = []; renderAll(); build3D(); return 1; }})()""")
            want = lambda: ev("blocks().map(b => { const s = solidOf(b) || prismOf(b); return { name: b.name, vol: s.volume(), pts: standPts(b) }; })")
            LAY = """const st = (g, z, c) => Object.assign(preciseStroke(g), { z, c });
              P.groups = [{ id: 'g', name: 'Site', visible: true }];
              P.sheets = [{ id: 'a', name: 'Ground', height: 0, visible: true, strokes: [st({ type: 'line', pts: [[0, 0], [5 * m, 2 * m]] }, 0, '#C8372D'), st({ type: 'circle', c: [4 * m, 8 * m], r: 1.5 * m }, 2, '#1D1D1F'), st({ type: 'rect', pts: [[0, 0], [3 * m, 4 * m]] }, 0, '#1D1D1F'), st({ type: 'arc', pts: [[2 * m, 0], [0, 2 * m]], m: [Math.SQRT2 * m, Math.SQRT2 * m] }, 0, '#1D1D1F')] },
                { id: 'b', name: 'Trees', group: 'g', height: 3, visible: true, strokes: [] }, { id: 'c', name: 'Trees', group: 'g', height: 0, visible: true, strokes: [] }, { id: 'd', name: 'Off', height: 0, visible: false, strokes: [st({ type: 'line', pts: [[0, 0], [5 * m, 2 * m]] }, 0, '#000000')] }, { id: 'e', name: 'Été', height: 0, visible: true, strokes: [] }];
              P.walls = [{ id: 'w', layer: 'e', th: 0, strokes: [st({ type: 'line', pts: [[1 * m, -2 * m], [4 * m, -5 * m]] }, 7, '#1D1D1F')] }];"""
            BX = lambda i, sh, x, y, w, h, z, more='': f"{{ id: 'b{i}', sheet: '{sh}', src: 'x', free: true, clean: true, fit: true, h: {z}, name: 'Block {i}', pts: [[{x}*m,{y}*m],[{x+w}*m,{y}*m],[{x+w}*m,{y+h}*m],[{x}*m,{y+h}*m]]{more} }}"
            await fresh('[' + ','.join([BX(1, 'a', 2, 3, 10, 6, 4, ', holes: [[[4*m,5*m],[6*m,5*m],[6*m,7*m],[4*m,7*m]]]'), BX(2, 'b', 20, 0, 4, 4, 3), BX(3, 'c', 30, 0, 4, 4, 3), BX(4, 'd', 40, 0, 4, 4, 3)]) + ']', LAY); await ev('(P.north = 90, 1)')
            await pg.click('[data-act=top][data-k=export]'); await pg.wait_for_timeout(300); await pg.screenshot(path=f'{OUT}/menu.png'); await ev('(closePops(), 1)')
            f, nm = await get('3dm', 'known'); r = read3dm(f); check('the file is named after the project', nm == 'My house.3dm', nm); s = {x['name']: x for x in r['solids']}
            check('Rhino: metres', 'Meters' in r['unit'], r['unit']); check('Rhino: layers in the order of the list, groups above theirs, switched off left out', r['layers'] == ['Été', 'Site', 'Site::Trees', 'Site::Trees 2', 'Ground', 'North'], r['layers'])
            check('Rhino: three solids, each on its layer', [(x['name'], x['layer'], x['ok']) for x in r['solids']] == [('Block 3', 'Site::Trees', True), ('Block 2', 'Site::Trees 2', True), ('Block 1', 'Ground', True)] and not r['other'], (r['solids'], r['other']))
            check('Rhino: the right place and size, y up the sheet', near(s['Block 1']['min'], (2, -9, 0)) and near(s['Block 1']['max'], (12, -3, 4)) and near(s['Block 2']['min'], (20, -4, 3)), s); check('Rhino: whole faces, a hole through two of them', s['Block 1']['faces'] == 10 and s['Block 1']['edges'] == 24, s['Block 1'])
            c = [x for x in r['curves'] if x['layer'] == 'Ground']; ty = sorted(x['type'] for x in c); check('Rhino: line, circle, arc and rectangle', ty == ['ArcCurve', 'ArcCurve', 'LineCurve', 'PolylineCurve'] and all(x['ok'] for x in c), c)
            ln = next(x for x in c if x['type'] == 'LineCurve'); check('Rhino: the line, in its colour', near(ln['a'], (0, 0, 0)) and near(ln['b'], (5, -2, 0)) and tuple(ln['col']) == (200, 55, 45), ln)
            ci = next(x for x in c if x['type'] == 'ArcCurve' and x['closed']); check('Rhino: the circle at its height', near(ci['min'], (2.5, -9.5, 2)) and near(ci['max'], (5.5, -6.5, 2)), ci); ar = next(x for x in c if x['type'] == 'ArcCurve' and not x['closed']); check('Rhino: the arc', {tuple(round(v, 5) + 0 for v in ar[k]) for k in 'ab'} == {(2, 0, 0), (0, -2, 0)} and near(ar['max'], (2, 0, 0)) and near(ar['min'], (0, -2, 0)), ar)
            wl = [x for x in r['curves'] if x['layer'] == 'Été']; check('Rhino: the line drawn in the south elevation stands up', len(wl) == 1 and near(wl[0]['a'], (1, -7, 2)) and near(wl[0]['b'], (4, -7, 5)), wl); no = [x for x in r['curves'] if x['layer'] == 'North']; check('Rhino: north to the right gets an arrow to the right', len(no) == 3 and no[0]['b'][0] > no[0]['a'][0] + 0.5 and abs(no[0]['b'][1] - no[0]['a'][1]) < 1e-6, no)
            f, nm = await get('dxf', 'known'); d = readdxf(f); check('DXF: no errors in it', not d['errors'], d['errors']); check('DXF: metres', d['unit'] == 6); check('DXF: layers', d['layers'][:6] == ['0', 'Été', 'Site - Trees', 'Site - Trees 2', 'Ground', 'North'], d['layers']); k = {x['name']: x for x in d['comps']}
            check('DXF: three components, closed, the right size', len(k) == 3 and all(x['closed'] for x in k.values()) and near(k['Block 1']['min'], (2, -9, 0)) and near(k['Block 1']['max'], (12, -3, 4)) and abs(k['Block 1']['vol'] - 224) < 1e-3 and abs(k['Block 2']['vol'] - 48) < 1e-3, k); check('DXF: a plain box is six faces', k['Block 2']['n'] == 6, k['Block 2'])
            t = sorted(x['t'] for x in d['curves'] if x['layer'] == 'Ground'); check('DXF: line, circle, arc and rectangle', t == ['ARC', 'CIRCLE', 'LINE', 'POLYLINE'], t); a = next(x['e'] for x in d['curves'] if x['t'] == 'ARC'); check('DXF: the arc', {tuple(round(v, 5) + 0 for v in q) for q in (a.start_point, a.end_point)} == {(2, 0, 0), (0, -2, 0)} and abs((a.dxf.end_angle - a.dxf.start_angle) % 360 - 90) < 1e-6, (a.dxf.start_angle, a.dxf.end_angle))
            # Inside Claude's own window, which saves zips but not these files as they are; asked for from an elevation too
            await ev("(async () => { await enter3D(); goElev('S'); return 1; })()"); await pg.wait_for_timeout(1800); check('the south elevation is open', await ev('!!wl')); await ev("(window.__dl = DL, DL = { save: async x => { window.__got = x; } }, 1)")
            await ev("exportModel('3dm').then(() => 1)"); await pg.wait_for_timeout(200)
            if await pg.is_visible('#dialog.open [data-dlg=ok]'): await pg.click('#dialog.open [data-dlg=ok]'); await pg.wait_for_timeout(200)
            z = bytes(await ev("window.__got.data.arrayBuffer().then(a => [...new Uint8Array(a)])")); open(f'{OUT}/z.zip', 'wb').write(z); zf = zipfile.ZipFile(f'{OUT}/z.zip'); check('zipped in Claude: a sound zip', zf.testzip() is None and zf.namelist() == ['My house.3dm'] and await ev('window.__got.filename') == 'My house.3dm.zip', zf.namelist())
            zf.extractall(OUT + '/z'); r = read3dm(OUT + '/z/My house.3dm'); check('the same model from an elevation', len(r['solids']) == 3 and all(x['ok'] for x in r['solids']) and len([x for x in r['curves'] if x['layer'] == 'Ground']) == 4, r); check('and the elevation is still open', await ev('!!wl')); await ev('(DL = window.__dl, 1)')
            await fresh('[]'); await ev("exportModel('dxf').then(() => 1)"); check('nothing drawn: it says so', 'Nothing to export' in await pg.inner_text('#toast'))
            async def compare(tag):
                ws = await want(); await ev('(P.sheets.forEach(s => s.visible = true), 1)'); f, _ = await get('3dm', tag); r = read3dm(f); f, _ = await get('dxf', tag); d = readdxf(f)
                bodies = await ev("blocks().map(b => { const r = blockBody(b); return [r.closed, bodyVolume(r), r.F.length]; })")
                check(f'{tag}: {len(ws)} solids in Rhino, all closed', len(r['solids']) == len(ws) and not r['other'] and all(x['ok'] for x in r['solids']), ([(x['name'], x['ok']) for x in r['solids']], r['other'], bodies))
                check(f'{tag}: volumes', all(q[0] and abs(q[1] - w['vol']) < 2e-3 for q, w in zip(bodies, ws)), [(q, w['vol']) for q, w in zip(bodies, ws)]); print('      faces', [q[2] for q in bodies], 'curves', len(r['curves']))
                sp = await ev("blocks().reduce((t, b) => { const r = blockBody(b), own = new Map(); r.F.forEach(f => f.loops.forEach(l => l.forEach((i, k) => own.set(i + ',' + l[(k + 1) % l.length], f)))); for (const [k, f] of own) { const g = own.get(k.split(',').reverse().join()); if (g && g !== f && V3.dot(f.n, g.n) > 1 - 1e-6) t++; } return t; }, 0)"); check(f'{tag}: no lines across flat faces', sp == 0, sp)
                check(f'{tag}: DXF', not d['errors'] and len(d['comps']) == len(ws) and all(x['closed'] for x in d['comps']) and abs(sum(x['vol'] for x in d['comps']) - sum(w['vol'] for w in ws)) < 1e-2, (d['errors'][:3], [(x['name'], x['closed'], x['vol']) for x in d['comps']], [w['vol'] for w in ws]))
                pts = [q for w in ws for q in w['pts']]; lo = min(x['min'][2] for x in r['solids']); check(f'{tag}: stands at the same height', abs(lo - min(q[2] for q in pts)) < 0.6 or lo < min(q[2] for q in pts), (lo, min(q[2] for q in pts)))
            await fresh('[' + BX(1, 'a', 2, 3, 10, 6, 4, ', holes: [[[4*m,5*m],[6*m,5*m],[6*m,7*m],[4*m,7*m]]]') + ']'); await ev("(P.blocks[0] = tiltBlock(P.blocks[0], R3.turn(V3.norm([1, 2, 0]), [0, 0, 1], .4), P.blocks[0].pts[0].map(v => v / PXM).concat(0)), build3D(), 1)"); check('the block is tilted', await ev('!!P.blocks[0].tilt')); await compare('tilted')
            LEAN = lambda i, x, y, w, h, z, more: BX(i, 'a', x, y, w, h, z, ', ' + more); await fresh('[' + ','.join([LEAN(1, 0, 0, 12, 8, 13, 'lean: 0.1'), LEAN(2, 20, 0, 12, 8, 9, 'lean: [0.2, 0, -0.1, 0]'), LEAN(3, 40, 0, 12, 8, 9, "roof: { k: 'arch', r: 3, a: 0 }"), LEAN(4, 60, 0, 12, 8, 9, "lean: 0.1, roof: { k: 'sweep', r: 2, a: 0.3 }"), LEAN(5, 80, 0, 12, 8, 9, "roof: { k: 'dip', r: 2, a: Math.PI / 2 }"), LEAN(6, 0, 20, 12, 8, 10, 'lean: 0.4')]) + ']'); check('six leaning and curved blocks', await ev('blocks().length') == 6); await compare('leaning and curved')
            for fx in sorted(glob.glob(os.path.join(HERE, 'fixtures', '*.json'))):
                data = json.load(open(fx)); await pg.evaluate("d => { window.__fx = d; }", data); await ev("(async () => { if (v3d) { exit3D(); camFromPlan(); } clearSel(); load(window.__fx); build3D(); return 1; })()"); await compare(os.path.basename(fx)[3:-5])
            await b.close()
    finally: srv.terminate()
    for e in errs: print('ERROR', e)
    print(f'{len(fails)} failed, {len(errs)} errors'); sys.exit(1 if fails or errs else 0)
asyncio.run(main())
