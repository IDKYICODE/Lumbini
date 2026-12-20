/* Doors: every leaf in layout.json's `doors` opens and shuts. Look at a door and press the button (or tap / click it);
   "open the door" and "close all doors" work by voice. A shut door stops you, hides what is behind it and never traps you.
   The leaves live in assets/zones/doors.glb, one node per door in hinge space (blender/lib.py door_piece):
   a = plan direction of the shut leaf in degrees, swing = degrees to open, or slide = metres along that direction. */
(function () {
  const T = AFRAME.THREE, V = (window.V = window.V || {}), RAD = Math.PI / 180, BODY = .16;
  const list = [];

  function pose(d, k) {                        // the leaf as a floor segment [x0, y0, x1, y1] at k (0 shut .. 1 open)
    const a = d.a * RAD, s = d.slide * k, x = d.x + Math.cos(a) * s, y = d.y + Math.sin(a) * s, b = (d.a + d.swing * k) * RAD;
    return [x, y, x + Math.cos(b) * d.w, y + Math.sin(b) * d.w];
  }
  function dist(x, y, s) {
    const dx = s[2] - s[0], dy = s[3] - s[1], t = Math.max(0, Math.min(1, ((x - s[0]) * dx + (y - s[1]) * dy) / (dx * dx + dy * dy)));
    return Math.hypot(x - s[0] - dx * t, y - s[1] - dy * t);
  }
  function crosses(x0, y0, x1, y1, s) {
    const side = (ax, ay, bx, by, px, py) => (bx - ax) * (py - ay) - (by - ay) * (px - ax);
    return side(x0, y0, x1, y1, s[0], s[1]) * side(x0, y0, x1, y1, s[2], s[3]) < 0 && side(s[0], s[1], s[2], s[3], x0, y0) * side(s[0], s[1], s[2], s[3], x1, y1) < 0;
  }
  // may a person at (x0, y0) step to (x, y)? Moving away from a leaf is always allowed, so nobody gets stuck in one
  const blocks = (x0, y0, x, y, lv) => list.some((d) => {
    if (d.lv !== lv || d.k === 1) return false;                     // a door standing open never gets in your way
    const q = dist(x, y, d.seg); return q < BODY && q < dist(x0, y0, d.seg) - 1e-6;
  });
  const hides = (x0, y0, x1, y1, lv, but) => list.some((d) => d !== but && d.lv === lv && !d.slide && crosses(x0, y0, x1, y1, d.seg));

  function place(d) {
    d.seg = pose(d, d.k);
    if (d.node) { d.node.position.copy(V.B(d.seg[0], d.seg[1], d.z)); d.node.rotation.y = (d.a + d.swing * d.k) * RAD; }
    if (d.act) {
      const s = d.seg, f = .9; d.act.sp.position.copy(V.B(s[0] + (s[2] - s[0]) * f, s[1] + (s[3] - s[1]) * f, d.z + 1.25));
      d.act.label = (d.want ? 'Close' : 'Open') + ' · ' + d.name;
    }
  }
  function set(d, open) { list.forEach((q) => { if (q === d || (q.name === d.name && q.lv === d.lv)) { q.want = open ? 1 : 0; place(q); } }); }    // both leaves of a double door

  // villa.js: the loaded doors.glb, already given its materials
  function attach(scene, root) {
    (V.layout.doors || []).forEach((src) => {
      const leaf = scene.getObjectByName(src.id); if (!leaf) return console.warn('[doors] no leaf for', src.id, src.name);
      const d = { ...src, k: src.open ? 1 : 0, want: src.open ? 1 : 0 };
      d.node = new T.Group(); d.node.name = 'door ' + d.name; d.node.add(leaf); root.add(d.node); list.push(d); place(d);
    });
  }
  // nav.js: things to look at and press
  function setup(nav) {
    const inv = new T.MeshBasicMaterial({ visible: false });
    list.forEach((d) => {
      const sp = new T.Object3D(), i = nav.acts.length;                  // no icon: the leaf itself is the button, its name shows while you look at it
      const hit = new T.Mesh(new T.BoxGeometry(d.w, d.h, .08), inv); hit.position.set(d.w / 2, d.h / 2, 0); d.node.add(hit);
      hit.userData = { t: 'act', i, noProbe: true }; nav.hits.push(hit); nav.markers.add(sp);
      const a = d.a * RAD, cx = d.x + Math.cos(a) * d.w / 2, cy = d.y + Math.sin(a) * d.w / 2;        // middle of the doorway
      d.act = { kind: 'door', lv: d.lv, sp, size: .17, run: () => set(d, !d.want), show: () => {
        const ex = nav.px - cx, ey = nav.py - cy, q = Math.hypot(ex, ey) || 1;
        return !nav.seated && !nav.liftSeq && nav.levelOf(nav.z) === d.lv && q < 3.4 && (q < .5 || nav.sight(nav.px, nav.py, cx + ex / q * .4, cy + ey / q * .4, nav.z, d));
      } };
      nav.acts.push(d.act); place(d);
    });
  }
  function tick(nav, dt) {
    const lv = nav.levelOf(nav.z);
    list.forEach((d) => {
      d.node.visible = Math.abs(d.lv - lv) < 2 || lv === 0;
      if (d.k === d.want) return;
      const k = d.want ? Math.min(1, d.k + dt / .8) : Math.max(0, d.k - dt / .8);
      // a closing door waits for whoever stands in its way
      if (!d.want && d.lv === lv) { const q = dist(nav.px, nav.py, pose(d, k)); if (q < BODY + .06 && q < dist(nav.px, nav.py, d.seg)) return; }
      d.k = k; place(d);
    });
  }
  // voice: which = 'all' or the closest one
  function command(open, all) {
    const n = V.nav, lv = n.levelOf(n.z), near = list.filter((d) => d.lv === lv).sort((a, b) => dist(n.px, n.py, pose(a, 0)) - dist(n.px, n.py, pose(b, 0)));
    const pick = all ? list : near.slice(0, 1); pick.forEach((d) => set(d, open)); return pick.length ? (all ? 'All doors' : pick[0].name) : null;
  }
  V.doors = { list, attach, setup, tick, blocks, hides, set, command, pose };
})();
