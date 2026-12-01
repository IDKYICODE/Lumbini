/* Room sizes on the floor: the room's outline, two dimension lines along its walls, and a label in front of the
   visitor ("LIVING · 16'-6" × 15'-11" · 263 sq ft"). Sizes come from assets/rooms.json (brochure numbers where known,
   otherwise the plan the model was built with: marked "approx."). Shown for about ten seconds when asked:
   the voice guide's show_room_size tool, the voice command "how big is this room", the M key (M again keeps it on
   in every room until pressed once more), or the guide's laptop in a guided tour. */
(function () {
  const T = AFRAME.THREE, V = (window.V = window.V || {});
  let ROOMS = [], group = null, fade = 0, until = 0, sticky = false, shownFor = null;
  fetch('assets/rooms.json').then((r) => r.json()).then((j) => (ROOMS = j.rooms || [])).catch(() => {});

  const feet = (s) => { const m = /(\d+)'\s*-?\s*(\d+)?/.exec(s || ''); return m ? +m[1] + (+(m[2] || 0)) / 12 : 0; };
  const area = (r) => Math.round(feet(r.x) * feet(r.y));
  const sizeText = (r) => `${r.x} × ${r.y}`;

  function roomAt(x, y, lv) {
    let best = null, ba = 1e9;
    for (const r of ROOMS) {
      if (r.lv !== lv) continue;
      const [x0, y0, x1, y1] = r.rect;
      if (x < x0 - .05 || x > x1 + .05 || y < y0 - .05 || y > y1 + .05) continue;
      const a = (x1 - x0) * (y1 - y0); if (a < ba) { ba = a; best = r; }
    }
    return best;
  }
  function current() { const n = V.nav; return n && n.ready ? roomAt(n.px, n.py, n.levelOf(n.z)) : null; }

  /* ---------------- drawing ---------------- */
  const GOLD = '#F1D7AE', INK = '#FBF8F3';
  const mat = (opts) => new T.MeshBasicMaterial({ transparent: true, depthTest: true, depthWrite: false, toneMapped: false, opacity: 0, side: T.DoubleSide, ...opts });
  // a plate with centred lines [text, weight, size px, colour]: every line is measured and the whole block shrinks to
  // fit inside the padding, so long names and sizes never touch the edge or each other
  function textTex(lines, w = 1024, h = 256) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d');
    const r = Math.min(h * .3, 60);
    x.fillStyle = 'rgba(36,26,20,.93)'; x.beginPath(); x.roundRect(6, 6, w - 12, h - 12, r); x.fill();
    x.strokeStyle = 'rgba(241,215,174,.9)'; x.lineWidth = 5; x.stroke(); x.textAlign = 'center'; x.textBaseline = 'alphabetic';
    const padX = r + 24, padY = h * .16, gap = .3, font = (l, k) => `${l[1]} ${l[2] * k}px Jost, Helvetica, Arial, sans-serif`;
    const total = lines.reduce((a, l) => a + l[2], 0) * (1 + gap) - lines[lines.length - 1][2] * gap;   // cap-to-baseline heights + gaps
    let k = Math.min(1, (h - 2 * padY) / (total * .74));                                                    // caps are ~0.74 of the font size
    lines.forEach((l) => { x.font = font(l, k); k = Math.min(k, k * (w - 2 * padX) / x.measureText(l[0]).width); });
    let y = (h - total * .74 * k) / 2;
    lines.forEach((l) => { x.font = font(l, k); x.fillStyle = l[3]; y += l[2] * .74 * k; x.fillText(l[0], w / 2, y); y += l[2] * gap * k; });
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t;
  }
  function flat(w, h, m) { const g = new T.PlaneGeometry(w, h); g.rotateX(-Math.PI / 2); return new T.Mesh(g, m); }   // lies on the floor, +x right, -z away
  function bar(ax, ay, bx, by, z, width, m) {            // a strip on the floor from plan point a to b
    const len = Math.hypot(bx - ax, by - ay), o = flat(len, width, m);
    o.position.copy(V.B((ax + bx) / 2, (ay + by) / 2, z)); o.rotation.y = Math.atan2(by - ay, bx - ax); return o;
  }
  function build(r) {
    const n = V.nav, z = n.z + .03, g = new T.Group(); g.renderOrder = 990; g.userData.noProbe = true;   // just above the floor (and rugs); furniture in front hides it, like tape on a floor
    const [x0, y0, x1, y1] = r.rect, line = mat({ color: GOLD }), mats = [line];
    // outline just inside the walls
    const k = .06;
    [[x0 + k, y0 + k, x1 - k, y0 + k], [x1 - k, y0 + k, x1 - k, y1 - k], [x1 - k, y1 - k, x0 + k, y1 - k], [x0 + k, y1 - k, x0 + k, y0 + k]]
      .forEach(([a, b, c, d]) => g.add(bar(a, b, c, d, z, .025, line)));
    // dimension lines on the two sides nearest the visitor, 0.45 m in from the wall, with end ticks and a size tag
    const cam = n.el.sceneEl.camera, f = new T.Vector3(0, 0, -1).applyQuaternion(cam.getWorldQuaternion(new T.Quaternion()));
    const fl = Math.hypot(f.x, f.z) || 1, fx = f.x / fl, fy = -f.z / fl, face = Math.atan2(-fx, fy);   // text upright for the visitor
    const ny = Math.abs(n.py - y0) < Math.abs(n.py - y1) ? y0 + .45 : y1 - .45;
    const nx = Math.abs(n.px - x0) < Math.abs(n.px - x1) ? x0 + .45 : x1 - .45;
    const dim = (ax, ay, bx, by, label) => {
      g.add(bar(ax, ay, bx, by, z, .02, line));
      const px = -(by - ay), py = bx - ax, l = Math.hypot(px, py), ux = px / l * .12, uy = py / l * .12;
      g.add(bar(ax - ux, ay - uy, ax + ux, ay + uy, z, .02, line)); g.add(bar(bx - ux, by - uy, bx + ux, by + uy, z, .02, line));
      const tm = mat({ map: textTex([[label, 600, 110, INK]], 576, 192) }); mats.push(tm);
      // along its line, at the first point well clear of the main label (else the farthest one)
      const at = [.5, .35, .65, .22, .78].map((t) => [ax + (bx - ax) * t, ay + (by - ay) * t]);
      const clear = (p) => Math.hypot(p[0] - lx, p[1] - ly);
      const seen = at.filter((p) => lvl(p[0], p[1]) && clearTo(p[0], p[1]));            // not behind a sofa or a TV unit
      const pool = seen.length ? seen : at;
      const [mx, my] = pool.find((p) => clear(p) > 1.5) || pool.reduce((a, b) => (clear(b) > clear(a) ? b : a));
      const tag = flat(.9, .3, tm);
      tag.position.copy(V.B(mx, my, z + .002));
      tag.rotation.y = face; tag.renderOrder = 991; g.add(tag);                                         // reads level from where the visitor looks
    };
    // the main label on the floor ahead of the visitor, inside the room, facing them
    // on open floor ahead, not over a bed, a table or a seat tier: the first place (nearest to 2.6 m ahead, which is on
    // screen on a laptop too) where the label's centre and both ends are level floor of this room and the floor between
    // the visitor and it is clear (nothing in front hides it). A smaller label when space is tight, else 1.3 m ahead.
    const rx = fy, ry = -fx, lvl = (x, y) => { const h = n.surfaceAt(x, y, n.z); return h !== null && Math.abs(h - n.z) < .1; };
    const inRoom = (x, y) => x > x0 && x < x1 && y > y0 && y < y1;
    const clearTo = (x, y) => { const L = Math.hypot(x - n.px, y - n.py); for (let d = .5; d < L; d += .25) if (!lvl(n.px + (x - n.px) * d / L, n.py + (y - n.py) * d / L)) return false; return true; };
    const open = (x, y, w) => n.standable(x, y, n.z) !== null && lvl(x, y) && (w < 0 || [-w * .42, w * .42].every((d) => inRoom(x + rx * d, y + ry * d) && lvl(x + rx * d, y + ry * d))) && inRoom(x, y) && clearTo(x, y);
    let lx = n.px + fx * 1.1, ly = n.py + fy * 1.1, LW = .85;
    search: for (const w of [2, 1.5, 1.1, .85, -.85]) for (const d of [2.6, 2.9, 2.3, 3.2, 2, 3.6, 1.7, 1.4]) for (const side of [0, .3, -.3, .6, -.6, .9, -.9, 1.2, -1.2, 1.5, -1.5, 1.8, -1.8]) {   // -.85: last try, only the centre on open floor
      const x = n.px + fx * d + rx * side, y = n.py + fy * d + ry * side;
      if (open(x, y, w)) { lx = x; ly = y; LW = Math.abs(w); break search; }
    }
    const approx = r.source !== 'brochure';
    const lm = mat({ map: textTex([[r.name.toUpperCase(), 600, 60, GOLD], [sizeText(r), 600, 96, INK],
      [`${area(r)} sq ft${approx ? '  ·  approx.' : ''}`, 500, 52, '#D9C4A4']], 1024, 384) });
    mats.push(lm);
    const label = flat(LW, LW * .375, lm); label.position.copy(V.B(lx, ly, z + .004));
    label.rotation.y = face; label.renderOrder = 992;                            // drawn over the lines that cross it
    g.add(label);
    dim(x0 + .06, ny, x1 - .06, ny, r.x); dim(nx, y0 + .06, nx, y1 - .06, r.y);
    g.children.forEach((c) => (c.renderOrder = c.renderOrder || 990));
    g.userData.mats = mats;
    return g;
  }
  function clear() { if (!group) return; group.parent && group.parent.remove(group); group.traverse((o) => o.geometry && o.geometry.dispose()); group.userData.mats.forEach((m) => { m.map && m.map.dispose(); m.dispose(); }); group = null; shownFor = null; }

  /* ---------------- show / toggle ---------------- */
  function show(opts = {}) {
    const r = current(), sc = document.querySelector('a-scene');
    if (!r) { if (V.voice && !opts.quiet) V.voice.say('Not inside a room here', false, 1800); return null; }
    clear(); group = build(r); shownFor = r; sc.object3D.add(group);
    until = performance.now() + (opts.ms || 10000);
    if (!opts.from) document.dispatchEvent(new CustomEvent('vdims', { detail: { room: r.name } }));
    return { room: r.name, size: sizeText(r).replace('×', 'by'), area_sqft: area(r), exact: r.source === 'brochure' };
  }
  function toggle() {
    sticky = !sticky;
    if (sticky) show({ ms: 1e9 }); else until = 0;
    if (V.voice) V.voice.say(sticky ? 'Room sizes on' : 'Room sizes off', false, 1400);
  }
  addEventListener('keydown', (e) => {
    if (e.code !== 'KeyM' || e.repeat || /INPUT|TEXTAREA/.test((document.activeElement || {}).tagName) || V.guided === 'client') return;
    toggle();
  });

  AFRAME.registerComponent('room-dims', {
    tick(t, dt) {
      if (!group && !sticky) return;
      if (sticky) { const r = current(); if (r && r !== shownFor) show({ ms: 1e9, from: 'sticky' }); if (!r && group) until = 0; }
      const want = performance.now() < until ? 1 : 0;
      fade += (want - fade) * Math.min(1, dt / (want ? 250 : 500));
      if (group) {
        group.userData.mats.forEach((m) => (m.opacity = fade * (m.map ? 1 : .85)));
        if (!want && fade < .01) clear();
      }
    },
  });
  const add = () => document.querySelector('a-scene').setAttribute('room-dims', '');
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', add) : add();

  V.dims = { show, toggle, current, rooms: () => ROOMS, sizeText, area };
})();
