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
    // desktop minimap only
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

  /* ---------------- in the headset: look down to open the style dashboard ---------------- */
  let show = 0, styleTex = null, styleCtx = null, stylePlate = null, styleMat = null, gazeStyle = false, styleStateKey = '';
  function drawStyleDock(hot, custom) {
    if (!styleCtx) return;
    const x = styleCtx, W = 384, H = 112;
    x.clearRect(0, 0, W, H);
    x.fillStyle = hot ? 'rgba(185,144,92,.97)' : 'rgba(30,22,17,.92)';
    x.beginPath(); x.roundRect(4, 4, W - 8, H - 8, 52); x.fill();
    x.lineWidth = hot ? 6 : 4; x.strokeStyle = hot ? '#FBF8F3' : '#B9905C'; x.stroke();
    const ink = hot ? '#2B1E16' : '#FBF8F3';
    x.strokeStyle = ink; x.lineWidth = 7; x.lineCap = x.lineJoin = 'round';
    x.beginPath(); x.moveTo(76, 32); x.lineTo(54, 56); x.stroke();
    x.fillStyle = ink; x.beginPath(); x.moveTo(50, 56); x.bezierCurveTo(36, 58, 42, 74, 30, 78); x.bezierCurveTo(46, 84, 60, 76, 56, 62); x.fill();
    x.fillStyle = ink; x.font = '600 32px Jost, Helvetica, Arial, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle';
    x.fillText('Style room', 214, 58);
    if (custom) { x.fillStyle = hot ? '#2B1E16' : '#B9905C'; x.beginPath(); x.arc(340, 56, 9, 0, 7); x.fill(); }
    styleTex.needsUpdate = true;
  }
  function makeStylePlate(scene3) {
    const c = document.createElement('canvas'); c.width = 384; c.height = 112; styleCtx = c.getContext('2d');
    styleTex = new T.CanvasTexture(c); styleTex.colorSpace = T.SRGBColorSpace;
    styleMat = new T.MeshBasicMaterial({ map: styleTex, transparent: true, opacity: 0, depthTest: false, depthWrite: false, toneMapped: false });
    stylePlate = new T.Mesh(new T.PlaneGeometry(.24, .07), styleMat);
    stylePlate.renderOrder = 996; stylePlate.visible = false; stylePlate.userData.noProbe = true; scene3.add(stylePlate);
    drawStyleDock(false, false);
  }
  const rc = new T.Raycaster(), cp = new T.Vector3(), cq = new T.Quaternion(), fw = new T.Vector3();
  AFRAME.registerComponent('minimap', {
    tick(t, dt) {
      const n = V.nav; if (!n || !n.ready || !V.grid) return;
      const sc = this.el.sceneEl, vr = sc.is('vr-mode');
      if (!vr && t - lastDraw > 90) { lastDraw = t; draw(); }
      if (!stylePlate) makeStylePlate(sc.object3D);
      const cam = sc.camera; cam.getWorldPosition(cp); cam.getWorldQuaternion(cq); fw.set(0, 0, -1).applyQuaternion(cq);
      const hasStyle = !!(V.style && V.style.available && V.style.available());
      const want = vr && hasStyle && !n.modal && fw.y < -.55 ? 1 : 0;   // looking down in VR (hidden while modal is open)
      show += (want - show) * Math.min(1, dt / (want ? 180 : 260));
      styleMat.opacity = show; stylePlate.visible = hasStyle && show > .02;
      if (stylePlate.visible) {
        const hx = fw.x, hz = fw.z, hl = Math.hypot(hx, hz) || 1;
        stylePlate.position.set(cp.x + hx / hl * .44, cp.y - .39, cp.z + hz / hl * .44);
        stylePlate.lookAt(cp);
        rc.set(cp, fw);
        const sh = !!rc.intersectObject(stylePlate)[0];
        const custom = Object.values(V.style.state || {}).some((v) => v && v !== 'original');
        const key = (sh ? '1' : '0') + (custom ? '1' : '0');
        if (key !== styleStateKey) { styleStateKey = key; drawStyleDock(sh, custom); }
        stylePlate.scale.setScalar(sh ? 1.08 : 1);
        if (sh !== gazeStyle) { gazeStyle = sh; if (sh && V.voice) V.voice.say('Style room · press to open', false, 1500); }
      } else gazeStyle = false;
    },
  });
  const add = () => document.querySelector('a-scene').setAttribute('minimap', '');
  document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', add) : add();
  // headset: pressing while looking at the Style pill opens the style dashboard
  const hook = () => {
    if (!V.nav || !V.nav.ready) return setTimeout(hook, 300);
    const n = V.nav, confirm = n.confirm.bind(n);
    n.confirm = () => (!n.modal && show > .5 && gazeStyle && V.style && V.style.openPicker ? V.style.openPicker() : confirm());
  };
  hook();
  V.minimap = { draw, toPlan, toDisp, roomAt, canvas: disp };
})();
