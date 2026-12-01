/* Mini-map: a small round map of the floor you are on, turning with you (the way you face is always up), about 7 m
   around you, with the room names. The floor shape is the walkable heightfield (assets/nav.bin), so it matches the
   3D model exactly; room names come from assets/rooms.json.
   Screen: top-left under the room name, 150 px (110 px on phones); click a room to go there; the small button shrinks
   it to a dot. Headset: hidden in the normal view; it rises like a tablet held at the waist only when you look down,
   and fades when you look up; look at a room on it and press the button to go there. */
(function () {
  const T = AFRAME.THREE, V = (window.V = window.V || {});
  const PPM = 22, RANGE = 4.8, SIZE = 300;              // level image pixels per metre, metres shown edge to centre, display canvas px
  const levelImg = {};                                  // level index -> { c: canvas, x0, y0 } (plan metres of the image's top-left)
  let ROOMS = [];
  fetch('assets/rooms.json').then((r) => r.json()).then((j) => { ROOMS = j.rooms || []; for (const k in levelImg) delete levelImg[k]; }).catch(() => {});

  /* ---------------- one image per floor, from the walkable floor ---------------- */
  function buildLevel(lv) {
    const G = V.grid, z = V.nav.LZ[lv]; if (!G) return null;
    let i0 = G.nx, i1 = 0, j0 = G.ny, j1 = 0; const ok = new Uint8Array(G.n);
    for (let j = 0; j < G.ny; j++) for (let i = 0; i < G.nx; i++) {
      const c = j * G.nx + i;
      for (let k = 0; k < G.k; k++) { const v = G.H[k * G.n + c]; if (v && Math.abs(v / 1000 - G.offset - z) < .32) { ok[c] = 1; break; } }
      if (ok[c]) { if (i < i0) i0 = i; if (i > i1) i1 = i; if (j < j0) j0 = j; if (j > j1) j1 = j; }
    }
    if (i1 < i0) return null;
    const pad = 2, s = G.cell * PPM, W = Math.ceil((i1 - i0 + 1 + 2 * pad) * s), H = Math.ceil((j1 - j0 + 1 + 2 * pad) * s);
    const c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d');
    const X0 = G.x0 + (i0 - pad) * G.cell, Y1 = G.y0 + (j1 + 1 + pad) * G.cell;
    x.fillStyle = 'rgba(214,198,174,.95)';                  // each room's floor, so furniture does not punch holes
    for (const r of ROOMS) if (r.lv === lv) x.fillRect((r.rect[0] - X0) * PPM, (Y1 - r.rect[3]) * PPM, (r.rect[2] - r.rect[0]) * PPM, (r.rect[3] - r.rect[1]) * PPM);
    x.fillStyle = 'rgba(241,231,214,.95)';
    for (let j = j0; j <= j1; j++) for (let i = i0; i <= i1; i++) if (ok[j * G.nx + i])
      x.fillRect((i - i0 + pad) * s, H - (j - j0 + pad + 1) * s, Math.ceil(s) + .5, Math.ceil(s) + .5);   // image y grows down = plan y grows up
    return { c, x0: G.x0 + (i0 - pad) * G.cell, y1: G.y0 + (j1 + 1 + pad) * G.cell };
  }
  const level = (lv) => (lv in levelImg ? levelImg[lv] : (levelImg[lv] = buildLevel(lv)));

  /* ---------------- the round display (shared by the page and the headset) ---------------- */
  const disp = document.createElement('canvas'); disp.width = disp.height = SIZE; const dx = disp.getContext('2d');
  const scale = SIZE / 2 / RANGE;                       // display px per metre
  let heading = 0, lastDraw = 0;
  // plan point <-> display point (centre = you, your facing direction up)
  function toDisp(px, py) {
    const n = V.nav, ex = px - n.px, ey = py - n.py, c = Math.cos(heading), s = Math.sin(heading);
    const rx = ex * c + ey * s, ry = -ex * s + ey * c;    // rotate so the facing direction becomes +y
    return [SIZE / 2 + rx * scale, SIZE / 2 - ry * scale];
  }
  function toPlan(u, v) {
    const n = V.nav, rx = (u - SIZE / 2) / scale, ry = (SIZE / 2 - v) / scale, c = Math.cos(heading), s = Math.sin(heading);
    return [n.px + rx * c - ry * s, n.py + rx * s + ry * c];
  }
  function draw() {
    const n = V.nav; if (!n || !n.ready) return;
    const cam = n.el.sceneEl.camera, f = new T.Vector3(0, 0, -1).applyQuaternion(cam.getWorldQuaternion(new T.Quaternion()));
    heading = Math.atan2(-f.z, f.x) - Math.PI / 2;      // angle of the facing direction in plan coords, minus "up"
    const lv = n.levelOf(n.z), L = level(lv), x = dx;
    x.clearRect(0, 0, SIZE, SIZE);
    x.save(); x.beginPath(); x.arc(SIZE / 2, SIZE / 2, SIZE / 2 - 3, 0, 7); x.clip();
    x.fillStyle = 'rgba(30,22,17,.86)'; x.fillRect(0, 0, SIZE, SIZE);
    if (L) {                                             // the floor image, rotated about you
      x.save(); x.translate(SIZE / 2, SIZE / 2); x.rotate(heading); x.scale(scale / PPM, scale / PPM);
      x.drawImage(L.c, (L.x0 - n.px) * PPM, -(L.y1 - n.py) * PPM); x.restore();
    }
    // room names, upright
    x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = '600 23px Jost, Helvetica, sans-serif'; x.lineJoin = 'round';
    for (const r of ROOMS) {
      if (r.lv !== lv) continue;
      const [cx, cy] = toDisp((r.rect[0] + r.rect[2]) / 2, (r.rect[1] + r.rect[3]) / 2);
      if (Math.hypot(cx - SIZE / 2, cy - SIZE / 2) > SIZE / 2 - 26) continue;
      const here = n.px > r.rect[0] && n.px < r.rect[2] && n.py > r.rect[1] && n.py < r.rect[3];
      const ty = here ? cy - 34 : cy;                       // your own room's name sits above your dot
      const lines = r.name.split(' ').reduce((acc, w) => (acc.length && (acc[acc.length - 1] + ' ' + w).length <= 9 ? (acc[acc.length - 1] += ' ' + w, acc) : (acc.push(w), acc)), []);
      const hw = Math.max(...lines.map((t) => x.measureText(t).width)) / 2 + 4, hh = lines.length * 12 + 4, R = SIZE / 2 - 6;
      if ([[-hw, -hh], [hw, -hh], [-hw, hh], [hw, hh]].some(([a, b]) => Math.hypot(cx + a - SIZE / 2, ty + b - SIZE / 2) > R)) continue;   // whole name inside the circle, or none
      lines.forEach((t, i, a) => { const yy = ty + (i - (a.length - 1) / 2) * 24; x.strokeStyle = 'rgba(241,231,214,.9)'; x.lineWidth = 5; x.strokeText(t, cx, yy);
          x.fillStyle = here ? '#8A6233' : '#2B1E16'; x.fillText(t, cx, yy); });
    }
    // you: a cone for the view and a dot
    const g = x.createRadialGradient(SIZE / 2, SIZE / 2, 4, SIZE / 2, SIZE / 2, 70);
    g.addColorStop(0, 'rgba(185,144,92,.55)'); g.addColorStop(1, 'rgba(185,144,92,0)');
    x.fillStyle = g; x.beginPath(); x.moveTo(SIZE / 2, SIZE / 2); x.arc(SIZE / 2, SIZE / 2, 70, -Math.PI / 2 - .55, -Math.PI / 2 + .55); x.closePath(); x.fill();
    x.fillStyle = '#B9905C'; x.strokeStyle = '#FBF8F3'; x.lineWidth = 3; x.beginPath(); x.arc(SIZE / 2, SIZE / 2, 8, 0, 7); x.fill(); x.stroke();
    x.restore();
    x.strokeStyle = 'rgba(185,144,92,.8)'; x.lineWidth = 3; x.beginPath(); x.arc(SIZE / 2, SIZE / 2, SIZE / 2 - 3, 0, 7); x.stroke();
    if (tex) tex.needsUpdate = true;
  }
  function roomAt(px, py) {
    const lv = V.nav.levelOf(V.nav.z); let best = null, ba = 1e9;
    for (const r of ROOMS) {
      if (r.lv !== lv || !r.spot || px < r.rect[0] || px > r.rect[2] || py < r.rect[1] || py > r.rect[3]) continue;
      const a = (r.rect[2] - r.rect[0]) * (r.rect[3] - r.rect[1]); if (a < ba) { ba = a; best = r; }
    }
    return best;
  }
  function goRoom(r) {
    const i = V.layout.spots.findIndex((s) => s.name === r.spot);
    if (i >= 0 && V.guided !== 'client') V.nav.go(i);
  }

  /* ---------------- on the page ---------------- */
  const css = document.createElement('style');
  css.textContent = `
  #minimap{position:fixed;left:16px;top:84px;z-index:10;width:150px;height:150px;display:none}
  #minimap canvas{width:100%;height:100%;cursor:pointer;display:block;border-radius:50%;box-shadow:0 2px 14px rgba(0,0,0,.35)}
  #minimap button{position:absolute;right:-2px;top:-2px;width:22px;height:22px;border-radius:50%;border:1px solid rgba(185,144,92,.7);background:rgba(36,26,20,.9);color:#FBF8F3;font:600 13px/1 Jost,sans-serif;cursor:pointer;padding:0}
  body.ready:not(.vr) #minimap{display:block}
  body.map-min #minimap{width:34px;height:34px} body.map-min #minimap canvas{opacity:.85}
  @media (max-width:760px){#minimap{width:110px;height:110px;top:70px}} @media (max-height:420px){#minimap{width:96px;height:96px;top:64px}}`;
  document.head.appendChild(css);
  const box = document.createElement('div'); box.id = 'minimap'; box.setAttribute('aria-label', 'Map of this floor');
  const fold = document.createElement('button'); fold.setAttribute('aria-label', 'Shrink or open the map');
  box.append(disp, fold);
  const setMin = (on) => { document.body.classList.toggle('map-min', on); fold.textContent = on ? '+' : '–'; try { localStorage.setItem('mapMin', on ? '1' : ''); } catch (_) {} };
  fold.onclick = (e) => { e.stopPropagation(); setMin(!document.body.classList.contains('map-min')); };
  disp.addEventListener('click', (e) => {
    e.stopPropagation();
    if (document.body.classList.contains('map-min')) return setMin(false);
    const b = disp.getBoundingClientRect(), u = (e.clientX - b.left) / b.width * SIZE, v = (e.clientY - b.top) / b.height * SIZE;
    const [px, py] = toPlan(u, v), r = roomAt(px, py); if (r) goRoom(r);
  });
  box.addEventListener('pointerdown', (e) => e.stopPropagation());
  const mount = () => { document.body.appendChild(box); let m = false; try { m = localStorage.getItem('mapMin') === '1'; } catch (_) {} setMin(m); };
  document.body ? mount() : document.addEventListener('DOMContentLoaded', mount);

  /* ---------------- in the headset: a tablet at the waist, only when you look down ---------------- */
  let tex = null, plate = null, plateMat = null, show = 0, gazeRoom = null;
  function makePlate(scene3) {
    tex = new T.CanvasTexture(disp); tex.colorSpace = T.SRGBColorSpace;
    plateMat = new T.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0, depthTest: false, depthWrite: false, toneMapped: false });
    plate = new T.Mesh(new T.CircleGeometry(.15, 64), plateMat);         // 30 cm across, about half a metre away
    plate.renderOrder = 995; plate.visible = false; plate.userData.noProbe = true; scene3.add(plate);
    // UVs of a circle geometry map its square to 0..1, matching the display canvas
  }
  const rc = new T.Raycaster(), cp = new T.Vector3(), cq = new T.Quaternion(), fw = new T.Vector3();
  AFRAME.registerComponent('minimap', {
    tick(t, dt) {
      const n = V.nav; if (!n || !n.ready || !V.grid) return;
      const sc = this.el.sceneEl, vr = sc.is('vr-mode');
      if (t - lastDraw > (vr && show < .01 ? 400 : 90)) { lastDraw = t; draw(); }
      if (!plate) makePlate(sc.object3D);
      const cam = sc.camera; cam.getWorldPosition(cp); cam.getWorldQuaternion(cq); fw.set(0, 0, -1).applyQuaternion(cq);
      const want = vr && fw.y < -.62 ? 1 : 0;                        // looking down more than about 38 degrees
      show += (want - show) * Math.min(1, dt / (want ? 180 : 260));
      plateMat.opacity = show; plate.visible = show > .02;
      if (plate.visible) {
        const hx = fw.x, hz = fw.z, hl = Math.hypot(hx, hz) || 1;    // in front of the body, below the eyes, facing them
        plate.position.set(cp.x + hx / hl * .3, cp.y - .5, cp.z + hz / hl * .3);
        plate.lookAt(cp);
        rc.set(cp, fw); const h = rc.intersectObject(plate)[0];       // which room the gaze is on
        const r = h && h.uv ? roomAt(...toPlan(h.uv.x * SIZE, (1 - h.uv.y) * SIZE)) : null;
        if (r !== gazeRoom) { gazeRoom = r; if (r && V.voice) V.voice.say('Map · ' + r.name + ' · press to go', false, 1500); }
      } else gazeRoom = null;
    },
  });
  const add = () => document.querySelector('a-scene').setAttribute('minimap', '');
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', add) : add();
  // headset: the button goes to the room you are looking at on the map (before anything else)
  const hook = () => {
    if (!V.nav || !V.nav.ready) return setTimeout(hook, 300);
    const n = V.nav, confirm = n.confirm.bind(n);
    n.confirm = () => (gazeRoom && show > .5 ? goRoom(gazeRoom) : confirm());
  };
  hook();
  V.minimap = { draw, toPlan, toDisp, roomAt, canvas: disp };
})();
