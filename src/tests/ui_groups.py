"""Groups of layers (0.9.53): made by ticking layers, folded, switched off, faded, dragged, copied, freed and deleted as one, and
layers dragged in and out, with undo. Through the real buttons and drags. Pictures: OUT/*.png."""
import asyncio, os, subprocess, sys, time
from playwright.async_api import async_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.environ.get('SITE') or os.path.join(HERE, '..', 'dist', 'site'); PORT = int(os.environ.get('PORT') or 8973); OUT = os.environ.get('OUT') or '/tmp/gr'; PAGE = 'gr.html'
async def main():
    os.makedirs(OUT, exist_ok=True); mk = '/* ---------- Start ---------- */'; src = open(os.path.join(SITE, 'index.html')).read(); assert src.count(mk) == 1
    open(os.path.join(SITE, PAGE), 'w').write(src.replace(mk, 'window.__in = s => eval(s);\n' + mk, 1))
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(0.8); fails = []; errs = []
    def check(name, ok, got=''):
        print(('ok  ' if ok else 'FAIL') + '  ' + name + ('' if ok else '  -> ' + str(got)[:500]), flush=True); ok or fails.append(name)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            pg = await b.new_page(viewport={'width': 1106, 'height': 846}); pg.set_default_timeout(4000); pg.on('pageerror', lambda e: errs.append(str(e.stack)[:400])); m = pg.mouse
            await pg.goto(f'http://localhost:{PORT}/{PAGE}'); await pg.wait_for_timeout(1400); ev = lambda s: pg.evaluate('s => __in(s)', s); W = lambda t=220: pg.wait_for_timeout(t); shot = lambda n: pg.screenshot(path=f'{OUT}/{n}.png')
            # Five layers, a line and a block on each: L1 at the bottom, L5 on top.
            fresh = lambda in3='false': ev(f"""(async () => {{ if (wl) endWall(); if (v3d) {{ exit3D(); camFromPlan(); }} clearSel(); blkSel = faceSel = faceEd = null; S.theme = 'light'; applyTheme(); load(blank('T')); sheetsOpen = true; V.z = 1.6; V.x = 200; V.y = 200;
              P.sheets = [1, 2, 3, 4, 5].map(i => ({{ id: 'l' + i, name: 'L' + i, height: 0, visible: true, strokes: [preciseStroke({{ type: 'rect', pts: [[i * 96, 0], [i * 96 + 72, 96]] }})] }})); P.active = 'l5'; P.groups = [];
              P.blocks = P.sheets.map((s, i) => ({{ id: 'b' + (i + 1), sheet: s.id, src: 'x', free: true, clean: true, fit: true, h: 4, name: 'B' + (i + 1), pts: [[i * 96 + 96, 0], [i * 96 + 168, 0], [i * 96 + 168, 96], [i * 96 + 96, 96]] }})); H = []; F = []; renderAll(); renderAreas(); need(); build3D(); if ({in3}) {{ await enter3D(); build3D(); }} return 1; }})()""")
            async def st(): return await ev("({ o: P.sheets.map(s => s.name + (s.group ? ':' + groupOf(s).name.replace('Group ', 'G') : '')).join(' '), v: P.sheets.map(s => +s.visible).join(''), g: (P.groups || []).length, h: H.length, a: activeSheet().name, bl: T ? T.gBlocks.children.filter(o => o.userData.kind === 'block').length : 0 })")
            rows = lambda: ev("[...document.querySelectorAll('#sheets .lrow')].map(o => (o.classList.contains('in') ? '  ' : '') + o.querySelector('.nm').textContent)")
            async def act(a, v=None): await pg.click(f'[data-act={a}]' + (f'[data-v="{v}"]' if v else '')); await W()
            gid = lambda n='Group 1': ev(f"(P.groups.find(g => g.name === '{n}') || {{}}).id")
            async def drag(name, to, dx=0, up=True):   # by the grip of a row, to where another row is now: + below its middle, - above it
                q = await ev(f"(() => {{ const r = n => [...document.querySelectorAll('#sheets .lrow')].find(o => o.querySelector('.nm').textContent.startsWith(n)), a = r('{name}').querySelector('.lgrip').getBoundingClientRect(), b = r('{to[1:]}').getBoundingClientRect(); return [a.left + 18, a.top + a.height / 2, b.top + b.height / 2]; }})()")
                s = 1 if q[2] > q[1] else -1; off = {'+': 3, '-': -3}[to[0]]; y = q[2] + off
                await m.move(q[0], q[1]); await m.down(); await m.move(q[0], q[1] + 4 * s)
                for i in range(1, 9): await m.move(q[0] + dx * i / 8, q[1] + (y - q[1]) * i / 8)
                if up: await m.up(); await W(320)
            async def group(*n):
                await act('gpick'); on = await ev('[...pickRows]')
                for k in set(on) ^ set(n): await act('lpick', k)
                await act('gmake')
            for D3 in ('false', 'true'):
                T = '3D: ' if D3 == 'true' else 'plan: '; await fresh(D3); await W(500)
                # 1. Made by ticking
                await act('gpick'); check(T + 'the current layer is ticked to start with', await ev("[...pickRows].join()") == 'l5'); await act('lpick', 'l5'); check(T + 'nothing ticked, nothing to make', await pg.is_disabled('[data-act=gmake]')); await act('lpick', 'l2'); await act('lpick', 'l4'); await shot('1-tick'); check(T + 'it counts them', 'Group 2 layers' in await pg.inner_text('.lfoot')); await act('gmake')
                s = await st(); check(T + 'L2 and L4 lie together in a group', s['o'] == 'L1 L3 L2:G1 L4:G1 L5' and s['g'] == 1 and s['h'] == 1, s); check(T + 'the list shows it', await rows() == ['L5', 'Group 1', '  L4', '  L2', 'L3', 'L1'], await rows()); await shot('2-group')
                await ev('undo()'); s = await st(); check(T + 'undo', s['o'] == 'L1 L2 L3 L4 L5' and s['g'] == 0, s); await ev('redo()'); s = await st(); check(T + 'redo', s['o'] == 'L1 L3 L2:G1 L4:G1 L5' and s['g'] == 1, s); G = await gid()
                # 2. Folded, off, faded
                await act('gfold', G); check(T + 'folded: one row', await rows() == ['L5', 'Group 1', 'L3', 'L1'], await rows()); await act('gfold', G)
                await act('eye', 'l2'); await act('geye', G); s = await st(); check(T + 'the group off: both layers off', s['v'] == '11001' and s['bl'] == 3, s); await shot('3-off'); await act('geye', G); s = await st(); check(T + 'on again: each as it was', s['v'] == '11011' and s['bl'] == 4, s); await act('eye', 'l2')
                await act('geye', G); await act('eye', 'l4'); s = await st(); check(T + 'a layer switched while its group is off', s['v'] == '11001'); await act('geye', G); s = await st(); check(T + 'shows when the group comes on', s['v'] == '11101', s); await act('eye', 'l4')
                await act('fade', G); await ev("(() => { const r = document.querySelector('[data-op]'); r.value = 50; r.dispatchEvent(new Event('input')); return 1; })()"); check(T + 'fade: 50% on all of it, on top of their own', await ev("(P.sheets[2].op = .5, fadeBlocks(), [opOf(P.sheets[2]), opOf(P.sheets[3]), opOf(P.sheets[4]), T.gBlocks.children.filter(o => o.userData.kind === 'block').map(o => +o.material.opacity.toFixed(3)).join()])") == [.25, .5, 1, '1,0.25,1,0.5,1'] or await ev("[opOf(P.sheets[2]), opOf(P.sheets[3])]") == [.25, .5], await ev("T.gBlocks.children.filter(o => o.userData.kind === 'block').map(o => o.material.opacity).join()"))
                await shot('4-fade'); await ev("(delete P.sheets[2].op, delete P.groups[0].op, fadeRow = null, renderSheets(), fadeBlocks(), 1)")
                # 3. Drawing on a layer of a group that is off puts it back on
                await ev("(P.active = 'l4', renderSheets(), 1)"); await act('geye', G); await ev('(wakeLayer(), 1)'); s = await st(); check(T + 'woken: the group is on', s['v'] == '11111', s)
                # 4. Layers dragged in and out
                await drag('L5', '-L4', up=False); check(T + 'while over the group the row steps in', await ev("document.querySelector('.lrow.drag').classList.contains('in')")); await shot('5-drag'); await m.up(); await W(320); s = await st(); check(T + 'dropped among its layers: it is in the group', s['o'] == 'L1 L3 L2:G1 L5:G1 L4:G1' or s['o'] == 'L1 L3 L2:G1 L4:G1 L5:G1', s)
                await ev('undo()'); s = await st(); check(T + 'undo takes it out', s['o'] == 'L1 L3 L2:G1 L4:G1 L5', s)
                await drag('L4', '-Group 1'); s = await st(); check(T + 'dragged over the top: out of the group', s['o'] in ('L1 L3 L2:G1 L4 L5',), s); await ev('undo()')
                await drag('L2', '+L2', dx=-40); s = await st(); check(T + 'the last one moved to the left: out, in the same place', s['o'] == 'L1 L3 L2 L4:G1 L5', s); await drag('L2', '+L2', dx=40); s = await st(); check(T + 'and to the right: in again', s['o'] == 'L1 L3 L2:G1 L4:G1 L5', s)
                await drag('L4', '+L2'); s = await st(); check(T + 'changing places inside keeps both in', s['o'] == 'L1 L3 L4:G1 L2:G1 L5', s); await ev('undo()')
                h = (await st())['h']; await drag('L3', '-L3'); check(T + 'put back where it was: no step', (await st())['h'] == h)
                # into a group that is off
                await act('geye', G); await drag('L5', '-L4'); s = await st(); check(T + 'dragged into a group that is off, it goes off', s['v'] == '11000', s); await ev('undo()'); s = await st(); check(T + 'and undo brings it back on', s['v'] == '11001' and s['o'].endswith(' L5'), s); await act('geye', G)
                # 5. The whole group dragged, past another group
                await group('l1', 'l3'); s = await st(); check(T + 'a second group', s['o'] == 'L1:G2 L3:G2 L2:G1 L4:G1 L5', s); await shot('6-two'); await drag('Group 1', '+Group 2', up=False); await shot('7-drag-group'); check(T + 'while a group is held the others are folded', await ev("[...document.querySelectorAll('.lrow')].filter(o => o.style.display !== 'none').length") == 3); await m.up(); await W(350); s = await st(); check(T + 'it goes under the other, whole', s['o'] == 'L2:G1 L4:G1 L1:G2 L3:G2 L5', s); check(T + 'and opens again', await rows() == ['L5', 'Group 2', '  L3', '  L1', 'Group 1', '  L4', '  L2'], await rows()); await ev('undo()'); s = await st(); check(T + 'undo of the drag', s['o'] == 'L1:G2 L3:G2 L2:G1 L4:G1 L5', s)
                # 6. Its menu
                await act('sheetMenu', G); await shot('8-menu'); await act('gdup', G); s = await st(); check(T + 'duplicated with everything on it', s['o'] == 'L1:G2 L3:G2 L2:G1 L4:G1 L2 copy:G1 copy L4 copy:G1 copy L5' and s['bl'] == 7 and s['g'] == 3, s); await ev('undo()'); s = await st(); check(T + 'undo of the copy', s['o'] == 'L1:G2 L3:G2 L2:G1 L4:G1 L5' and s['bl'] == 5 and s['g'] == 2, s)
                await act('sheetMenu', 'l2'); await act('gout', 'l2'); s = await st(); check(T + 'one layer taken out from its menu', s['o'] == 'L1:G2 L3:G2 L4:G1 L2 L5', s); await ev('undo()')
                await act('sheetMenu', G); await act('gfree', G); s = await st(); check(T + 'ungrouped: the layers stay', s['o'] == 'L1:G2 L3:G2 L2 L4 L5' and s['g'] == 1, s); await ev('undo()')
                await act('sheetMenu', G); await act('gdel', G); await pg.click('[data-dlg=ok]'); await W(300); s = await st(); check(T + 'deleted with its layers', s['o'] == 'L1:G2 L3:G2 L5' and s['bl'] == 3 and s['g'] == 1, s); await ev('undo()'); s = await st(); check(T + 'undo brings it all back', s['o'] == 'L1:G2 L3:G2 L2:G1 L4:G1 L5' and s['bl'] == 5 and s['g'] == 2, s)
                await act('sheetMenu', G); await act('shRename', G); await pg.fill('.modal.open input, [data-dlg] input, dialog input', 'Landscape') if await pg.locator('.modal.open input').count() else await pg.keyboard.type('Landscape'); await pg.keyboard.press('Enter'); await W(300); check(T + 'renamed', 'Landscape' in ' '.join(await rows()), await rows())
                # 7. A new layer goes into the group of the current one; the last layer out ends the group
                await act('sheet', 'l4'); await act('addSheet'); s = await st(); check(T + 'a new layer joins the group you are in', 'L4:Landscape Layer 6:Landscape L5' in s['o'], s); await ev('undo()')
                # 8. Kept
                await act('gfold', G); await act('geye', G); q = await st(); await ev('saveNow()'); await W(300); await ev("(async () => { const p = await getOne('projects', P.id); load(blank('x')); load(p); if (T) build3D(); return 1; })()"); await W(300); s = await st(); check(T + 'saved with its groups, fold and switch', s['o'] == q['o'] and s['v'] == q['v'] == '11001' and await ev("P.groups.find(g => g.name === 'Landscape').folded"), (q, s)); await ev("(sheetsOpen = true, renderSheets(), 1)"); G = await gid('Landscape'); await act('geye', G); check(T + 'and comes on again', (await st())['v'] == '11111')
            # 9. An elevation and a diagram: groups still hold
            await ev("(P.active = 'l4', goElev('S'), 1)"); await W(1000); check('an elevation opens on a layer in a group', await ev('!!wl') and await ev('P.groups.length') == 2); await act('geye', G); await W(500); check('the group switched off there', await ev("(wl ? wl.real : P).sheets.map(s => +s.visible).join('')") == '11001'); await ev('(tryWall(), wakeLayer(), 1)'); await W(400); check('drawing there puts it back on', await ev("(wl ? wl.real : P).sheets.map(s => +s.visible).join('')") == '11111' and await ev("(wl ? wl.real : P).groups.length") == 2)
            await ev("((wl ? endWall() : 0), P.groups[1].op = .4, T.cam.elev = null, T.cam.th = .5, T.cam.ph = 1, build3D(), 1)"); await pg.click('#vcube [data-act=dia]'); await W(600); check('under a diagram the group keeps its fade', await ev("!!dg && opOf(dg.real.sheets[2]) === .4 || opOf(dg.real.sheets[0]) === .4")); await pg.click('[data-act=diaDone]'); await W(300)
            await ev("(S.theme = 'dark', applyTheme(), renderSheets(), 1)"); await W(300); await shot('9-dark'); check('no errors in the page', not errs, errs[:3])
    finally: srv.terminate(); os.remove(os.path.join(SITE, PAGE))
    print('all passed' if not fails else f'{len(fails)} FAILED: ' + '; '.join(fails)); sys.exit(bool(fails))
asyncio.run(main())
