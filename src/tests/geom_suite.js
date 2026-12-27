// Ideate geometry regression suite. Injected into the app page (it needs the app's own functions),
// it runs push / pull / floor / undo sequences through the same code the buttons use, and checks each
// solid against what an architect would expect: exact volumes, no tilted faces, no thin skins, no stray parts.
window.__suite = async function (only, foot) {
  const out = [], PX = PXM, THREE = T.THREE;
  const deg = Math.PI / 180;
  // Footprints in metres: square to the grid, turned 7 degrees, and hand-drawn (a quarter of a degree off).
  const FOOT = {
    square: { w: 12, dpt: 8, rot: 0 },
    turned: { w: 12, dpt: 8, rot: 7 * deg },
    hand:   { w: 12, dpt: 8, rot: 0.25 * deg },
  };
  const sheet = () => P.sheets.find(s => s.id === P.active) || P.sheets[0];
  function makeBlock(f, floors, ring) {
    const c = Math.cos(f.rot), s = Math.sin(f.rot), R = (x, y) => [(x * c - y * s) * PX, (x * s + y * c) * PX];
    // A ring given by a test is a drawn outline: the app squares those (fitFootprint), so the test does too.
    let pts = (ring || [[0, 0], [f.w, 0], [f.w, f.dpt], [0, f.dpt]]).map(q => R(q[0], q[1])); if (ring) pts = squareRing(pts, true);   // squared, but left on the test's own turn
    P.blocks = [{ id: 'tb' + Math.random().toString(36).slice(2, 7), sheet: sheet().id, src: 'test', pts, clean: true, fit: true, h: 0.1, name: 'Test block' }];
    const b = P.blocks[0]; P.blocks = [withFloors(b, floors)]; H.length = 0; F.length = 0; faceEd = null; build3D();
    return P.blocks[0];
  }
  const blk = () => blocks()[0];
  // Axes of the footprint: u along the first wall, v into the block.
  function frame(f) { const c = Math.cos(f.rot), s = Math.sin(f.rot); return { u: [c, s, 0], v: [-s, c, 0] }; }
  // Plan point (metres) on a wall: side S = south (v = 0), N, W, E; a = distance along, z = height.
  function wallPoint(f, side, a, z, out_) {
    const { u, v } = frame(f); let p, n;
    if (side === 'S') { p = V3.add(V3.mul(u, a), [0, 0, z]); n = V3.mul(v, -1); }
    if (side === 'N') { p = V3.add(V3.add(V3.mul(u, a), V3.mul(v, f.dpt)), [0, 0, z]); n = v; }
    if (side === 'W') { p = V3.add(V3.mul(v, a), [0, 0, z]); n = V3.mul(u, -1); }
    if (side === 'E') { p = V3.add(V3.add(V3.mul(u, f.w), V3.mul(v, a)), [0, 0, z]); n = u; }
    return { p: V3.add(p, V3.mul(n, out_ || 0)), n };
  }
  // Tap a face, as a finger would: a ray from outside, straight at the point.
  function tap(p, n, whole) {
    build3D();
    const mesh = T.gBlocks.children.find(o => o.userData.kind === 'block'); if (!mesh) throw new Error('no block mesh');
    mesh.updateMatrixWorld(true);
    const from = V3.add(p, V3.mul(n, 40)), rc = new THREE.Raycaster(toThree(THREE, from), toThree(THREE, V3.mul(n, -1)).normalize());
    const hits = rc.intersectObject(mesh); if (!hits.length) throw new Error('missed the face at ' + p.map(x => x.toFixed(2)));
    faceEd = null; enterFace(blk(), mesh, hits[0]);
    if (!faceEd) throw new Error('no face picked');
    if (whole) faceEd.sel = -1;
  }
  function push(d) { faceEd.before = blocks().slice(); previewDepth(d); saveFaceStep(); commitFace(); }
  // Checks on the solid.
  function measure() {
    const b = blk(); if (!b) return { gone: true };
    const s = solidOf(b), A = blockArea(b);
    if (!s) return { vol: A * b.h, tris: 12, planes: 6, fa: floorAreas(b), bad: [] };
    const hcx = solidCache.get(b.id), shown = solidTris(s, hcx && hcx.ctx), np = shown.np, vp = shown.vp, tv = shown.tv, nT = shown.nT, bad = [];   // what is drawn, films replaced by real faces
    const f = FOOT[cur], { u, v } = frame(f), axes = [u, V3.mul(u, -1), v, V3.mul(v, -1), [0, 0, 1], [0, 0, -1]];
    // A hand-drawn outline can have walls not quite square to the first: each wall's own direction counts as in line too.
    b.pts.forEach((q, i) => { const r = b.pts[(i + 1) % b.pts.length], dx = (r[0] - q[0]) / PX, dy = (r[1] - q[1]) / PX, L = Math.hypot(dx, dy); if (L < 1e-9) return;
      for (const n of [[dy / L, -dx / L, 0], [-dy / L, dx / L, 0]]) if (!axes.some(x => V3.dot(x, n) > 1 - 1e-12)) axes.push(n); });
    const P3 = i => [vp[i * np], vp[i * np + 1], vp[i * np + 2]], planes = new Map();
    let tilted = 0;
    // Judged on what is drawn: films the drawing leaves out (see solidTris) are skipped.
    for (let t = 0; t < nT; t++) {
      if (shown.drop[t]) continue;
      const a = P3(tv[t * 3]), bb = P3(tv[t * 3 + 1]), c = P3(tv[t * 3 + 2]), cr = V3.cross(V3.sub(bb, a), V3.sub(c, a)), ar = Math.hypot(...cr) / 2;
      if (ar < 1e-6) continue; const n = V3.norm(cr); // under a square millimetre: too small to see
      // Thinner than a twentieth of a millimetre: too thin to see, whatever its length.
      { const L = Math.max(Math.hypot(...V3.sub(bb, a)), Math.hypot(...V3.sub(c, a)), Math.hypot(...V3.sub(c, bb))); if (2 * ar / L < 5e-5) continue; }
      let k = -1, best = 0; axes.forEach((x, i) => { const d = V3.dot(x, n); if (d > best) { best = d; k = i; } });
      // Tilted means visibly out of line: more than a twentieth of a millimetre across the triangle.
      const dev = k < 0 ? 1 : Math.max(Math.abs(V3.dot(axes[k], V3.sub(bb, a))), Math.abs(V3.dot(axes[k], V3.sub(c, a))));
      if (best < 0.999999 && dev > 5e-5) { tilted++; if (window.__verbose) bad.push('tilt n=' + n.map(x => x.toFixed(5)) + ' at ' + a.map(x => x.toFixed(3)) + ' area ' + ar.toExponential(2)); continue; }
      if (best < 0.999999) continue;
      const off = V3.dot(axes[k], a), key = k; (planes.get(key) || planes.set(key, []).get(key)).push([off, ar]);
    }
    if (tilted) bad.push(tilted + ' tilted triangles');
    // Holes: what is drawn must close up. The triangles left out as films must not take any volume with them.
    { let v = 0; for (let t = 0; t < nT; t++) { if (shown.drop[t]) continue; const A = P3(tv[t * 3]), B = P3(tv[t * 3 + 1]), C = P3(tv[t * 3 + 2]); v += V3.dot(A, V3.cross(B, C)) / 6; }
      const v0 = s.volume(); if (Math.abs(v - v0) > 1e-3 * Math.max(1, v0) * 0.01 + 1e-3) { bad.push('hole: the drawn faces hold ' + v.toFixed(3) + ' m³ of ' + v0.toFixed(3)); if (window.__verbose) for (let t = 0; t < nT; t++) if (shown.drop[t] && shown.area[t] > 1e-4) { const A = P3(tv[t * 3]), B = P3(tv[t * 3 + 1]), C = P3(tv[t * 3 + 2]); bad.push('dropped ' + [A, B, C].map(p => p.map(x => x.toFixed(3)).join(',')).join(' / ') + ' n=' + shown.nrm[t].map(x => x.toFixed(2))); } } }
    // Thin skins: two different parallel planes closer than 5 cm.
    let nPl = 0; const detail = [];
    for (const [k, offs] of planes) {
      const o = offs.sort((x, y) => x[0] - y[0]), cl = [[o[0][0], 0]]; for (const [x, a] of o) { if (x - cl[cl.length - 1][0] > 1e-4) cl.push([x, 0]); cl[cl.length - 1][1] += a; }
      nPl += cl.length; detail.push(k + ':' + cl.map(x => x[0].toFixed(5) + '(' + x[1].toFixed(4) + 'm²)').join(','));
      planes.set(k, cl.map(x => x[0]));
      for (let i = 1; i < cl.length; i++) if (cl[i][0] - cl[i - 1][0] < 0.05) bad.push('planes ' + (cl[i][0] - cl[i - 1][0]).toFixed(4) + ' m apart');
      // opposite direction planes too
    }
    const opp = [[0, 1], [2, 3], [4, 5]];
    for (const [i, j] of opp) { const a = planes.get(i) || [], c = (planes.get(j) || []).map(x => -x); for (const x of a) for (const y of c) { const g = Math.abs(x - y); if (g > 1e-4 && g < 0.05) { bad.push('skin ' + g.toFixed(4) + ' m thick' + (window.__verbose ? ' (axis ' + i + ' at ' + x.toFixed(4) + ' vs ' + y.toFixed(4) + '; ' + detail.join(' | ') + ')' : '')); break; } } }
    // Lines drawn on the model: any that is not along a wall, a floor or the vertical is a stray line across a face.
    { const hc = solidCache.get(b.id), eg = solidEdges(THREE, s, hc && hc.ctx), ep = eg.attributes.position.array; let stray = 0;
      for (let i = 0; i < ep.length; i += 6) { const d = V3.norm([ep[i + 3] - ep[i], ep[i + 5] - ep[i + 2], ep[i + 4] - ep[i + 1]]), L = Math.hypot(ep[i + 3] - ep[i], ep[i + 4] - ep[i + 1], ep[i + 5] - ep[i + 2]);
        if (L > 0.01 && !axes.some(x => Math.abs(V3.dot(x, d)) > 0.9999)) stray++; }
      // A seam: a line drawn inside one flat face, such as the line left where a pull began on a wall it carries on.
      // Points along each drawn line are looked at: where only one flat face touches the point, the line is a seam.
      const triP = []; for (let t = 0; t < nT; t++) { if (shown.drop[t]) continue; const A = P3(tv[t * 3]), B = P3(tv[t * 3 + 1]), C = P3(tv[t * 3 + 2]), cr = V3.cross(V3.sub(B, A), V3.sub(C, A)), ar = Math.hypot(...cr) / 2; if (ar < 1e-6) continue; triP.push([A, B, C, V3.norm(cr)]); }
      const onTri = (q, [A, B, C, n]) => { if (Math.abs(V3.dot(n, V3.sub(q, A))) > 1e-4) return false; const e0 = V3.sub(B, A), e1 = V3.sub(C, A), e2 = V3.sub(q, A), d00 = V3.dot(e0, e0), d01 = V3.dot(e0, e1), d11 = V3.dot(e1, e1), d20 = V3.dot(e2, e0), d21 = V3.dot(e2, e1), den = d00 * d11 - d01 * d01; if (Math.abs(den) < 1e-18) return false; const v = (d11 * d20 - d01 * d21) / den, w = (d00 * d21 - d01 * d20) / den; return v > -1e-6 && w > -1e-6 && v + w < 1 + 1e-6; };
      let seam = 0; for (let i = 0; i < ep.length; i += 6) { const p0 = [ep[i], ep[i + 2], ep[i + 1]], p1 = [ep[i + 3], ep[i + 5], ep[i + 4]]; if (Math.hypot(...V3.sub(p1, p0)) < 0.01) continue;
        const dd = V3.norm(V3.sub(p1, p0));
        if (window.__edges) bad.push('L ' + p0.map(x => x.toFixed(3)) + '>' + p1.map(x => x.toFixed(3)));
        for (const f of [0.1, 0.3, 0.5, 0.7, 0.9]) { const q = V3.add(p0, V3.mul(V3.sub(p1, p0), f));
          // A seam if just to either side of the line, in the plane of a face it lies on, that same flat face goes on.
          const inFace = (x, n, A) => triP.some(tr => V3.dot(tr[3], n) > 0.9998 && Math.abs(V3.dot(n, V3.sub(tr[0], A))) < 1e-4 && onTri(x, tr));
          const hit = triP.find(tr => onTri(q, tr) && (() => { const w = V3.norm(V3.cross(tr[3], dd)); return inFace(V3.add(q, V3.mul(w, 1e-3)), tr[3], tr[0]) && inFace(V3.sub(q, V3.mul(w, 1e-3)), tr[3], tr[0]); })());
          if (hit) { seam++; if (window.__verbose) bad.push('seam at ' + q.map(x => x.toFixed(3))); break; } } }
      // Floor lines: none may run across a flat roof, terrace or soffit lying at its level.
      { const base = baseOf(b); for (const lv of levelsOf(b, b.h)) { const cs = (typeof floorSlice === "function" ? floorSlice : (sl, zz) => sl.slice(zz))(s, base + lv), z = base + lv;
        for (const l of cs.toPolygons()) for (let i = 0; i < l.length; i++) { const a = [l[i][0], l[i][1], z], c = [l[(i + 1) % l.length][0], l[(i + 1) % l.length][1], z], L = Math.hypot(c[0] - a[0], c[1] - a[1]); if (L < 0.01) continue;
          const m = V3.mul(V3.add(a, c), 0.5), w = [-(c[1] - a[1]) / L * 1e-3, (c[0] - a[0]) / L * 1e-3, 0], flat = q => triP.some(tr => Math.abs(tr[3][2]) > 0.9999 && onTri(q, tr));
          if (flat(V3.add(m, w)) && flat(V3.sub(m, w))) { seam++; if (window.__verbose) bad.push('floor line across a flat roof at ' + m.map(x => x.toFixed(2))); } }
        cs.delete(); } }
      eg.dispose(); if (stray) bad.push(stray + ' stray lines'); if (seam && !window.__noseam) bad.push(seam + ' seams across flat faces'); }
    const g = s.genus(); if (g < 0) bad.push('genus ' + g); // a ring of rooms (genus 1 or more) is a real shape
    // What is exported: whole flat faces that close up around the same volume, every corner on its faces.
    { const r = blockBody(b), v = bodyVolume(r), v0 = s.volume(); if (!r.closed) bad.push('export: not closed'); if (Math.abs(v - v0) > 1e-3 + v0 * 1e-5) bad.push('export: ' + v.toFixed(4) + ' m³ of ' + v0.toFixed(4));
      let far = 0; for (const f of r.F) { const d = V3.dot(f.n, r.V[f.loops[0][0]]); for (const i of f.loops.flat()) far = Math.max(far, Math.abs(V3.dot(f.n, r.V[i]) - d)); } if (far > 1e-4) bad.push('export: a face ' + (far * 1000).toFixed(2) + ' mm out of flat');
      const own = new Map(); let split = 0; r.F.forEach(f => f.loops.forEach(l => l.forEach((i, k) => own.set(i + ',' + l[(k + 1) % l.length], f)))); for (const [k, f] of own) { const [i, j] = k.split(','), g = own.get(j + ',' + i); if (g && g !== f && V3.dot(f.n, g.n) > 1 - 1e-6) split++; } if (split) bad.push('export: ' + split / 2 + ' lines across flat faces'); }
    // Separate pieces
    const parts = s.decompose(); if (parts.length !== 1) bad.push(parts.length + ' separate pieces (' + parts.map(p => p.volume().toExponential(2)).join(', ') + ' m³)'); parts.forEach(p => p.delete());
    return { vol: s.volume(), tris: nT, planes: nPl, fa: floorAreas(b), bad, detail };
  }
  const r2 = x => Math.round(x * 100) / 100;
  let cur = 'square';
  function check(name, got, exp) {
    const fails = (got.bad || []).slice();
    if (exp.vol !== undefined && Math.abs(got.vol - exp.vol) > 0.05) fails.push('volume ' + r2(got.vol) + ' expected ' + r2(exp.vol));
    if (exp.planes !== undefined && got.planes !== exp.planes) fails.push(got.planes + ' faces, expected ' + exp.planes + (window.__verbose ? ' [' + got.detail.join(' | ') + ']' : ''));
    if (exp.fa) { const fa = got.fa.map(r2); if (fa.length !== exp.fa.length || fa.some((x, i) => Math.abs(x - exp.fa[i]) > 0.05)) fails.push('floor areas ' + JSON.stringify(fa) + ' expected ' + JSON.stringify(exp.fa)); }
    if (exp.gone !== undefined && !!got.gone !== exp.gone) fails.push(got.gone ? 'block gone' : 'block still there');
    out.push({ foot: cur, name, ok: !fails.length, fails });
  }
  const FH = 4.5; // floor height in these tests
  const scen = {
    // Pull floor 3 out 3 m, then push that new face back 3 m: the plain box again.
    pull_then_flush(f) {
      makeBlock(f, 3); const A = f.w * f.dpt, w = wallPoint(f, 'S', 6, 2 * FH + 2);
      tap(w.p, w.n); push(3); check('pull floor 3 out 3 m', measure(), { vol: A * 13.5 + 12 * 3 * 4.5, fa: [96, 96, 132] });
      const w2 = wallPoint(f, 'S', 6, 2 * FH + 2, 3); tap(w2.p, w2.n); push(-3);
      check('push the new face back 3 m', measure(), { vol: A * 13.5, planes: 6, fa: [96, 96, 96] });
    },
    pull_then_past(f) {
      makeBlock(f, 3); const A = f.w * f.dpt, w = wallPoint(f, 'S', 6, 2 * FH + 2);
      tap(w.p, w.n); push(3); const w2 = wallPoint(f, 'S', 6, 2 * FH + 2, 3); tap(w2.p, w2.n); push(-5);
      check('pull out 3 m, push back 5 m', measure(), { vol: A * 13.5 - 12 * 2 * 4.5, fa: [96, 96, 72] });
    },
    push_then_back(f) {
      makeBlock(f, 3); const A = f.w * f.dpt, w = wallPoint(f, 'S', 6, FH + 2);
      tap(w.p, w.n); push(-2); check('push floor 2 in 2 m', measure(), { vol: A * 13.5 - 12 * 2 * 4.5, fa: [96, 72, 96] });
      const w2 = wallPoint(f, 'S', 6, FH + 2, -2); tap(w2.p, w2.n); push(2);
      check('pull it back out 2 m', measure(), { vol: A * 13.5, planes: 6, fa: [96, 96, 96] });
    },
    floors_after_pull(f) {
      makeBlock(f, 3); const A = f.w * f.dpt, w = wallPoint(f, 'S', 6, 2 * FH + 2);
      tap(w.p, w.n); push(3);
      setFloors(blk().id, 5, true); check('add 2 floors after pulling floor 3', measure(), { fa: [96, 96, 132, 132, 132] });
      setFloors(blk().id, 2, true); check('take floors down to 2', measure(), { vol: A * 9, planes: 6, fa: [96, 96] });
      setFloors(blk().id, 1, true); check('take floors down to 1', measure(), { vol: A * 4.5, planes: 6, fa: [96] });
      setFloors(blk().id, 3, true); check('back up to 3: the extension went with its floor', measure(), { vol: 96 * 13.5, planes: 6, fa: [96, 96, 96] });
    },
    pull_low_then_cut(f) {
      makeBlock(f, 3); const A = f.w * f.dpt, w = wallPoint(f, 'S', 6, FH + 2);
      tap(w.p, w.n); push(3); check('pull floor 2 out 3 m', measure(), { fa: [96, 132, 96] });
      setFloors(blk().id, 1, true); check('then down to 1 floor', measure(), { vol: A * 4.5, planes: 6, fa: [96] });
      setFloors(blk().id, 2, true); check('then up to 2 floors: no extension', measure(), { vol: 96 * 9, planes: 6, fa: [96, 96] });
    },
    whole_face(f) {
      makeBlock(f, 3); const A = f.w * f.dpt, w = wallPoint(f, 'E', 4, 3);
      tap(w.p, w.n, true); push(-2); check('push the whole east face in 2 m', measure(), { vol: (f.w - 2) * f.dpt * 13.5, planes: 6, fa: [80, 80, 80] });
      setFloors(blk().id, 4, true); check('then add a floor', measure(), { vol: (f.w - 2) * f.dpt * 18, planes: 6, fa: [80, 80, 80, 80] });
      const w2 = wallPoint(f, 'E', 4, 3, -2); tap(w2.p, w2.n, true); push(-12); check('push it right through', measure(), { gone: true });
    },
    two_walls(f) {
      makeBlock(f, 2); const w = wallPoint(f, 'S', 6, 2); tap(w.p, w.n); push(2);
      const e = wallPoint(f, 'E', 4, 6.5); tap(e.p, e.n); push(2);
      check('pull floor 1 south and floor 2 east', measure(), { fa: [120, 112] });
      const w2 = wallPoint(f, 'S', 6, 2, 2); tap(w2.p, w2.n); push(-2); const e2 = wallPoint(f, 'E', 4, 6.5, 2); tap(e2.p, e2.n); push(-2);
      check('push both back flush', measure(), { vol: f.w * f.dpt * 9, planes: 6, fa: [96, 96] });
    },
    roof(f) {
      makeBlock(f, 2); const { u, v } = frame(f), p = V3.add(V3.add(V3.mul(u, 6), V3.mul(v, 4)), [0, 0, 9]);
      tap(p, [0, 0, 1], true); push(-4.5); check('push the whole roof down a floor: the block is one floor now', measure(), { vol: f.w * f.dpt * 4.5, planes: 6, fa: [96] });
    },
    undo_all(f) {
      makeBlock(f, 3); const w = wallPoint(f, 'S', 6, 2 * FH + 2); tap(w.p, w.n); push(3);
      const w2 = wallPoint(f, 'S', 6, 2 * FH + 2, 3); tap(w2.p, w2.n); push(-5); setFloors(blk().id, 4, true);
      while (H.length) undo(); build3D();
      check('undo everything', measure(), { vol: f.w * f.dpt * 13.5, planes: 6, fa: [96, 96, 96] });
    },
    window_cut(f) {
      // A 3 x 2 m window drawn in the middle of floor 2, pushed in 0.4 m, then pulled out 0.6 m as a bay.
      makeBlock(f, 3); const w = wallPoint(f, 'S', 6, 6.5); tap(w.p, w.n);
      const q = faceEd.lastTap.q, r = clipToFace([[q[0] - 1.5, q[1] - 1], [q[0] + 1.5, q[1] - 1], [q[0] + 1.5, q[1] + 1], [q[0] - 1.5, q[1] + 1]]);
      faceEd.regions.push(r); faceEd.sel = faceEd.regions.length - 1; push(-0.4);
      check('window pushed in 0.4 m', measure(), { vol: f.w * f.dpt * 13.5 - 6 * 0.4, planes: 11, fa: [96, 96, 96] });
      const w2 = wallPoint(f, 'S', 6, 6.5, -0.4); tap(w2.p, w2.n, true); push(1);
      check('window face pulled out 1 m', measure(), { vol: f.w * f.dpt * 13.5 + 6 * 0.6, planes: 11 });
    },
    l_shape(f) {
      // L-shaped block; pull floor 2 of the inside-corner wall out 2 m, then push it back.
      makeBlock(f, 2, [[0, 0], [12, 0], [12, 4], [5, 4], [5, 10], [0, 10]]); const A = 12 * 4 + 5 * 6;
      const { u, v } = frame(f), p = V3.add(V3.add(V3.mul(u, 8), V3.mul(v, 4)), [0, 0, 6.5]);
      tap(p, v); push(2); check('L shape: inner wall floor 2 out 2 m', measure(), { vol: A * 9 + 7 * 2 * 4.5, fa: [A, A + 14] });
      tap(V3.add(p, V3.mul(v, 2)), v); push(-2); check('L shape: pushed back flush', measure(), { vol: A * 9, planes: 8, fa: [A, A] });
      tap(p, v, true); push(-1); check('L shape: whole inner wall in 1 m', measure(), { vol: A * 9 - 7 * 1 * 9, planes: 8 });
    },
    old_edits(f) {
      // Edits saved by older versions: a hair off true, no face outline, no height stamp.
      makeBlock(f, 3); const w = wallPoint(f, 'S', 6, 2 * FH + 2); tap(w.p, w.n); push(3);
      const w2 = wallPoint(f, 'S', 6, 2 * FH + 2, 3); tap(w2.p, w2.n); push(-5);
      const jig = x => x + (Math.random() - 0.5) * 6e-5;
      P.blocks = blocks().map(b => Object.assign({}, b, { ops: b.ops.map(o => ({ id: o.id, U: V3.norm(o.U.map(jig)), V: o.V.map(jig), N: V3.norm(o.N.map(x => x + (Math.random() - 0.5) * 4e-5)), o: o.o.map(jig), top: o.top, poly: o.poly.map(l => l.map(q => q.map(jig))), d: o.d })) }));
      check('older, slightly-off edits come out clean', measure(), { vol: f.w * f.dpt * 13.5 - 12 * 2 * 4.5, fa: [96, 96, 72] });
      setFloors(blk().id, 4, true); check('then add a floor', measure(), { fa: [96, 96, 72, 72] });
    },
    mixed_floors(f) {
      // Ground floor 6 m, then 3.5 m floors; pull the top floor out, add one, take two away.
      makeBlock(f, 1); P.blocks = [withStack(blk(), [{ name: 'Ground', h: 6, n: 1, use: '' }, { name: 'Typical', h: 3.5, n: 2, use: '', rep: true }])]; build3D();
      const w = wallPoint(f, 'S', 6, 11); tap(w.p, w.n); push(2);
      check('mixed heights: top floor out 2 m', measure(), { vol: f.w * f.dpt * 13 + 12 * 2 * 3.5, fa: [96, 96, 120] });
      setFloors(blk().id, 4, true); check('mixed heights: add a floor', measure(), { fa: [96, 96, 120, 120] });
      setFloors(blk().id, 2, true); check('mixed heights: down to 2', measure(), { vol: f.w * f.dpt * 9.5, planes: 6, fa: [96, 96] });
    },
    speed(f) {
      makeBlock(f, 4); for (let i = 0; i < 4; i++) { const w = wallPoint(f, i % 2 ? 'E' : 'S', 3, i * 4.5 + 2); tap(w.p, w.n); push(i % 2 ? -1 : 1.5); }
      const b = blk(); const t0 = performance.now(); solidCache.delete(b.id); solidOf(b); const ms = performance.now() - t0;
      check('rebuild with 4 edits takes ' + Math.round(ms) + ' ms', Object.assign(measure(), { bad: ms > 150 ? ['too slow: ' + Math.round(ms) + ' ms'] : [] }), {});
    },
    fuzz(f) {
      // Random taps, pushes, pulls and floor changes on random walls, floors and the roof. No expected volume:
      // the shape must simply stay clean (square to the block, no films, no stray lines, one piece).
      let seed = 7 + f.rot * 1000; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
      for (let run = 0; run < (window.__fuzzRuns || 6); run++) {
        const nf0 = 3 + Math.floor(rnd() * 3); makeBlock(f, nf0); const log = ['start ' + nf0 + ' floors'], steps = [];
        for (let step = 0; step < 7; step++) {
          const b = blk(); if (!b) break; const r = rnd();
          try {
            if (r < 0.15) { const n = Math.max(1, floorsOf(b) + (rnd() < 0.5 ? -1 : 1) * (1 + Math.floor(rnd() * 2))); setFloors(b.id, n, true); steps.push({ floors: n }); log.push('floors ' + n); }
            else {
              // Aim at a point on the current solid: cast from outside towards the block's middle.
              const sides = ['S', 'N', 'E', 'W', 'R'], sd = sides[Math.floor(rnd() * 5)], z = rnd() * b.h * 0.95 + 0.2, a1 = rnd(), a2 = rnd();
              const whole = rnd() < 0.3, d = Math.round((rnd() * 6 - 3) * 10) / 10 || 1;
              doStep({ sd, z, a1, a2, whole, d }); steps.push({ sd, z, a1, a2, whole, d }); log.push(sd + (whole ? ' whole ' : ' floor@' + z.toFixed(1) + ' ') + d);
            }
          } catch (e) { log.push('error ' + e.message); }
          const m = measure(); if (m.gone) break;
          if (m.bad.length) { out.push({ foot: cur, name: 'fuzz run ' + run + ': ' + log.join(', '), ok: false, fails: m.bad, replay: { foot: cur, nf0, steps } }); break; }
        }
      }
      check('fuzz: 6 random runs of 7 steps', { bad: [], fa: [], vol: 0 }, {});
      function doStep({ sd, z, a1, a2, whole, d, floors }) {
              const b = blk(); if (floors) { setFloors(b.id, floors, true); return; }
              let p, n; if (sd === 'R') { const { u, v } = frame(f); p = V3.add(V3.add(V3.mul(u, 1 + a1 * 10), V3.mul(v, 1 + a2 * 6)), [0, 0, b.h + 30]); n = [0, 0, 1]; }
              else { const w = wallPoint(f, sd, 1 + a1 * ((sd === 'S' || sd === 'N') ? 10 : 6), z, 8); p = w.p; n = w.n; }
              build3D(); const mesh = T.gBlocks.children.find(o => o.userData.kind === 'block'); mesh.updateMatrixWorld(true);
              const rc = new THREE.Raycaster(toThree(THREE, V3.add(p, V3.mul(n, 30))), toThree(THREE, V3.mul(n, -1)).normalize()), hs = rc.intersectObject(mesh);
              if (!hs.length) return;
              faceEd = null; enterFace(blk(), mesh, hs[0]); if (!faceEd) return; if (whole) faceEd.sel = -1;
              push(d);
      }
      window.__doStepFor = (ff, st) => doStep(st);
    },
    replay(f) {
      // Replays one failing random run, given as window.__replay = { foot, nf0, steps }.
      const r = window.__replay; if (!r || r.foot !== cur) return; makeBlock(f, r.nf0);
      for (const st of r.steps) { window.__doStepFor(f, st); const m = measure(); if (m.bad.length) { check('replay step ' + JSON.stringify(st), m, {}); return; } }
      check('replay clean', measure(), {});
    },
    roof_twice(f) {
      // Roof pushed down twice, then floors changed: both cuts ride on the roof.
      makeBlock(f, 3); const { u, v } = frame(f), p = h => V3.add(V3.add(V3.mul(u, 6), V3.mul(v, 4)), [0, 0, h]);
      tap(p(13.5), [0, 0, 1], true); push(-1); tap(p(12.5), [0, 0, 1], true); push(-0.5);
      check('roof pushed down twice', measure(), { vol: 96 * 12, planes: 6 });
      setFloors(blk().id, 4, true); check('then a floor added', measure(), { vol: 96 * 16.5, planes: 6 });
      setFloors(blk().id, 2, true); check('then down to 2 floors', measure(), { vol: 96 * 7.5, planes: 6 });
    },
    top_floor_gone(f) {
      // AK, 22 Dec: the roof of a two-floor block pushed down a whole floor. The block is now one floor high and says
      // so; floors added after that are built and seen.
      makeBlock(f, 2); const A = f.w * f.dpt, { u, v } = frame(f), p = h => V3.add(V3.add(V3.mul(u, 6), V3.mul(v, 4)), [0, 0, h]);
      tap(p(9), [0, 0, 1], true); push(-FH);
      check('roof pushed down a whole floor: one floor left', measure(), { vol: A * FH, planes: 6, fa: [A] });
      setFloors(blk().id, 3, true); check('then 3 floors: all three are built', measure(), { vol: A * 3 * FH, planes: 6, fa: [A, A, A] });
      undo(); check('undo: back to one floor', measure(), { vol: A * FH, fa: [A] });
    },
    top_floor_gone_side(f) {
      // The same done from the side: the top floor's band pushed back right through the block.
      makeBlock(f, 2); const A = f.w * f.dpt, w = wallPoint(f, 'S', 6, FH + 2); tap(w.p, w.n); push(-f.dpt);
      check('top floor pushed back through: one floor left', measure(), { vol: A * FH, planes: 6, fa: [A] });
      setFloors(blk().id, 3, true); check('then 3 floors: all three are built', measure(), { vol: A * 3 * FH, planes: 6, fa: [A, A, A] });
    },
    old_model_floors(f) {
      // A block saved by 0.8.3 with its top floor emptied by a roof push: asking for 3 floors builds all three.
      makeBlock(f, 2); const A = f.w * f.dpt, { u, v } = frame(f), p = h => V3.add(V3.add(V3.mul(u, 6), V3.mul(v, 4)), [0, 0, h]);
      tap(p(9), [0, 0, 1], true); previewDepth(-FH); faceEd = null;   // the edit as 0.8.3 left it: not trimmed
      setFloors(blk().id, 3, true); check('an old emptied top floor: 3 floors all built', measure(), { vol: A * 3 * FH, fa: [A, A, A] });
    },
    cantilever_after_trim(f) {
      // AK, 22 Dec (second picture): top floor pushed back through, floors added back to 3, then the new top floor
      // pulled out east 6 m. The walls the pull continues must stay one clean face each, with no seam where it began.
      makeBlock(f, 2); const A = f.w * f.dpt, w = wallPoint(f, 'S', 6, FH + 2); tap(w.p, w.n); push(-f.dpt);
      setFloors(blk().id, 3, true);
      const e = wallPoint(f, 'E', 4, 2 * FH + 2); tap(e.p, e.n); push(6);
      check('top floor pulled out 6 m: no seam on the walls it continues', measure(), { vol: A * 3 * FH + 6 * f.dpt * FH, planes: 8, fa: [A, A, A + 6 * f.dpt] });
    },
    cantilever_ak(f) {
      // As near AK's own steps as the suite can get: a narrow, slightly hand-drawn block of 2 floors; floor 2 pushed
      // back past the far wall in 0.8.3 (so left untrimmed); floors set to 3 in 0.8.4; the new top floor pulled out
      // north 9.4 m by dragging.
      const ring = [[0, 0], [5.02, 0], [5.0, 7.31], [-0.01, 7.3]];
      makeBlock(f, 2, ring); const g = Object.assign({}, f, { w: 5, dpt: 7.305 });
      const w = wallPoint(g, 'S', 2.5, FH + 2); tap(w.p, w.n); faceEd.before = blocks().slice(); previewDepth(-9.7); faceEd = null;
      setFloors(blk().id, 3, true);
      check('narrow block: 3 floors all built after the old push', measure(), { vol: polyAreaM2(blk().pts) * 3 * FH });
      const n = wallPoint(g, 'N', 2.5, 2 * FH + 2); tap(n.p, n.n); faceEd.before = blocks().slice();
      for (const d of [1.3, 4.6, 7.9, 9.4]) previewDepth(d); saveFaceStep(); commitFace();
      check('narrow block: top floor pulled north 9.4 m, walls stay whole', measure(), { planes: 8 });
    },
    pull_skewed(f) {
      // A hand-drawn block whose corners are not quite square: its top floor pulled out north. The east and west walls
      // carry on, one face each: no seam where the pull began (AK's circled line).
      makeBlock(f, 3, [[0, 0], [5.02, 0], [5.0, 7.31], [-0.01, 7.3]]); const g = Object.assign({}, f, { w: 5, dpt: 7.305 });
      const n = wallPoint(g, 'N', 2.5, 2 * FH + 2); tap(n.p, n.n); push(9.4);
      check('top floor of a hand-drawn block pulled out: no seam', measure(), { planes: 8 });
    },
    ak_file(f) {
      // AK's own model, 22 Dec ("Concept study"): loaded as saved, it must be clean.
      const pj = window.__akfile; if (!pj || cur !== 'square') return;
      P.blocks = pj.blocks.map(b => Object.assign({}, b, { sheet: sheet().id })); H.length = 0; build3D();
      check("AK's Concept study as saved", measure(), {});
    },
    ak_u(f) {
      // AK, 22 Dec (fifth picture): the U-shaped block of his second Concept study, drawn by hand with its end wall
      // 1.45° off square. The end of the top floor pushed back 1.7 m, then the whole south side of the top floor pushed
      // back 0.7 m, left a thin fin and a notch at the corner. Loaded as the app loads it (outline squared, edits carried
      // with their walls), it must be clean and square: every wall at 90°.
      const pj = window.__akfileU; if (!pj || cur !== 'square') return;
      const bs = pj.blocks.map(b => squareBlock(Object.assign({}, b, { sheet: sheet().id })));
      for (const b of bs) {
        P.blocks = [b]; H.length = 0; faceEd = null; build3D();
        const sq = b.pts.every((q, i) => { const r = b.pts[(i + 1) % b.pts.length], t = b.pts[(i + 2) % b.pts.length], d1 = [r[0] - q[0], r[1] - q[1]], d2 = [t[0] - r[0], t[1] - r[1]]; return Math.abs(d1[0] * d2[0] + d1[1] * d2[1]) / (Math.hypot(...d1) * Math.hypot(...d2)) < 1e-9; });
        const m = measure(); if (!sq) m.bad = (m.bad || []).concat(['outline not square']);
        check(b.name + ' (' + b.pts.length + ' corners, ' + (b.ops || []).length + ' edits)', m, {});
      }
    },
    courtyard(f) {
      // 0.9.4: a block drawn as the ring between two shapes (a 4 x 2 m courtyard in the 12 x 8 m block). Its solid keeps
      // the hole through every edit, and the hole stays open.
      const c = Math.cos(f.rot), s = Math.sin(f.rot), R = (x, y) => [(x * c - y * s) * PX, (x * s + y * c) * PX], hole = [[4, 3], [8, 3], [8, 5], [4, 5]].map(q => R(...q)), area = 12 * 8 - 8;
      const ring = () => { makeBlock(f, 2); P.blocks = [Object.assign({}, blk(), { holes: [hole] })]; build3D(); };
      ring(); { const w = wallPoint(f, 'N', 6, FH + 2); tap(w.p, w.n); push(0.01); }
      check('courtyard block, two floors', measure(), { vol: area * 2 * FH, fa: [area, area] });
      ring(); { const w = wallPoint(f, 'N', 6, FH + 2); tap(w.p, w.n, true); push(2); }
      check('courtyard block, north wall pulled out 2 m', measure(), { vol: (area + 24) * 2 * FH, fa: [area + 24, area + 24] });
      ring(); { const w = wallPoint(f, 'S', 6, FH + 2); tap(w.p, w.n); push(-1); }
      check('courtyard block, top floor south wall back 1 m', measure(), { vol: area * 2 * FH - 12 * FH, fa: [area, area - 12] });
    },
    square_outlines(f) {
      // Outlines are squared: a right angle drawn a little off becomes exact; a wall drawn at a real angle keeps it.
      if (cur !== 'square') return; const px = q => q.map(p => [p[0] * PX, p[1] * PX]);
      const sq = pts => pts.every((q, i) => { const r = pts[(i + 1) % pts.length], t = pts[(i + 2) % pts.length], d1 = [r[0] - q[0], r[1] - q[1]], d2 = [t[0] - r[0], t[1] - r[1]], c = (d1[0] * d2[0] + d1[1] * d2[1]) / (Math.hypot(...d1) * Math.hypot(...d2)); return Math.abs(c) < 1e-9 || Math.abs(Math.abs(c) - 1) < 1e-9; });
      const u = squareRing(px([[-17.54, 19.46], [-17.62, 22.41], [-23.59, 22.41], [-23.59, 11.45], [-17.67, 11.45], [-17.67, 14.40], [-20.58, 14.40], [-20.58, 19.49]]));
      check('a hand-drawn U is made square', { bad: sq(u) ? [] : ['not square: ' + JSON.stringify(u)] }, {});
      const tri = px([[0, 0], [10, 0], [10, 6], [4, 6]]), t2 = squareRing(tri), a = t2[3], b = t2[0];
      check('a wall drawn at a real angle keeps it', { bad: Math.abs(Math.atan2(a[1] - b[1], a[0] - b[0]) - Math.atan2(6, 4)) < 1e-6 ? [] : ['angle changed'] }, {});
      // AK's edits redone on the squared U: end of the top floor back 1.7 m, then the south side back 0.7 m. Clean.
      makeBlock(f, 1, [[-17.54, 19.46], [-17.62, 22.41], [-23.59, 22.41], [-23.59, 11.45], [-17.67, 11.45], [-17.67, 14.40], [-20.58, 14.40], [-20.58, 19.49]]);
      P.blocks = [withStack(blk(), [{ name: 'Ground', h: 2, n: 1, use: '' }, { name: 'Upper', h: 1.5, n: 1, use: '', rep: true }])]; build3D();
      const e = blk().pts.map(q => [q[0] / PX, q[1] / PX]), mid = (p, q, z) => [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, z];
      tap(mid(e[0], e[1], 2.75), [1, 0, 0]); push(-1.7); tap([-21.5, e[1][1], 2.75], [0, 1, 0]); push(-0.7);
      check('the U: end of the top floor back, then the south side back', measure(), {});
    },
    ak_pull_hole(f) {
      // AK, 22 Dec (fourth picture): in his Concept study, the ground floor's east wall pulled out under the floor-2
      // extension. 0.8.6 left a hole in the underside it meets.
      const pj = window.__akfile; if (!pj || cur !== 'square') return;
      P.blocks = pj.blocks.map(b => Object.assign({}, b, { sheet: sheet().id })); H.length = 0; faceEd = null; build3D();
      tap([-5, -3.7, 1.5], [1, 0, 0]); push(2); check('ground floor pulled out east under the extension: no hole', measure(), {});
    },
    ak_faces(f) {
      // AK's Concept study, every face pushed and pulled, a floor or the whole face at a time: each result must be clean.
      const pj = window.__akfile; if (!pj || cur !== 'square') return;
      const load = () => { P.blocks = pj.blocks.map(b => Object.assign({}, b, { sheet: sheet().id })); H.length = 0; faceEd = null; build3D(); };
      load(); const s0 = solidOf(blk()), m = s0.getMesh(), np = m.numProp, vp = m.vertProperties, tv = m.triVerts, P3 = i => [vp[i * np], vp[i * np + 1], vp[i * np + 2]], groups = new Map();
      for (let t = 0; t < tv.length / 3; t++) { const A = P3(tv[t * 3]), B = P3(tv[t * 3 + 1]), C = P3(tv[t * 3 + 2]), cr = V3.cross(V3.sub(B, A), V3.sub(C, A)), ar = Math.hypot(...cr) / 2; if (ar < 0.5) continue;
        const n = V3.norm(cr), k = n.map(x => Math.round(x * 1000)).join(',') + '|' + Math.round(V3.dot(n, A) * 1000); const g = groups.get(k); if (!g || g.ar < ar) groups.set(k, { ar, n, p: V3.mul(V3.add(V3.add(A, B), C), 1 / 3) }); }
      for (const g of groups.values()) for (const d of [2, -1]) for (const whole of [false, true]) {
        load(); const nm = 'face n=' + g.n.map(x => x.toFixed(0)) + ' at ' + g.p.map(x => x.toFixed(1)) + (whole ? ' whole' : ' floor') + ' ' + d;
        try { tap(g.p, g.n, whole); push(d); } catch (e) { continue; }
        check(nm, measure(), {});
      }
    },
    terrace_join(f) {
      // AK, 22 Dec (third picture): a terrace made of two roofs at the same level, the top of a pulled-out floor and the
      // roof left where the floor above was pushed back. It must read as one flat terrace, with no line where they meet.
      for (const [order, skew] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {
        const ring = skew ? [[0, 0], [12.02, 0], [12.0, 8.01], [-0.01, 8.0]] : null; makeBlock(f, 3, ring); const g = skew ? Object.assign({}, f, { dpt: 8.005 }) : f;
        const pull = () => { const w = wallPoint(g, 'N', 6, FH + 2); tap(w.p, w.n); push(5); };
        const back = () => { const w = wallPoint(g, 'N', 6, 2 * FH + 2); tap(w.p, w.n); push(-3); };
        if (order) { back(); pull(); } else { pull(); back(); }
        check('terrace of two roofs, ' + (order ? 'pushed back first' : 'pulled out first') + (skew ? ', hand-drawn' : ''), measure(), { planes: 10 });
      }
    },
    cantilever(f) {
      // The same pull on a block that was never trimmed.
      makeBlock(f, 3); const A = f.w * f.dpt, e = wallPoint(f, 'E', 4, 2 * FH + 2); tap(e.p, e.n); push(6);
      check('top floor pulled out 6 m', measure(), { vol: A * 3 * FH + 6 * f.dpt * FH, planes: 8, fa: [A, A, A + 6 * f.dpt] });
    },
    roof_part_floor(f) {
      // Not a whole floor: the roof pushed down 2 m stays an edit, and the block keeps its two floors.
      makeBlock(f, 2); const A = f.w * f.dpt, { u, v } = frame(f), p = h => V3.add(V3.add(V3.mul(u, 6), V3.mul(v, 4)), [0, 0, h]);
      tap(p(9), [0, 0, 1], true); push(-2);
      check('roof down 2 m: still two floors', measure(), { vol: A * (2 * FH - 2), planes: 6, fa: [A, A] });
    },
    move_turn(f) {
      // A block with a pulled floor, a recess and a roof cut, moved 7.5 m and turned 30°: same volume, same floor
      // areas, still clean and square to its own (turned) walls.
      makeBlock(f, 3); const w = wallPoint(f, 'S', 6, 2 * FH + 2); tap(w.p, w.n); push(3);
      const e = wallPoint(f, 'E', 4, 2); tap(e.p, e.n); push(-1.5);
      const { u, v } = frame(f); tap(V3.add(V3.add(V3.mul(u, 3), V3.mul(v, 4)), [0, 0, 13.5]), [0, 0, 1], true); push(-1);
      const m0 = measure(), b0 = blk();
      for (const [deg, dx, dy] of [[30, 7.5, -2], [-45, 0, 0], [90, 3, 3]]) {
        const th = deg * Math.PI / 180, c = Math.cos(th), sn = Math.sin(th), pv = [6 * PX, 4 * PX];
        const m = { a: c, b: sn, c: -sn, d: c, e: pv[0] - c * pv[0] + sn * pv[1] + dx * PX, f: pv[1] - sn * pv[0] - c * pv[1] + dy * PX };
        P.blocks = [mapBlock(b0, m)]; build3D();
        const saved = FOOT[cur]; FOOT[cur] = Object.assign({}, saved, { rot: saved.rot + th });
        const m1 = measure(); FOOT[cur] = saved;
        check('moved and turned ' + deg + '°', m1, { vol: m0.vol, fa: m0.fa.map(x => Math.round(x * 100) / 100) });
      }
    },
    // Scaled and mirrored in plan: floors stay as high as they were, areas and volumes go with the square of the size.
    scaled_and_flipped(f) {
      const c = Math.cos(f.rot), s = Math.sin(f.rot);
      for (const [name, m, k, rot] of [
        ['scaled to 1.5', { a: 1.5, b: 0, c: 0, d: 1.5, e: 40, f: -25 }, 1.5, f.rot],
        ['scaled to 0.5', { a: 0.5, b: 0, c: 0, d: 0.5, e: 0, f: 0 }, 0.5, f.rot],
        ['flipped left to right', { a: -1, b: 0, c: 0, d: 1, e: 300, f: 0 }, 1, -f.rot],
        ['flipped top to bottom', { a: 1, b: 0, c: 0, d: -1, e: 0, f: 90 }, 1, -f.rot],
        ['flipped along its own wall', { a: c * c - s * s, b: 2 * c * s, c: 2 * c * s, d: s * s - c * c, e: 0, f: 0 }, 1, f.rot]]) {
        makeBlock(f, 3); let w = wallPoint(f, 'S', 3, 2 * FH + 2); tap(w.p, w.n); push(3);
        w = wallPoint(f, 'E', 4, 2); tap(w.p, w.n); push(-2); const m0 = measure(), kk = k * k;
        P.blocks = [mapBlock(blk(), m)]; solidCache.clear && solidCache.clear(); build3D();
        const saved = FOOT[cur]; FOOT[cur] = Object.assign({}, saved, { rot }); const m1 = measure(); FOOT[cur] = saved;
        check('pulled and pushed, then ' + name, m1, { vol: m0.vol * kk, planes: m0.planes, fa: m0.fa.map(x => x * kk) });
      }
    },
    // 0.9.36: drawing on faces. A window pushed in, a door cut right through, a bay pulled out; a round recess and a round shaft.
    face_shapes(f) {
      const A = f.w * f.dpt, V = A * 3 * FH, { u, v } = frame(f), roof = (a, b) => V3.add(V3.add(V3.mul(u, a), V3.mul(v, b)), [0, 0, 3 * FH]);
      const draw = (tool, a, b) => { faceEd.tool = tool; faceDrawn({ a, b }); }, q = (a, z) => { const L = faceEd.loops.flat(); return [Math.min(...L.map(k => k[0])) + a, Math.min(...L.map(k => k[1])) + z]; };
      const go = d => { faceEd.before = blocks().slice(); previewDepth(d); saveFaceStep(); commitFace(); };
      for (const side of ['S', 'E']) {
        const start = () => { makeBlock(f, 3); const w = wallPoint(f, side, 4, 2); tap(w.p, w.n, true); };
        start(); draw('rect', q(2, 1), q(5, 3)); go(-0.5); check('window in the ' + side + ' wall, half a metre deep', measure(), { vol: V - 3, planes: 11 });
        start(); draw('rect', q(2, 0), q(4, 2.5)); go(side === 'S' ? -f.dpt - 0.5 : -f.w - 0.5); check('door right through from ' + side, measure(), { vol: V - 5 * (side === 'S' ? f.dpt : f.w) });
        start(); draw('rect', q(2, 4), q(5, 8)); go(1.5); check('bay on the ' + side + ' wall', measure(), { vol: V + 18, planes: 11 });
      }
      const ring = r => 32 * r * r * Math.sin(2 * Math.PI / 64), round = m => { m.bad = m.bad.filter(x => !/tilted|^128 stray/.test(x)); return m; };   // the sides of a circle face every way; its two rims are its only lines
      makeBlock(f, 3); tap(roof(6, 4), [0, 0, 1], true); draw('circle', q(6, 4), q(8, 4)); if (faceEd.sel < 0 || !faceEd.regions[faceEd.sel].round) throw new Error('no circle'); go(-3); check('round recess in the roof', round(measure()), { vol: V - ring(2) * 3 });
      makeBlock(f, 3); tap(roof(6, 4), [0, 0, 1], true); draw('circle', q(6, 4), q(8, 4)); go(-3 * FH - 0.5); check('round shaft right through', round(measure()), { vol: V - ring(2) * 3 * FH, fa: [A - ring(2), A - ring(2), A - ring(2)] });
      { const w = wallPoint(f, 'S', 9, 2 * FH + 2); tap(w.p, w.n); go(2); check('and the top floor pulled out after it', round(measure()), { vol: V - ring(2) * 3 * FH + f.w * 2 * FH }); }
    },
    // One opening repeated over a wall, and columns around a roof: one edit, exact, and still editable afterwards.
    face_repeat(f) {
      const A = f.w * f.dpt, V = A * 3 * FH, { u, v } = frame(f), q = (a, z) => { const L = faceEd.loops.flat(); return [Math.min(...L.map(k => k[0])) + a, Math.min(...L.map(k => k[1])) + z]; };
      const set = (tool, a, b, how) => { faceEd.tool = tool; faceDrawn({ a, b }); startFaceRepeat(); Object.assign(tf, how(tf)); liveFaceRepeat(); endTf(true); return faceEd.regions[faceEd.sel]; }, go = d => { faceEd.before = blocks().slice(); previewDepth(d); saveFaceStep(); };
      const wall = side => { makeBlock(f, 3); const w = wallPoint(f, side, 4, 2); tap(w.p, w.n, true); }, grid = (n, m, x, y) => () => ({ mode: 'grid', n, m, v: [x * PXM, 0], w: [0, y * PXM] }), copies = (r, n, name) => check(name, { bad: r.length === n ? [] : ['made ' + r.length + ', not ' + n] }, {});
      for (const side of ['S', 'E']) {
        wall(side); let r = set('rect', q(0.5, 1), q(1.5, 3), grid(3, 3, 2, FH)); copies(r, 9, 'nine windows on ' + side); go(-0.5); check('nine windows pushed in, ' + side, measure(), { vol: V - 9 });
        commitFace(); P.blocks = blocks().map(b => withFloors(b, 4)); build3D(); check('and a floor added above, ' + side, measure(), { vol: V + A * FH - 9 }); P.blocks = blocks().map(b => withFloors(b, 2)); build3D(); check('and two floors taken off, ' + side, measure(), { vol: A * 2 * FH - 6 });
        wall(side); r = set('rect', q(0, 0), q(2, FH), grid(4, 1, 3, FH)); copies(r, side === 'S' ? 4 : 3, 'bays from the edge and the ground on ' + side); go(1); check('bays pulled out, ' + side, measure(), { vol: V + r.length * 2 * FH });
        wall(side); r = set('rect', q(0.5, 1), q(2.5, 3), grid(3, 1, 1.5, FH)); go(-1); check('copies that overlap make one long opening, ' + side, measure(), { vol: V - 10, planes: 11 });
        // Picked again later: the same place, size and depth, whatever the outline.
        wall(side); set('rect', q(0.5, 1), q(1.5, 3), grid(3, 2, 2, FH)); go(-0.5); commitFace(); { const w = wallPoint(f, side, 0.2, 0.3); tap(w.p, w.n, true); }
        const i = faceEd.regions.findIndex(k => k.op); if (i < 0) { check('openings picked again, ' + side, { bad: ['not found'] }, {}); continue; }
        pickShape(i); sizeFaceShape('w', 1.2); check('picked again and widened, ' + side, measure(), { vol: V - 6 * 1.2 }); copies(faceEd.regions[faceEd.sel], 6, 'still six, ' + side); commitFace();
        const b = blk(), vol = k => { P.blocks = [k]; build3D(); return measure(); }; check('mirrored with its block, ' + side, vol(mapBlock(b, { a: -1, b: 0, c: 0, d: 1, e: 0, f: 0 })), { vol: V - 7.2 }); check('scaled by half in plan, ' + side, vol(mapBlock(b, { a: 0.5, b: 0, c: 0, d: 0.5, e: 0, f: 0 })), { vol: (V - 7.2) / 4 });
        for (const [name, m] of [['mirrored', { a: -1, b: 0, c: 0, d: 1, e: 0, f: 0 }], ['turned', { a: 0.6, b: 0.8, c: -0.8, d: 0.6, e: 9, f: 4 }], ['halved', { a: 0.5, b: 0, c: 0, d: 0.5, e: 0, f: 0 }]]) {
          const o = mapBlock(b, m).ops[0], box = l => [0, 1].flatMap(i => [Math.min(...l.map(k => k[i])), Math.max(...l.map(k => k[i]))]), want = o.shape && tfMats(o.rep).map(k => box([o.shape.a, o.shape.b].map(p => mapPt(k, p)))).concat([box([o.shape.a, o.shape.b])]);
          check(name + ': sizes and spacing go with the block, ' + side, { bad: want && want.length === 6 && want.every(w => o.poly.some(l => box(l).every((x, k) => Math.abs(x - w[k]) < 0.01))) ? [] : ['shape and outline differ'] }, {});
        }
      }
      const ring = r => 32 * r * r * Math.sin(2 * Math.PI / 64), round = m => { m.bad = m.bad.filter(x => !/tilted|stray/.test(x)); return m; }, mid = V3.add(V3.add(V3.mul(u, 6), V3.mul(v, 4)), [0, 0, 3 * FH]), at = (dx, dy) => { const r = V3.sub(mid, faceEd.plane.o); return [V3.dot(r, faceEd.plane.U) + dx, V3.dot(r, faceEd.plane.V) + dy]; };
      makeBlock(f, 3); tap(mid, [0, 0, 1], true); const c = set('circle', at(0, 3), at(0.4, 3), () => ({ mode: 'ring', ring: 6, c: at(0, 0).map(k => k * PXM) })); copies(c, 6, 'six columns in a ring'); go(3); check('six columns on the roof', round(measure()), { vol: V + 6 * ring(0.4) * 3 });
    },
    // Split in two by a line on the roof or a wall: nothing gained or lost, and each half behaves like any block.
    split(f) {
      const { u, v } = frame(f), roof = (a, b, h) => V3.add(V3.add(V3.mul(u, a), V3.mul(v, b)), [0, 0, h || 3 * FH]), vol = b => volumeOf(b), sum = () => blocks().reduce((t, b) => t + vol(b), 0);
      const inFace = p => { const r = V3.sub(p, faceEd.plane.o); return [V3.dot(r, faceEd.plane.U), V3.dot(r, faceEd.plane.V)]; };
      const cutAt = (a, b) => { faceEd.tool = 'line'; faceDrawn({ a: inFace(a), b: inFace(b) }); splitAtLine(); };
      const each = (name, vols, fas) => { const all = blocks().slice(); if (all.length !== vols.length) { check(name, { bad: ['made ' + all.length + ' blocks, not ' + vols.length] }, {}); return; }
        all.forEach((b, i) => { P.blocks = [b]; build3D(); check(name + ', part ' + (i + 1), measure(), Object.assign({ vol: vols[i] }, fas ? { fa: fas[i] } : {})); }); P.blocks = all; build3D(); };
      makeBlock(f, 3); tap(roof(6, 4), [0, 0, 1], true); cutAt(roof(5, 0), roof(5, 8)); { const o = [40, 56].map(x => x * 3 * FH); if (Math.abs(vol(blocks()[0]) - o[1]) < 1) o.reverse(); each('split across the roof', o); }
      // With edits: a floor pulled out, a recess, a roof cut; split upright through them, then level through them.
      const made = () => { makeBlock(f, 3); let w = wallPoint(f, 'S', 6, 2 * FH + 2); tap(w.p, w.n); push(3); w = wallPoint(f, 'E', 4, 2); tap(w.p, w.n); push(-1.5); tap(roof(3, 4), [0, 0, 1], true); push(-1); };
      made(); let V = vol(blk()); const b0 = blk();
      tap(roof(6, 4, 3 * FH - 1), [0, 0, 1], true); cutAt(roof(5, 0, 3 * FH - 1), roof(5, 8, 3 * FH - 1)); if (blocks().length !== 2) check('edited block split upright', { bad: ['not split'] }, {}); else { check('edited block split upright: nothing lost', { bad: Math.abs(sum() - V) < 0.01 ? [] : ['volume ' + sum() + ' of ' + V] }, {}); each('edited block split upright', blocks().map(vol)); }
      made(); V = vol(blk()); { const w = wallPoint(f, 'W', 4, 5), g = wallPoint(f, 'W', 1, FH), h = wallPoint(f, 'W', 7, FH); tap(w.p, w.n, true); cutAt(g.p, h.p); }
      if (blocks().length !== 2) check('edited block split level', { bad: ['not split'] }, {}); else { check('edited block split level: nothing lost', { bad: Math.abs(sum() - V) < 0.01 && floorsOf(blocks()[0]) === 1 && floorsOf(blocks()[1]) === 2 ? [] : ['volume ' + sum() + ' of ' + V + ', floors ' + blocks().map(floorsOf)] }, {}); each('edited block split level', blocks().map(vol)); 
        P.blocks = [withFloors(blocks()[1], 4)]; build3D(); check('two more floors on the upper part', measure(), {}); }
      undo(); undo();
      // Half a floor up: the floor is shared between the two.
      makeBlock(f, 3); { const g = wallPoint(f, 'S', 1, 2), h = wallPoint(f, 'S', 11, 2), w = wallPoint(f, 'S', 6, 5); tap(w.p, w.n, true); cutAt(g.p, h.p); }
      each('split two metres up', [96 * 2, 96 * (3 * FH - 2)], [[96], [96, 96, 96]]);
      // A U split down the middle of its open side leaves three pieces from two cuts' worth: one bar and two arms.
      makeBlock(f, 2, [[0, 0], [12, 0], [12, 8], [8, 8], [8, 3], [4, 3], [4, 8], [0, 8]]); tap(roof(6, 1, 2 * FH), [0, 0, 1], true); cutAt(roof(0, 3, 2 * FH), roof(12, 3, 2 * FH));
      check('U split into its bar and two arms', { bad: blocks().length === 3 && Math.abs(sum() - 76 * 2 * FH) < 0.01 ? [] : [blocks().length + ' blocks, ' + sum()] }, {}); each('U split', blocks().map(vol));
    },
    // Two blocks joined, cut and overlapped.
    combine(f) {
      const { u, v } = frame(f), T2 = (b, dx, dy, dz) => atZ(Object.assign(mapBlock(b, { a: 1, b: 0, c: 0, d: 1, e: (u[0] * dx + v[0] * dy) * PX, f: (u[1] * dx + v[1] * dy) * PX }), { id: 'second', name: 'Second' }), dz || 0);
      const two = (dx, dy, dz, n) => { makeBlock(f, 3); const a = blk(); P.blocks = [a, T2(withFloors(a, n || 3), dx, dy, dz)]; return P.blocks; };
      const run = (name, how, set, want, k) => { const r = combined(set[0], set[1], how); if (typeof r === 'string') { check(name, { bad: [r] }, {}); return; } if (r.length !== (k || 1)) { check(name, { bad: [r.length + ' blocks'] }, {}); return; } P.blocks = [r[0]]; build3D(); check(name, measure(), want); };
      const H3 = 3 * FH;
      run('joined side by side, overlapping', 'join', two(6, 3), { vol: (96 * 2 - 30) * H3, fa: [162, 162, 162] });
      run('joined where they only touch', 'join', two(12, 0), { vol: 192 * H3, planes: 6 });
      run('low one joined to a tall one', 'join', two(6, 3, 0, 1), { vol: 96 * H3 + 66 * FH, fa: [162, 96, 96] });
      run('one stood on the other', 'join', two(2, 0, H3, 1), { vol: 96 * H3 + 96 * FH, fa: [96, 96, 96, 96] });
      run('cut out at a corner', 'cut', two(6, 3), { vol: 66 * H3, fa: [66, 66, 66] });
      run('lower floor cut out at a corner', 'cut', two(6, 3, 0, 1), { vol: 96 * H3 - 30 * FH, fa: [66, 96, 96] });
      run('overlap only', 'both', two(6, 3), { vol: 30 * H3, planes: 6, fa: [30, 30, 30] });
      // The result is a block like any other: a wall pulled, floors added, moved and turned, saved and opened.
      { const r = combined(...two(6, 3), 'join'); P.blocks = [r[0]]; build3D(); const w = wallPoint(f, 'W', 4, 2 * FH + 2); tap(w.p, w.n); push(2); check('joined, then its top floor pulled out', measure(), { vol: 162 * H3 + 16 * FH, fa: [162, 162, 178] });
        const e = blk(); P.blocks = [withFloors(e, 5)]; build3D(); check('joined, pulled, then two more floors', measure(), { vol: (162 * 5 + 16 * 3) * FH });
        P.blocks = [withFloors(e, 2)]; build3D(); check('joined, then a floor taken off', measure(), { vol: 162 * 2 * FH });
        const c = Math.cos(0.5), sn = Math.sin(0.5), m = mapBlock(e, { a: c, b: sn, c: -sn, d: c, e: 300, f: -90 }); P.blocks = [JSON.parse(JSON.stringify(m))]; build3D(); const saved = FOOT[cur]; FOOT[cur] = Object.assign({}, saved, { rot: saved.rot + 0.5 }); const mm = measure(); FOOT[cur] = saved; check('joined, moved, turned and saved', mm, { vol: 162 * H3 + 16 * FH, fa: [162, 162, 178] }); }
      // A bar cut across its middle by a narrower one leaves two equal pieces, each its own block.
      makeBlock(f, 2); { const a = blk(), nar = [[5, -2], [7, -2], [7, 10], [5, 10]].map(q => { const p = V3.add(V3.mul(u, q[0]), V3.mul(v, q[1])); return [p[0] * PX, p[1] * PX]; }), b = Object.assign({}, a, { id: 'second', pts: nar }), r = combined(a, b, 'cut');
        const ok = Array.isArray(r) && r.length === 2 && r.every(k => Math.abs(volumeOf(k) - 40 * 2 * FH) < 0.01); check('cut across the middle: two blocks', { bad: ok ? [] : [Array.isArray(r) ? r.map(volumeOf).join() : r] }, {}); if (ok) for (const k of r) { P.blocks = [k]; build3D(); check('cut across the middle, one half', measure(), { planes: 6 }); } }
      // Kept apart, or only near: a reason, and nothing changed.
      check('apart: not joined', { bad: typeof combined(...two(20, 0), 'join') === 'string' && typeof combined(...two(20, 0), 'cut') === 'string' ? [] : ['joined'] }, {});
    },
    // Leaning walls and curved roofs: volumes and floor areas worked out by hand, and every edit still sound on them.
    forms(f) {
      const { u, v } = frame(f), H3 = 3 * FH, ok = m => { m.bad = (m.bad || []).filter(x => !/tilted|stray/.test(x)); return m; }, V0 = 96 * H3, give = (lean, roof, n, ring) => { makeBlock(f, n || 3, ring); P.blocks = [reshaped(blk(), lean, roof)]; build3D(); return blk(); };
      // Between two rectangles that shrink evenly: the volume by Simpson's rule, which is exact here.
      const fr = (a, b, h, ta, tb) => { const A = z => (a - ta * z) * (b - tb * z); return h / 6 * (A(0) + 4 * A(h / 2) + A(h)); }, at = (a, b, z) => V3.add(V3.add(V3.mul(u, a), V3.mul(v, b)), [0, 0, z]);
      const t = 0.1, flo = (g, n) => Array.from({ length: n || 3 }, (_, i) => g(i * FH)), box = z => (12 - 2 * t * z) * (8 - 2 * t * z);
      give(t); check('all walls lean in', ok(measure()), { vol: fr(12, 8, H3, 2 * t, 2 * t), fa: flo(box) });
      give(-t); check('all walls lean out', ok(measure()), { vol: fr(12, 8, H3, -2 * t, -2 * t), fa: flo(z => (12 + 2 * t * z) * (8 + 2 * t * z)) });
      give([0.2, 0, 0, 0]); check('one wall leans in', ok(measure()), { vol: fr(12, 8, H3, 0, 0.2), fa: flo(z => 12 * (8 - 0.2 * z)) });
      give([0.2, 0, -0.3, 0.1]); check('three walls lean, each its own way', ok(measure()), { vol: fr(12, 8, H3, 0.1, -0.1), fa: flo(z => (12 - 0.1 * z) * (8 + 0.1 * z)) });
      give(9); { const k = 4 / H3; check('leaned until the walls meet: a hipped roof with a ridge', ok(measure()), { vol: fr(12, 8, H3, 2 * k, 2 * k) }); }
      give(t); P.blocks = [withFloors(blk(), 20)]; build3D(); check('floors added past where the walls meet', ok(measure()), { vol: fr(12, 8, 90, 8 / 90, 8 / 90) }); P.blocks = [withFloors(blk(), 2)]; build3D(); check('and taken off again: the lean is what it was', ok(measure()), { vol: fr(12, 8, 9, 0.2, 0.2) });
      const round = Array.from({ length: 48 }, (_, i) => [6 + 5 * Math.cos(i / 24 * Math.PI), 6 + 5 * Math.sin(i / 24 * Math.PI)]), A48 = 24 * Math.sin(Math.PI / 24), Rr = 5 * Math.cos(Math.PI / 48);
      give(t, null, 3, round); { const K = z => A48 * 25 * ((Rr - t * z) / Rr) ** 2; check('a round tower tapers', ok(measure()), { vol: H3 / 6 * (K(0) + 4 * K(H3 / 2) + K(H3)), fa: flo(K) }); }
      give(9, null, 3, round); check('a round tower up to a point', ok(measure()), { vol: A48 * 25 * H3 / 3 });
      // Rounded corners shrink to nothing partway up; the walls go on.
      const soft = []; [[11, 7, 0], [1, 7, 90], [1, 1, 180], [11, 1, 270]].forEach(([x, y, a]) => { for (let i = 0; i <= 8; i++) { const q = (a + i * 11.25) * deg; soft.push([x + Math.cos(q), y + Math.sin(q)]); } });
      give(0.2, null, 3, soft); { const m = ok(measure()), top = floorAreas(Object.assign({}, blk(), { h: H3 }))[2]; check('rounded corners run out and the taper goes on', m, {}); check('rounded corners: floor area at the third floor', { bad: Math.abs(top - (12 - 3.6) * (8 - 3.6)) < 0.05 ? [] : [String(top)] }, {}); }
      const L = [[0, 0], [12, 0], [12, 4], [5, 4], [5, 10], [0, 10]], LA = z => { const o = t * z; return (12 - 2 * o) * (4 - 2 * o) + (5 - 2 * o) * 6; };
      give(t, null, 3, L); check('an L tapers', ok(measure()), { vol: H3 / 6 * (LA(0) + 4 * LA(H3 / 2) + LA(H3)), fa: flo(LA) }); give(9, null, 3, L); check('an L tapers only as far as it can', ok(measure()), {});
      { makeBlock(f, 3); const h = [[3, 2], [9, 2], [9, 6], [3, 6]].map(q => { const p = at(q[0], q[1], 0); return [p[0] * PX, p[1] * PX]; }); P.blocks = [reshaped(Object.assign({}, blk(), { holes: [h] }), t)]; build3D(); check('with a courtyard: its walls stay upright', ok(measure()), { vol: fr(12, 8, H3, 2 * t, 2 * t) - 24 * H3 }); }
      // Roofs. The area under a circular arch of rise r over a span w.
      // Walls leaning in by t all round, up to an arch (of the same facets as seg) over the width at the eaves; its height stays when the plan is scaled.
      const under = (L, W, H, t, r) => { const w = W - 2 * t * H, R = (w * w / 4 + r * r) / (2 * r), a = 2 * Math.asin(w / 2 / R), n = Math.ceil(a * 90 / Math.PI), arc = [...Array(n + 1)].map((_, i) => [R * Math.sin(a * i / n - a / 2), R * Math.cos(a * i / n - a / 2) - R + r]);
        const half = z => { let m = 0; for (let i = 0; i < n; i++) { const p = arc[i], q = arc[i + 1]; if ((p[1] - z) * (q[1] - z) <= 0 && p[1] !== q[1]) m = Math.max(m, p[0] + (q[0] - p[0]) * (z - p[1]) / (q[1] - p[1])); } return m; };
        let v = fr(L, W, H, 2 * t, 2 * t); const N = 4000; for (let i = 0; i < N; i++) { const z = (i + 0.5) * r / N; v += (L - 2 * t * (H + z)) * Math.min(2 * half(z), W - 2 * t * (H + z)) * r / N; } return v; };
      const seg = (w, r) => { const R = (w * w / 4 + r * r) / (2 * r), a = 2 * Math.asin(w / 2 / R), n = Math.ceil(a * 90 / Math.PI) , d = a / n; return n * R * R * Math.sin(d) / 2 - R * R * Math.sin(a) / 2; }, along = { a: f.rot }, arch = { k: 'arch', r: 2, a: f.rot };
      give(0, arch); check('arched roof', ok(measure()), { vol: V0 + 12 * seg(8, 2), fa: [96, 96, 96] });
      give(0, { k: 'arch', r: 4, a: f.rot + Math.PI / 2 }); check('arched the other way', ok(measure()), { vol: V0 + 8 * seg(12, 4), fa: [96, 96, 96] });
      give(0, { k: 'arch', r: 4, a: f.rot }); check('a full half circle', ok(measure()), { vol: V0 + 12 * seg(8, 4) }); give(0, { k: 'arch', r: 7, a: f.rot }); check('taller than a half circle', ok(measure()), {});
      give(0, { k: 'dip', r: 2, a: f.rot }); check('dipped roof', ok(measure()), { vol: V0 + 12 * (8 * 2 - seg(8, 2)), fa: [96, 96, 96] });
      give(0, { k: 'sweep', r: 3, a: f.rot }); check('swept roof', ok(measure()), { vol: V0 + 12 * seg(16, 3) / 2, fa: [96, 96, 96] });
      give(t, arch); check('tapered with an arched roof', ok(measure()), { fa: flo(box) }); give([0, 0.1, 0, 0.1], arch); check('ends lean on up into the arch', ok(measure()), {}); give(-t, { k: 'sweep', r: 3, a: f.rot + 1.5 * Math.PI }); check('leaning out with a swept roof', ok(measure()), {});
      give(0, arch, 3, L); check('an L with an arched roof', ok(measure()), {}); give(0, arch, 3, round); check('a round block with an arched roof', ok(measure()), {});
      // Pushes and pulls on them.
      const wall = (a, z, tt) => { const n = V3.norm([-v[0], -v[1], tt]); return { p: at(a, tt * z, z), n }; };
      give(t); { const w = wall(6, FH + 2, t); tap(w.p, w.n); push(-1); const c = Math.sqrt(1 + t * t), W = z => 12 - 2 * t * z; check('a floor pushed into a leaning wall', ok(measure()), { vol: fr(12, 8, H3, 2 * t, 2 * t) - FH * (c * W(1.5 * FH) + t * t) }); undo(); tap(w.p, w.n); push(2); check('a floor pulled out of a leaning wall', ok(measure()), { vol: fr(12, 8, H3, 2 * t, 2 * t) + FH * (2 * c * W(1.5 * FH) - 4 * t * t) }); }
      give(t); { const w = wall(6, 2 * FH + 2, t); tap(w.p, w.n); push(-1); const a = blk(); P.blocks = [withFloors(a, 5)]; build3D(); check('top floor pushed in, then two more floors', ok(measure()), { vol: fr(12, 8, 5 * FH, 2 * t, 2 * t) - 3 * FH * (Math.sqrt(1 + t * t) * (12 - 2 * t * 3.5 * FH) + t * t) }); }
      // The lean changed after a floor was pushed in: the push still runs from corner to corner.
      makeBlock(f, 3); { const w = wallPoint(f, 'S', 6, FH + 2); tap(w.p, w.n); push(-1); P.blocks = [reshaped(blk(), t)]; build3D(); const want = fr(12, 8, H3, 2 * t, 2 * t) - FH * (Math.sqrt(1 + t * t) * (12 - 2 * t * 1.5 * FH) + t * t); check('leaned after a floor was pushed in', ok(measure()), { vol: want }); P.blocks = [reshaped(blk(), 0)]; build3D(); check('and stood upright again', ok(measure()), { vol: V0 - 12 * FH }); }
      makeBlock(f, 3); { const w = wallPoint(f, 'S', 6, FH + 2); tap(w.p, w.n); push(3); P.blocks = [reshaped(blk(), t)]; build3D(); check('leaned after a floor was pulled out', ok(measure()), { vol: fr(12, 8, H3, 2 * t, 2 * t) + FH * (3 * Math.sqrt(1 + t * t) * (12 - 2 * t * 1.5 * FH) - 9 * t * t) }); }
      makeBlock(f, 3); { const w = wallPoint(f, 'S', 6, FH + 2); tap(w.p, w.n, true); const o = faceEd.plane.o, q = V3.sub(w.p, o), c = [V3.dot(q, faceEd.plane.U), V3.dot(q, faceEd.plane.V)]; faceEd.regions.push(faceShape({ type: 'rect', a: [c[0] - 1, c[1] - 1], b: [c[0] + 1, c[1] + 0.5] })); faceEd.sel = faceEd.regions.length - 1; push(-0.5); P.blocks = [reshaped(blk(), t)]; build3D(); check('a window keeps its size when the wall is leaned', ok(measure()), { vol: fr(12, 8, H3, 2 * t, 2 * t) - 1.5 }); }
      // The end wall under an arch: pulled out, the roof runs on over it; more floors carry it up.
      give(0, arch); { const w = wallPoint(f, 'E', 4, 5); tap(w.p, w.n, true); push(3); check('end wall pulled out: the arch runs on', ok(measure()), { vol: V0 * 15 / 12 + 15 * seg(8, 2), fa: [120, 120, 120] }); P.blocks = [withFloors(blk(), 4)]; build3D(); check('and one more floor', ok(measure()), { vol: 120 * 4 * FH + 15 * seg(8, 2) }); P.blocks = [reshaped(blk(), undefined, { k: 'arch', r: 3, a: f.rot })]; build3D(); check('and the arch made higher', ok(measure()), { vol: 120 * 4 * FH + 15 * seg(8, 3) }); P.blocks = [reshaped(blk())]; build3D(); check('and the roof made flat', ok(measure()), { vol: 120 * 4 * FH }); }
      give(0, arch); { const w = wallPoint(f, 'S', 6, 2 * FH + 2); tap(w.p, w.n); push(2); check('a floor pulled out beside the arch has a flat roof', ok(measure()), { vol: V0 + 12 * seg(8, 2) + 24 * FH }); }
      makeBlock(f, 3); tap(at(6, 4, H3), [0, 0, 1]); { const r = V3.sub(at(6, 4, H3), faceEd.plane.o), c = [V3.dot(r, faceEd.plane.U), V3.dot(r, faceEd.plane.V)]; faceEd.regions.push(faceShape({ type: 'rect', a: [c[0] - 2, c[1] - 1], b: [c[0] + 2, c[1] + 1] })); faceEd.sel = faceEd.regions.length - 1; push(-FH); P.blocks = [reshaped(blk(), undefined, arch)]; build3D(); check('a cut from the roof stays open under an arch', ok(measure()), { fa: [96, 96, 88] }); }
      // Split, joined, moved, turned, mirrored, scaled.
      const pair = (name, r, want) => { const all = r || []; if (all.length !== 2) { check(name, { bad: ['not split'] }, {}); return; } const s = all.reduce((q, b) => q + volumeOf(b), 0); check(name + ': nothing lost', { bad: Math.abs(s - want) < 0.05 ? [] : [s + ' of ' + want] }, {}); all.forEach((b, i) => { P.blocks = [b]; build3D(); check(name + ', part ' + (i + 1), ok(measure()), {}); }); };
      for (const [n, l, r] of [['tapered', t, null], ['one wall leaning', [0.2, 0, 0, 0], null], ['arched', 0, arch], ['tapered and arched', t, arch]]) { let b = give(l, r); const V = volumeOf(b); pair(n + ', split across', splitByPlane(b, at(5, 0, 0), u), V); b = give(l, r); pair(n + ', split along', splitByPlane(b, at(0, 3, 0), v), V); b = give(l, r); pair(n + ', split level', splitByPlane(b, [0, 0, FH], [0, 0, 1]), V);
        b = give(l, r); const m = Object.assign(mapBlock(b, { a: 1, b: 0, c: 0, d: 1, e: (u[0] * 7 + v[0] * 3) * PX, f: (u[1] * 7 + v[1] * 3) * PX }), { id: 'second' }), j = combined(b, m, 'join'); if (typeof j === 'string') check(n + ', two joined', { bad: [j] }, {}); else { P.blocks = [j[0]]; build3D(); check(n + ', two joined', ok(measure()), {}); }
        b = give(l, r); const mir = mapBlock(b, { a: -1, b: 0, c: 0, d: 1, e: 50, f: 0 }), big = mapBlock(b, { a: 2, b: 0, c: 0, d: 2, e: 0, f: 0 }), c = Math.cos(1), s = Math.sin(1), tn = mapBlock(b, { a: c, b: s, c: -s, d: c, e: 9, f: 4 });
        check(n + ', mirrored and turned: the same volume', { bad: [mir, tn].every(k => Math.abs(volumeOf(Object.assign({}, k, { id: 'k' })) - V) < 0.02) ? [] : [volumeOf(mir) + ' ' + volumeOf(tn) + ' of ' + V] }, {}); solidCache.clear(); P.blocks = [Object.assign(big, { id: 'big' })]; build3D(); check(n + ', scaled', ok(measure()), { vol: r ? under(24, 16, H3, 2 * l, 2) : 4 * V }); }
      // A wall that leans on its own is the same wall after a mirror; and a recess in a leaning wall is scaled with it.
      { const b = give([0.2, 0, 0.05, 0]), m = { a: -1, b: 0, c: 0, d: 1, e: 50, f: 0 }, q = mapBlock(b, m), R = (k, mm) => { const g = formOf(k); return formRing(g, g.H).map(p => mm ? mapPt(mm, p.p.map(x => x * PX)) : p.p.map(x => x * PX)); }, A = R(b, m), B = R(q); check('mirrored: the same wall leans', { bad: A.every(p => B.some(s => Math.hypot(p[0] - s[0], p[1] - s[1]) < 1e-6)) ? [] : ['another one does'] }, {}); }
      give(t); { const w = wall(6, FH + 2, t); tap(w.p, w.n); push(-1); const b = blk(), V = volumeOf(b), all = fr(12, 8, H3, 2 * t, 2 * t); P.blocks = [Object.assign(mapBlock(b, { a: 2, b: 0, c: 0, d: 2, e: 0, f: 0 }), { id: 'big' })]; build3D(); const g = volumeOf(blk()); check('a recess in a leaning wall, scaled', ok(measure()), {}); check('and still a recess of its size', { bad: Math.abs((4 * all - g) / (4 * (all - V)) - 1) < 0.06 ? [] : [(4 * all - g) + ' of ' + 4 * (all - V)] }, {}); }
    },
    sketch_moves(f) {
      makeBlock(f, 3); const w = wallPoint(f, 'S', 6, 2 * FH + 2); tap(w.p, w.n); push(3);
      const before = JSON.stringify(blk().pts); blk().src = 'gone'; followSketch(); build3D();
      check('block with edits keeps its outline when the sketch changes', Object.assign(measure(), { bad: JSON.stringify(blk().pts) === before ? [] : ['outline was refitted under the edits'] }), { fa: [96, 96, 132] });
    },
  };
  for (const k of Object.keys(FOOT)) {
    if (foot && k !== foot) continue;
    cur = k;
    for (const [n, fn] of Object.entries(scen)) {
      if (only && !only.includes(n)) continue;
      try { fn(FOOT[k]); } catch (e) { out.push({ foot: k, name: n, ok: false, fails: ['error: ' + e.message] }); }
    }
  }
  return out;
};
// Show the block from the south-east, for a screenshot.
window.__view = function (th, o) { if (!v3d) enterUnified(false, true); Object.assign(T.cam, { th: th === undefined ? 0.55 : th, ph: 1.05, d: 55, tx: 6, ty: 5, tz: 0, axo: false, elev: null }, o || {}); faceEd = null; blkSel = null; build3D(); placeCamera && placeCamera(); render3D(); };
