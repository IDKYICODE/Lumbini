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
  const mat = (opts) => new T.MeshBasicMaterial({ transparent: true, depthTest: false, depthWrite: false, toneMapped: false, opacity: 0, side: T.DoubleSide, ...opts });
  function textTex(lines, w = 1024, h = 256) {
    const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d');
    x.fillStyle = 'rgba(36,26,20,.78)'; x.beginPath(); x.roundRect(6, 6, w - 12, h - 12, h * .22); x.fill();
    x.strokeStyle = 'rgba(241,215,174,.9)'; x.lineWidth = 5; x.stroke(); x.textAlign = 'center'; x.textBaseline = 'middle';
    lines.forEach(([t, font, col, y]) => { x.font = font; x.fillStyle = col; x.fillText(t, w / 2, y * h); });
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t;
  }
  function flat(w, h, m) { const g = new T.PlaneGeometry(w, h); g.rotateX(-Math.PI / 2); return new T.Mesh(g, m); }   // lies on the floor, +x right, -z away
  function bar(ax, ay, bx, by, z, width, m) {            // a strip on the floor from plan point a to b
    const len = Math.hypot(bx - ax, by - ay), o = flat(len, width, m);
    o.position.copy(V.B((ax + bx) / 2, (ay + by) / 2, z)); o.rotation.y = Math.atan2(by - ay, bx - ax); return o;
  }
  function build(r) {
    const n = V.nav, z = n.z + .02, g = new T.Group(); g.renderOrder = 990; g.userData.noProbe = true;
    const [x0, y0, x1, y1] = r.rect, line = mat({ color: GOLD }), mats = [line];
    // outline just inside the walls
    const k = .06;
    [[x0 + k, y0 + k, x1 - k, y0 + k], [x1 - k, y0 + k, x1 - k, y1 - k], [x1 - k, y1 - k, x0 + k, y1 - k], [x0 + k, y1 - k, x0 + k, y0 + k]]
      .forEach(([a, b, c, d]) => g.add(bar(a, b, c, d, z, .025, line)));
    // dimension lines on the two sides nearest the visitor, 0.45 m in from the wall, with end ticks and a size tag
    const ny = Math.abs(n.py - y0) < Math.abs(n.py - y1) ? y0 + .45 : y1 - .45;
    const nx = Math.abs(n.px - x0) < Math.abs(n.px - x1) ? x0 + .45 : x1 - .45;
    const dim = (ax, ay, bx, by, label) => {
      g.add(bar(ax, ay, bx, by, z, .02, line));
      const px = -(by - ay), py = bx - ax, l = Math.hypot(px, py), ux = px / l * .12, uy = py / l * .12;
      g.add(bar(ax - ux, ay - uy, ax + ux, ay + uy, z, .02, line)); g.add(bar(bx - ux, by - uy, bx + ux, by + uy, z, .02, line));
      const tm = mat({ map: textTex([[label, '600 120px Jost, Helvetica, sans-serif', INK, .53]], 512, 160) }); mats.push(tm);
      const tag = flat(.9, .28, tm), mx = (ax + bx) / 2, my = (ay + by) / 2;
      tag.position.copy(V.B(mx, my, z + .002));
      let yaw = Math.atan2(by - ay, bx - ax);                                     // along the line...
      const toV = Math.atan2(n.py - my, n.px - mx);                               // ...upright for the visitor
      if (Math.cos(toV - (yaw + Math.PI / 2)) > 0) yaw += Math.PI;               // text top must point away from the visitor
      tag.rotation.y = yaw; g.add(tag);
    };
    dim(x0 + .06, ny, x1 - .06, ny, r.x); dim(nx, y0 + .06, nx, y1 - .06, r.y);
    // the main label on the floor ahead of the visitor, inside the room, facing them
    const cam = n.el.sceneEl.camera, f = new T.Vector3(0, 0, -1).applyQuaternion(cam.getWorldQuaternion(new T.Quaternion()));
    const fl = Math.hypot(f.x, f.z) || 1, fx = f.x / fl, fy = -f.z / fl;
    const lx = Math.min(x1 - .9, Math.max(x0 + .9, n.px + fx * 2.6)), ly = Math.min(y1 - .9, Math.max(y0 + .9, n.py + fy * 2.6));   // 2.6 m: on screen on a laptop too
    const approx = r.source !== 'brochure';
    const lm = mat({ map: textTex([[r.name.toUpperCase(), '600 54px Jost, Helvetica, sans-serif', GOLD, .27],
      [sizeText(r), '600 96px Jost, Helvetica, sans-serif', INK, .56],
      [`${area(r)} sq ft${approx ? '  ·  approx.' : ''}`, '500 44px Jost, Helvetica, sans-serif', '#D9C4A4', .84]]) });
    mats.push(lm);
    const label = flat(1.6, .4, lm); label.position.copy(V.B(lx, ly, z + .004));
    label.rotation.y = Math.atan2(-fx, fy);                                      // text top away from the visitor
    g.add(label);
    g.children.forEach((c) => (c.renderOrder = 990));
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
