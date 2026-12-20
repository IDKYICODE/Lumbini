/* Navigation for the villa (adapted from office-vr): walk relative to where you look, collide with walls and
   furniture, climb the stairs (height follows the flight), teleport rings with a fade, a working lift between
   floors, comfort vignette, gaze reticle, HUD room chips, guided next/previous room on the remote.
   Inputs: Bluetooth gamepad axes + d-pad + buttons, WASD/arrows, Enter/Space, N/P, taps/clicks.
   The walkable plan comes from build/layout.json (Blender plan coords: x east, y north, z up). ?debug shows input. */
(function () {
  const T = AFRAME.THREE;
  const V = (window.V = window.V || {});
  const R = .22, SPEED = 1.35, DEAD = .18, STEP = .42;
  const cnv = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
  const ctex = (c) => { const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; return t; };
  function radial(inner, outer, a) {
    const c = cnv(128, 128), x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 64 * inner, 64, 64, 64 * outer);
    g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(1, `rgba(0,0,0,${a})`); x.fillStyle = g; x.fillRect(0, 0, 128, 128);
    return new T.CanvasTexture(c);
  }
  function drawLabel(c, text, sub) {
    const x = c.getContext('2d'); x.clearRect(0, 0, 512, 160);
    x.fillStyle = 'rgba(43,30,22,0.8)'; x.beginPath(); x.roundRect(8, 30, 496, sub ? 104 : 84, 42); x.fill();
    x.strokeStyle = 'rgba(185,144,92,.9)'; x.lineWidth = 3; x.stroke();
    x.fillStyle = '#FBF8F3'; x.font = '500 44px Jost, Helvetica, Arial, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle';
    x.fillText(text, 256, sub ? 70 : 72);
    if (sub) { x.fillStyle = '#D9C4A4'; x.font = '500 22px Jost, Helvetica, Arial, sans-serif'; x.fillText(sub.toUpperCase(), 256, 110); }
  }
  function label(text, sub) { const c = cnv(512, 160); drawLabel(c, text, sub); return ctex(c); }
  function liftIcon(txt) {
    const c = cnv(128, 128), x = c.getContext('2d');
    x.fillStyle = 'rgba(43,30,22,0.85)'; x.beginPath(); x.arc(64, 64, 58, 0, 7); x.fill();
    x.lineWidth = 5; x.strokeStyle = '#B9905C'; x.stroke();
    x.fillStyle = '#FBF8F3'; x.font = '600 54px Jost, Helvetica, Arial, sans-serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(txt, 64, 68);
    return ctex(c);
  }
  function seatIcon() {           // round badge with a chair (side view)
    const c = cnv(128, 128), x = c.getContext('2d');
    x.fillStyle = 'rgba(43,30,22,0.85)'; x.beginPath(); x.arc(64, 64, 58, 0, 7); x.fill();
    x.lineWidth = 5; x.strokeStyle = '#B9905C'; x.stroke();
    x.strokeStyle = '#FBF8F3'; x.lineWidth = 8; x.lineCap = x.lineJoin = 'round';
    x.beginPath(); x.moveTo(46, 32); x.lineTo(46, 72); x.lineTo(84, 72); x.stroke();
    x.beginPath(); x.moveTo(52, 72); x.lineTo(52, 96); x.moveTo(80, 72); x.lineTo(80, 96); x.stroke();
    return ctex(c);
  }
  function beamTex() {
    const c = cnv(4, 64), x = c.getContext('2d'), g = x.createLinearGradient(0, 0, 0, 64);
    g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(1, 'rgba(255,255,255,0.9)'); x.fillStyle = g; x.fillRect(0, 0, 4, 64);
    return new T.CanvasTexture(c);
  }

  AFRAME.registerComponent('villa-nav', {
    init() {
      this.keys = {}; this.vel = new T.Vector2(); this.fade = 0; this.fadeDir = 0; this.pending = null; this.ready = false;
      this.prevBtn = []; this.target = null; this.targetPoint = new T.Vector3(); this.vig = 0; this.z = 0; this.zShow = 0; this.spotIdx = 0;
      this._q = new T.Quaternion(); this._f = new T.Vector3(); this._o = new T.Vector3(); this._e = new T.Euler(); this._ray = new T.Raycaster(); this._ndc = new T.Vector2();
      this.cam = document.getElementById('cam');
      const isConfirm = (c) => c === 'Enter' || c === 'Space' || c === 'NumpadEnter' || c === 'KeyE';
      window.addEventListener('keydown', (e) => {
        this.keys[e.code] = true; this.lastKey = e.code + (e.key ? ' / ' + e.key : '');
        if (!this.ready || e.repeat) return;
        if (isConfirm(e.code)) this.confirm();
        if (e.code === 'KeyN' || e.code === 'PageDown' || e.key === 'MediaTrackNext' || e.code === 'MediaTrackNext') this.step(1);
        if (e.code === 'KeyP' || e.code === 'PageUp' || e.key === 'MediaTrackPrevious' || e.code === 'MediaTrackPrevious') this.step(-1);
        if (e.code === 'KeyL') this.toggleMood();
        if (e.code === 'KeyX' && V.voice) { if (V.voice.holdStart) V.voice.holdStart(); else V.voice.start(); }          // hold X and speak
        if (e.key === 'AudioVolumeUp') this.step(1);
        if (e.key === 'AudioVolumeDown') this.step(-1);
        if (/^Arrow|Space|PageUp|PageDown/.test(e.code)) e.preventDefault();
      });
      window.addEventListener('keyup', (e) => { this.keys[e.code] = false; if (e.code === 'KeyX' && V.voice) { if (V.voice.holdStop) V.voice.holdStop(); else V.voice.stop(); } });
      window.addEventListener('blur', () => { this.keys = {}; if (V.voice && V.voice.holdStop) V.voice.holdStop(); });
      // in VR mode, only a clean tap/click confirms; dragging to look around must not select whatever you hovered over
      let vrDown = null, vrDragAt = 0, vrEnterAt = 0;
      window.addEventListener('pointerdown', (e) => { vrDown = { x: e.clientX, y: e.clientY, t: performance.now(), id: e.pointerId }; });
      window.addEventListener('pointermove', (e) => { if (vrDown && e.pointerId === vrDown.id && Math.hypot(e.clientX - vrDown.x, e.clientY - vrDown.y) > 8) vrDragAt = performance.now(); });
      window.addEventListener('pointerup', (e) => { if (vrDown && e.pointerId === vrDown.id) { if (Math.hypot(e.clientX - vrDown.x, e.clientY - vrDown.y) > 8 || performance.now() - vrDown.t > 400) vrDragAt = performance.now(); vrDown = null; } });
      window.addEventListener('click', (e) => {
        if (!this.ready || !this.el.sceneEl.is('vr-mode') || e.target.closest('#hud, .a-enter-vr')) return;
        if (performance.now() - vrDragAt < 250 || performance.now() - vrEnterAt < 500) return;
        this.confirm();
      });
      this.touchUI = 'ontouchstart' in window || navigator.maxTouchPoints > 0 || /[?&]touch/.test(location.search);
      if (this.touchUI) document.body.classList.add('touch');
      const sceneEl = this.el.sceneEl;
      sceneEl.addEventListener('enter-vr', () => { vrEnterAt = performance.now(); document.body.classList.add('vr'); });
      sceneEl.addEventListener('exit-vr', () => document.body.classList.remove('vr'));
      sceneEl.addEventListener('villa-ready', () => this.setup(), { once: true });
      V.nav = this;
    },

    /* ---------------- walkable plan ---------------- */
    prepPlan() {
      const L = V.layout, LZ = L.levelsZ || L.levels.map((l) => l.z);
      this.LZ = LZ; this.G = V.grid;
      if (this.G) return;                      // the computed heightfield replaces walk areas and collision boxes
      // surfaces: {r:[x0,y0,x1,y1], z(x,y)} ; walk rects carry a level (its floor height) or an explicit height
      this.surf = L.walk.map((w) => { const z = w.length > 5 ? w[5] : LZ[w[0]]; return { r: w.slice(1, 5), lv: w[0], z: () => z }; });
      L.ramps.forEach((rp) => {
        const [x0, y0, x1, y1] = rp.r, ax = rp.axis.replace('-', ''), neg = rp.axis[0] === '-';
        this.surf.push({ r: rp.r, ramp: true, z: (x, y) => {
          let t = ax === 'x' ? (x - x0) / (x1 - x0) : (y - y0) / (y1 - y0); t = Math.min(1, Math.max(0, neg ? 1 - t : t));
          return rp.z0 + (rp.z1 - rp.z0) * t;
        } });
      });
      this.blocks = L.block.map((b) => ({ lv: b[0], z: LZ[b[0]], r: b.slice(1) }));
    },
    surfaceAt(x, y, zNear) {       // best surface height near zNear at (x, y), or null
      const G = this.G;
      if (G) {
        const i = Math.floor((x - G.x0) / G.cell), j = Math.floor((y - G.y0) / G.cell);
        if (i < 0 || j < 0 || i >= G.nx || j >= G.ny) return null;
        let best = null, bd = 1e9; const c = j * G.nx + i;
        for (let k = 0; k < G.k; k++) {
          const v = G.H[k * G.n + c]; if (!v) continue;
          const h = v / 1000 - G.offset, d = Math.abs(h - zNear);
          if (d <= .32 && d < bd) { bd = d; best = h; }
        }
        return best;
      }
      let best = null;
      for (const s of this.surf) {
        const r = s.r; if (x < r[0] || x > r[2] || y < r[1] || y > r[3]) continue;
        const z = s.z(x, y);      // highest surface within a step: lets you climb onto steps that sit over the garden
        if (Math.abs(z - zNear) <= STEP && (best === null || z > best)) best = z;
      }
      return best;
    },
    blocked(x, y, z) {
      for (const b of this.blocks) {
        if (b.lv !== this.levelOf(z)) continue;      // obstacles belong to one floor only (the porch is just 0.45 m above the garden)
        const r = b.r; if (x > r[0] - R && x < r[2] + R && y > r[1] - R && y < r[3] + R) return true;
      }
      return false;
    },
    standable(x, y, zNear) {       // returns the height if a body can stand here
      if (this.G) {                                       // body radius is already built into the grid; doors move, so they are checked live
        const h = this.surfaceAt(x, y, zNear); return h !== null && this.px !== undefined && V.doors && V.doors.blocks(this.px, this.py, x, y, this.levelOf(h)) ? null : h;
      }
      const z = this.surfaceAt(x, y, zNear); if (z === null) return null;
      for (let k = 0; k < 8; k++) {
        const a = (k / 8) * Math.PI * 2, px = x + Math.cos(a) * R, py = y + Math.sin(a) * R;
        if (this.surfaceAt(px, py, z) === null) return null;
      }
      return this.blocked(x, y, z) ? null : z;
    },
    sight(x0, y0, x1, y1, z, door) {     // 2D line of sight across walkable floor (walls are the gaps between walk areas)
      if (V.doors && V.doors.hides(x0, y0, x1, y1, this.levelOf(z), door)) return false;      // a shut door hides the room behind it
      const G = this.G;
      if (G) {                     // eye-height see-through bits per floor
        const bit = 1 << this.levelOf(z), n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) / (G.cell * .7));
        for (let s = 1; s < n; s++) {
          const t = s / n, i = Math.floor((x0 + (x1 - x0) * t - G.x0) / G.cell), j = Math.floor((y0 + (y1 - y0) * t - G.y0) / G.cell);
          if (i < 0 || j < 0 || i >= G.nx || j >= G.ny || !(G.SEE[j * G.nx + i] & bit)) return false;
        }
        return true;
      }
      const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) / .18);
      for (let i = 1; i < n; i++) { const t = i / n; if (this.surfaceAt(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z) === null) return false; }
      return true;
    },
    // one walking step: straight on; else slide along the wall; else, when an edge (door frame, chair, corner) is in the way and the
    // floor beside it is open, step round it. Head-on into a wall you simply stop.
    walk(dt) {
      const v = this.vel, sp = Math.hypot(v.x, v.y), ux = v.x / sp, uy = v.y / sp, go = sp * dt;
      const to = (x, y) => { const z = this.standable(x, y, this.z); if (z === null) return false; this.px = x; this.py = y; this.z = z; return true; };
      if (to(this.px + v.x * dt, this.py + v.y * dt)) return;
      const xf = Math.abs(ux) >= Math.abs(uy), slide = (ax) => (ax ? Math.abs(ux) > .05 && to(this.px + v.x * dt, this.py) : Math.abs(uy) > .05 && to(this.px, this.py + v.y * dt));
      if (slide(xf)) return;
      const W = [[xf ? 0 : 1, xf ? 1 : 0], [-uy, ux]];                         // sideways: straight along the wall, then square to the way you look
      for (let s = .04; s <= .36; s += .04) for (const [wx, wy] of W) for (const k of (this.side === -1 ? [-1, 1] : [1, -1])) {
        const qx = wx * k, qy = wy * k, x = this.px + qx * s, y = this.py + qy * s;
        if (this.standable(x, y, this.z) === null || this.standable(x + ux * .16, y + uy * .16, this.z) === null) continue;
        if (to(this.px + qx * go * .8, this.py + qy * go * .8)) { this.side = k; return; }
      }
      if (slide(!xf)) return;
      v.set(0, 0);
    },
    levelOf(z) { let bi = 0, bd = 1e9; this.LZ.forEach((lz, i) => { const d = Math.abs(lz - z); if (d < bd) { bd = d; bi = i; } }); return bi; },

    setup() {
      this.prepPlan();
      const sceneEl = this.el.sceneEl, cam = this.cam.object3D;
      const ov = (geo, mat, z, order) => { const m = new T.Mesh(geo, mat); m.position.z = z; m.renderOrder = order; m.frustumCulled = false; cam.add(m); return m; };
      const base = { transparent: true, depthTest: false, depthWrite: false, fog: false, toneMapped: false };
      this.fadeMat = new T.MeshBasicMaterial({ ...base, color: 0x120c08, opacity: 1 }); this.fade = 1; this.fadeDir = -1;
      this.fadeMesh = ov(new T.PlaneGeometry(3, 3), this.fadeMat, -.2, 1000);
      this.vigMat = new T.MeshBasicMaterial({ ...base, map: radial(.5, 1, .92), opacity: 0 }); this.vigMesh = ov(new T.PlaneGeometry(.9, .9), this.vigMat, -.25, 999); this.vigMesh.visible = false;
      this.retMat = new T.MeshBasicMaterial({ ...base, color: 0xffffff, opacity: .85 }); this.ret = ov(new T.RingGeometry(.007, .011, 32), this.retMat, -1, 998);
      // teleport rings
      this.markers = new T.Group(); this.markers.userData.noProbe = true; this.hits = []; const beam = beamTex();
      const floorName = (lv) => (V.layout.levels[lv] || {}).name || '';
      this.spots = V.layout.spots.map((s, i) => {
        const z = this.LZ[s.lv], g = new T.Group(); g.position.copy(V.B(s.x, s.y, z));
        const ringMat = new T.MeshBasicMaterial({ color: 0xF1D7AE, transparent: true, opacity: .9, depthWrite: false, toneMapped: false });
        const ring = new T.Mesh(new T.RingGeometry(.3, .36, 48).rotateX(-Math.PI / 2), ringMat); ring.position.y = .03;
        const disc = new T.Mesh(new T.CircleGeometry(.3, 40).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ color: 0xF1D7AE, transparent: true, opacity: .14, depthWrite: false, toneMapped: false })); disc.position.y = .028;
        const bm = new T.MeshBasicMaterial({ map: beam, color: 0xF1D7AE, transparent: true, opacity: .08, depthWrite: false, side: T.DoubleSide, toneMapped: false });
        const bc = new T.Mesh(new T.CylinderGeometry(.16, .3, 1.3, 24, 1, true), bm); bc.position.y = .66;
        const sp = new T.Sprite(new T.SpriteMaterial({ map: label(s.name), transparent: true, depthWrite: false, toneMapped: false }));
        sp.scale.set(.8, .25, 1); sp.position.y = 1.5;
        const inv = new T.MeshBasicMaterial({ visible: false });
        const hitDisc = new T.Mesh(new T.CircleGeometry(.6, 20).rotateX(-Math.PI / 2), inv); hitDisc.position.y = .04;
        const hitPole = new T.Mesh(new T.CylinderGeometry(.22, .22, 1.6, 10), inv); hitPole.position.y = .8;
        [hitDisc, hitPole, sp].forEach((h) => { h.userData = { t: 'spot', i }; this.hits.push(h); });
        g.add(disc, ring, bc, sp, hitDisc, hitPole); this.markers.add(g);
        g.userData = { ring, ringMat, beamMat: bm, sp, s, floor: floorName(s.lv) };
        return g;
      });
      // the lift: on each floor, badges for the other floors beside the lift door
      this.acts = [];
      const lift = V.layout.lift;
      if (lift) {
        // call panel fixed flat on the wall beside the lift doors (a billboard turned edge-on and cut into the wall
        // when seen from the side); the wall faces +x when lift.out > 0
        const sgn = Math.sign(lift.out || 1), ry = sgn * Math.PI / 2;
        // a solid 4.5 cm box from the wall outward, so it stands proud of the wooden slats (3.4 cm)
        const plateMat = new T.MeshBasicMaterial({ color: 0x2b2c2e, toneMapped: false });
        const face = (lv) => (lift.faces ? lift.faces[lift.levels.indexOf(lv)] : lift.x - sgn * .05);     // the wall surface on that floor
        lift.levels.forEach((lv) => {
          const nb = lift.levels.length - 1;
          const plate = new T.Mesh(new T.BoxGeometry(.27, .14 + nb * .25, .045), plateMat);
          plate.position.copy(V.B(face(lv) + sgn * .0225, lift.y + lift.badgeDy, this.LZ[lv] + 1.75 - (nb - 1) * .125)); plate.rotation.y = ry;
          plate.userData.noProbe = true; this.markers.add(plate);
        });
        lift.levels.forEach((lv) => lift.levels.forEach((to, k) => {
          if (to === lv) return;
          const sp = new T.Mesh(new T.PlaneGeometry(1, 1), new T.MeshBasicMaterial({ map: liftIcon(lift.labels[k]), transparent: true, depthWrite: false, toneMapped: false }));
          sp.rotation.y = ry;
          const n = lift.levels.indexOf(to) - (lift.levels.indexOf(to) > lift.levels.indexOf(lv) ? 1 : 0);
          sp.position.copy(V.B(face(lv) + sgn * .05, lift.y + lift.badgeDy, this.LZ[lv] + 1.75 - n * .25)); sp.scale.setScalar(.2);
          sp.userData = { t: 'act', i: this.acts.length }; this.markers.add(sp); this.hits.push(sp);
          this.acts.push({ kind: 'lift', lv, to, sp, label: 'Lift to ' + (V.layout.levels[to] || {}).name, size: .2 });
        }));
      }
      const chair = seatIcon();
      (V.layout.seats || []).forEach((s) => {
        const sp = new T.Sprite(new T.SpriteMaterial({ map: chair, transparent: true, depthWrite: false, toneMapped: false }));
        sp.position.copy(V.B(s.x, s.y, s.z + s.h + .45)); sp.scale.setScalar(.22);
        sp.userData = { t: 'act', i: this.acts.length }; this.markers.add(sp); this.hits.push(sp);
        this.acts.push({ kind: 'seat', lv: this.levelOf(s.z), s, sp, label: 'Sit · ' + s.name, size: .22 });
      });
      if (V.doors) V.doors.setup(this);
      if (V.furn) V.furn.setup(this);
      const standBtn = document.getElementById('stand'); if (standBtn) standBtn.onclick = (e) => { e.stopPropagation(); this.stand(); };
      this.hoverC = cnv(512, 160); this.hoverT = ctex(this.hoverC); this.hoverText = '';
      this.hover = new T.Sprite(new T.SpriteMaterial({ map: this.hoverT, transparent: true, depthWrite: false, depthTest: false, toneMapped: false }));
      this.hover.scale.set(.8, .25, 1); this.hover.renderOrder = 997; this.hover.visible = false; this.markers.add(this.hover);
      sceneEl.object3D.add(this.markers);
      this._ray.camera = this.cam.getObject3D('camera');
      this.setupHUD(); this.setupTouch(sceneEl); this.buildLiftDoors();
      if (V.Q.debug) { this.dbg = document.createElement('pre'); this.dbg.id = 'dbg'; document.body.appendChild(this.dbg); }
      const qs = new URLSearchParams(location.search), want = qs.get('spot');
      const startI = Math.max(0, want ? V.layout.spots.findIndex((s) => s.name.toLowerCase() === want.toLowerCase()) : V.layout.spots.findIndex((s) => s.start));
      this.place(startI);
      this.ready = true; document.body.classList.add('ready'); sceneEl.emit('nav-ready');
    },

    toggleMood() {
      if (this.moodBusy || this.pending) return;
      const next = V.mood === 'day' ? 'night' : 'day'; this.moodBusy = true;
      this.pending = { t: 'mood', mood: next }; this.fadeDir = 1;        // switch behind a short fade
    },
    setupHUD() {
      const mb = document.getElementById('mood');
      if (mb) mb.onclick = (e) => { e.stopPropagation(); this.toggleMood(); };
      this.el.sceneEl.addEventListener('mood', (e) => { const t = document.getElementById('moodTxt'); if (t) t.textContent = e.detail.mood === 'day' ? 'Day' : 'Evening'; });
      if (V.Q.debug) document.body.classList.add('debugging');
      const nav = document.getElementById('rooms'); if (!nav) return;
      let lastLv = -1; this.chips = [];
      V.layout.spots.forEach((s, i) => {
        if (s.lv !== lastLv && s.lv > 0) {
          const f = document.createElement('span'); f.className = 'fl'; f.textContent = { 1: 'Ground', 2: 'First', 3: 'Second' }[s.lv] || ''; nav.appendChild(f); lastLv = s.lv;
        }
        const b = document.createElement('button'); b.textContent = s.name; b.onclick = (e) => { e.stopPropagation(); this.go(i); };
        nav.appendChild(b); this.chips.push(b);
      });
      const hint = document.getElementById('hint');
      if (hint && this.touchUI) hint.textContent = 'Tap VR, put the phone in the headset · remote stick to walk · button to go where you look · hold button 3 and say “go to the pool”';
      else if (hint && V.voice && V.voice.supported) hint.textContent += V.agent && V.agent.ok ? ' · hold X or tap “Ask the guide” to talk' : ' · hold X and say “go to the kitchen”';
      const mic = document.getElementById('mic');
      if (mic && V.voice && V.voice.supported) {
        mic.onclick = (e) => { e.stopPropagation(); (V.agent && V.agent.ok) || !document.body.classList.contains('listening') ? V.voice.start() : V.voice.stop(); };
        document.body.classList.add('voice');
        if (this.touchUI) V.voice.primeMic();               // ask for the microphone now: the prompt cannot show inside the headset
      }
    },
    setupTouch(sceneEl) {
      const cv = sceneEl.canvas; let down = null; cv.style.touchAction = 'none';
      cv.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY, t: performance.now(), id: e.pointerId }; });
      cv.addEventListener('pointerup', (e) => {
        if (!down || e.pointerId !== down.id) return;
        const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y), dt = performance.now() - down.t; down = null;
        if (moved < 12 && dt < 400) this.tap(e.clientX, e.clientY);
      });
    },

    /* ---------------- picking ---------------- */
    visibleHit(ud) { return ud.t === 'spot' ? this.spots[ud.i].visible : this.acts[ud.i].sp.visible; },
    tap(x, y) {
      if (this.fadeDir !== 0 || this.el.sceneEl.is('vr-mode')) return;
      const r = this.el.sceneEl.canvas.getBoundingClientRect();
      this._ndc.set(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1);
      this._ray.setFromCamera(this._ndc, this._ray.camera); this._ray.far = 30;
      for (const h of this._ray.intersectObjects(this.hits, false)) { if (this.visibleHit(h.object.userData)) { this.activate(h.object.userData); return; } }
    },
    // this.modal (the headset style picker) takes over the button and the gaze while it is open: { hits, confirm, look }
    confirm() { if (this.modal) this.modal.confirm(this.target); else if (this.target) this.activate(this.target); else if (this.seated) this.stand(); },
    activate(ud) {
      if (ud.t === 'spot') return this.go(ud.i);
      const a = this.acts[ud.i];
      if (a.run) return a.run();
      if (a.kind === 'lift') this.startLift(a.to);
      if (a.kind === 'seat' && !this.pending) { this.pending = { t: 'sit', s: a.s }; this.fadeDir = 1; }
    },
    go(i) { if (!this.pending && V.layout.spots[i]) { this.pending = { t: 'spot', i }; this.fadeDir = 1; } },
    stand() { if (!this.pending && this.seated) { this.pending = { t: 'stand' }; this.fadeDir = 1; } },
    setSeated(s) { this.seated = s; this.seatT = performance.now(); document.body.classList.toggle('seated', !!s); },
    sitDown(s) {         // eyes at seated height over the seat, facing the way the seat faces
      const yaw = Math.atan2(-s.fx, s.fy), eye = s.z + s.h + .72 - 1.6;
      this.setPos(s.x, s.y, eye, yaw); this.setSeated(s);
      const lc = this.cam.components['look-controls'];
      if (lc && !this.el.sceneEl.is('vr-mode')) { lc.pitchObject.rotation.x = -.08; lc.yawObject.rotation.y = 0; this.el.object3D.rotation.y = yaw; }
      this.announce(s.name, 'Seated');
    },
    standUp() {          // step out in front of the seat onto open floor
      const s = this.seated; if (!s) return;
      let tx = s.x + s.fx * .7, ty = s.y + s.fy * .7, z = this.standable(tx, ty, s.z);
      if (z === null) search: for (let r = .1; r < 1.6; r += .1) for (let a = 0; a < 360; a += 20) {
        const x = s.x + s.fx * .7 + r * Math.cos(a * Math.PI / 180), y = s.y + s.fy * .7 + r * Math.sin(a * Math.PI / 180);
        if ((z = this.standable(x, y, s.z)) !== null) { tx = x; ty = y; break search; }
      }
      this.setPos(tx, ty, z === null ? s.z : z, Math.atan2(-s.fx, s.fy));
      this.announce(this.nearestSpotName(), (V.layout.levels[this.levelOf(this.z)] || {}).name);
    },
    step(d) { const n = V.layout.spots.length; this.go(((this.spotIdx + d) % n + n) % n); },


    /* ---------------- the lift ride: doors open, step in, doors close, arrive, doors open, step out ----------------
       The two door leaves on each floor are the only moving parts (the car is baked behind the wall). No downloads:
       the brushed-steel texture is drawn on a canvas and the ding is two Web Audio tones. In VR the glides are skipped. */
    buildLiftDoors() {
      const L = V.layout.lift; if (!L || !L.door) return;
      const [y0, y1, h] = L.door, sgn = Math.sign(L.out || 1), w = (y1 - y0) / 2 - .002;    // two leaves, a 4 mm seam between them
      // door designs (?liftstyle=1..5 picks one; 0 = the classic panel). Each draws ONE leaf; leaf A is mirrored so motifs meet at the seam.
      let style = +(new URLSearchParams(location.search).get('liftstyle') || L.doorStyle || 0);
      const drawLeaf = (x, mirror) => {
        const W = 256, H = 1024;
        const brushed = (base, n, a) => { x.fillStyle = base; x.fillRect(0, 0, W, H); for (let i = 0; i < W; i++) { x.fillStyle = `rgba(${Math.random() < .5 ? '255,255,255' : '30,28,24'},${(Math.random() * a).toFixed(3)})`; x.fillRect(i, 0, 1, H); } };
        const bevel = (dark, light) => { x.strokeStyle = dark; x.lineWidth = 10; x.strokeRect(5, 5, W - 10, H - 10); x.strokeStyle = light; x.lineWidth = 3; x.strokeRect(13, 13, W - 26, H - 26); };
        const inset = (x0, y0, x1, y1, d = 'rgba(25,22,18,.6)', l = 'rgba(255,255,255,.45)') => {
          x.lineWidth = 4; x.strokeStyle = d; x.beginPath(); x.moveTo(x0, y1); x.lineTo(x0, y0); x.lineTo(x1, y0); x.stroke();
          x.strokeStyle = l; x.beginPath(); x.moveTo(x1, y0); x.lineTo(x1, y1); x.lineTo(x0, y1); x.stroke();
        };
        if (style === 1) {                     // champagne bronze, linen etch, a horizontal band at hand height
          brushed('#b99a6b', 0, .1);
          for (let y = 0; y < H; y += 6) { x.fillStyle = 'rgba(255,240,210,.05)'; x.fillRect(0, y, W, 2); }
          x.fillStyle = 'rgba(70,52,30,.55)'; x.fillRect(0, 470, W, 70); x.fillStyle = 'rgba(255,235,200,.35)'; x.fillRect(0, 470, W, 3); x.fillRect(0, 537, W, 3);
          bevel('rgba(60,44,24,.85)', 'rgba(255,238,205,.4)');
        } else if (style === 2) {              // hotel stainless: mirror polish with an etched diamond grid
          const g = x.createLinearGradient(0, 0, W, H); g.addColorStop(0, '#d9dde1'); g.addColorStop(.45, '#9ea3a8'); g.addColorStop(.55, '#c9cdd1'); g.addColorStop(1, '#8c9196');
          x.fillStyle = g; x.fillRect(0, 0, W, H);
          x.strokeStyle = 'rgba(255,255,255,.35)'; x.lineWidth = 1.5;
          for (let k = -H; k < W + H; k += 64) { x.beginPath(); x.moveTo(k, 0); x.lineTo(k + H, H); x.stroke(); x.beginPath(); x.moveTo(k + H, 0); x.lineTo(k, H); x.stroke(); }
          bevel('rgba(50,54,58,.8)', 'rgba(255,255,255,.5)');
        } else if (style === 3) {              // steel frame with a walnut inlay panel above and below a steel rail
          brushed('#b4b8bc', 0, .08);
          const wood = (y0, y1) => {
            x.fillStyle = '#5b3a24'; x.fillRect(34, y0, W - 68, y1 - y0);
            for (let i = 0; i < 70; i++) { x.strokeStyle = `rgba(${Math.random() < .5 ? '120,80,50' : '35,20,10'},.35)`; x.lineWidth = 1 + Math.random() * 2; const xx = 34 + Math.random() * (W - 68); x.beginPath(); x.moveTo(xx, y0); x.bezierCurveTo(xx + 6, y0 + (y1 - y0) * .3, xx - 6, y0 + (y1 - y0) * .7, xx + 3, y1); x.stroke(); }
            inset(34, y0, W - 34, y1);
          };
          wood(60, 470); wood(560, 964);
          bevel('rgba(40,42,46,.85)', 'rgba(255,255,255,.4)');
        } else if (style === 4) {              // art deco: bronze, a sunburst whose centre sits on the seam
          brushed('#a8875a', 0, .08);
          const cx = mirror ? W : 0, cy = 330;
          for (let a = 0; a < 18; a++) {
            const t = (a / 17) * Math.PI - Math.PI / 2; x.strokeStyle = a % 2 ? 'rgba(255,232,190,.45)' : 'rgba(60,42,20,.45)'; x.lineWidth = 4;
            x.beginPath(); x.moveTo(cx, cy); x.lineTo(cx + (mirror ? -1 : 1) * Math.cos(t) * 700, cy + Math.sin(t) * 700); x.stroke();
          }
          x.fillStyle = 'rgba(60,42,20,.5)'; x.beginPath(); x.arc(cx, cy, 70, 0, 7); x.fill();
          x.strokeStyle = 'rgba(255,232,190,.6)'; x.lineWidth = 3; x.beginPath(); x.arc(cx, cy, 70, 0, 7); x.stroke();
          for (let y = 640; y < H - 40; y += 40) { x.fillStyle = 'rgba(60,42,20,.4)'; x.fillRect(20, y, W - 40, 6); }
          bevel('rgba(55,38,18,.85)', 'rgba(255,235,195,.4)');
        } else if (style === 5) {              // dark bronze with a slim vision strip of glass on the meeting edge
          brushed('#3e3630', 0, .1);
          const gx = mirror ? W - 50 : 18;
          x.fillStyle = '#1b1d22'; x.fillRect(gx, 120, 32, H - 240); x.fillStyle = 'rgba(190,215,235,.35)'; x.fillRect(gx + 4, 124, 6, H - 248);
          inset(gx, 120, gx + 32, H - 120, 'rgba(0,0,0,.7)', 'rgba(220,190,140,.5)');
          bevel('rgba(15,12,10,.9)', 'rgba(220,190,140,.45)');
        } else {                               // 0: classic brushed steel, recessed panel, mid rail
          brushed('#b4b8bc', 0, .09);
          bevel('rgba(40,42,46,.85)', 'rgba(255,255,255,.35)');
          x.fillStyle = 'rgba(30,32,36,.10)'; x.fillRect(44, 92, 168, 840); inset(44, 92, 212, 932);
          x.fillStyle = 'rgba(30,32,36,.35)'; x.fillRect(44, 500, 168, 4); x.fillStyle = 'rgba(255,255,255,.3)'; x.fillRect(44, 506, 168, 2);
        }
      };
      const leafTex = (mirror) => { const c = cnv(256, 1024); drawLeaf(c.getContext('2d'), mirror); return ctex(c); };
      const tint = style === 0 || style === 3 ? 0x9da1a6 : 0xd0d0d0;
      const matA = new T.MeshBasicMaterial({ map: leafTex(true), color: tint }), matB = new T.MeshBasicMaterial({ map: leafTex(false), color: tint });
      const seamMat = new T.MeshBasicMaterial({ color: 0x18191b });
      this.restyleDoors = (n) => {     // switch the door design live (used to compare designs)
        style = n; const t = n === 0 || n === 3 ? 0x9da1a6 : 0xd0d0d0;
        [[matA, true], [matB, false]].forEach(([m, mir]) => { m.map && m.map.dispose(); m.map = leafTex(mir); m.color.set(t); m.needsUpdate = true; });
      };
      if (L.wallY) {          // an open leaf slides into the wall; past the wall's ends it is clipped, so it never pokes into the next room
        this.el.sceneEl.renderer.localClippingEnabled = true;
        const planes = [new T.Plane(new T.Vector3(0, 0, -1), -L.wallY[0]), new T.Plane(new T.Vector3(0, 0, 1), L.wallY[1])];
        matA.clippingPlanes = planes; matB.clippingPlanes = planes;
      }
      this.liftDoors = {};
      L.levels.forEach((lv, i) => {
        const face = L.faces ? L.faces[i] : L.x - sgn * .05, xd = face - sgn * .03;      // in the opening, just behind the frame
        const mk = (yc, seamAt, mt) => {
          const m = new T.Mesh(new T.BoxGeometry(.025, h, w), mt); m.position.copy(V.B(xd, yc, this.LZ[lv] + h / 2)); m.userData.noProbe = true;
          if (seamAt) { const sm = new T.Mesh(new T.BoxGeometry(.027, h, .008), seamMat); sm.position.z = seamAt; m.add(sm); }   // rubber seam on the meeting edge
          this.el.sceneEl.object3D.add(m); return m;
        };
        this.liftDoors[lv] = { a: mk(y0 + w / 2, -w / 2, matA), b: mk(y1 - w / 2, 0, matB), y0, y1, w };
      });
    },
    setDoors(lv, k) {     // k: 0 closed .. 1 open; each leaf slides sideways into the wall beside the opening
      const d = this.liftDoors && this.liftDoors[lv]; if (!d) return;
      const s = k * (d.w - .02);
      d.a.position.z = -(d.y0 + d.w / 2 - s); d.b.position.z = -(d.y1 - d.w / 2 + s);
    },
    ding() {
      try {
        const A = this._ac || (this._ac = new (window.AudioContext || window.webkitAudioContext)()), t = A.currentTime;
        [[1318.5, 0], [987.8, .2]].forEach(([f, d]) => {
          const o = A.createOscillator(), g = A.createGain(); o.type = 'sine'; o.frequency.value = f;
          g.gain.setValueAtTime(0, t + d); g.gain.linearRampToValueAtTime(.1, t + d + .01); g.gain.exponentialRampToValueAtTime(.0005, t + d + 1.1);
          o.connect(g).connect(A.destination); o.start(t + d); o.stop(t + d + 1.2);
        });
      } catch (e) { /* no audio: the ride still works */ }
    },
    liftExit(to) {         // open floor just outside the doors on the arrival floor
      const L = V.layout.lift, z = this.LZ[to];
      let tx = L.x + L.out, ty = L.y;
      if (this.standable(tx, ty, z) === null) {
        search: for (let r = .1; r < 2; r += .1) for (let a = 0; a < 360; a += 15) {
          const x = L.x + L.out + r * Math.cos(a * Math.PI / 180), y = L.y + r * Math.sin(a * Math.PI / 180);
          if (Math.sign(x - L.x) === Math.sign(L.out) && this.standable(x, y, z) !== null) { tx = x; ty = y; break search; }
        }
      }
      return [tx, ty];
    },
    startLift(to) {
      const L = V.layout.lift;
      if (!this.liftDoors) { if (!this.pending) { this.pending = { t: 'lift', to }; this.fadeDir = 1; } return; }   // older assets: plain fade
      if (this.pending || this.liftSeq) return;
      const from = this.levelOf(this.z), sgn = Math.sign(L.out || 1), at = (lv) => (L.faces ? L.faces[L.levels.indexOf(lv)] : L.x - sgn * .05) - sgn * (L.wallT || .12) - .7;
      this.liftSeq = { ph: 'open1', t: 0, from, to, x0: this.px, y0: this.py, yaw0: this.el.object3D.rotation.y + this.camYaw(),
                       inF: [at(from), L.y], inT: [at(to), L.y], out: this.liftExit(to), sgn };
      this.ding();
    },
    liftTick(dt) {
      const q = this.liftSeq; if (!q) return false;
      const rig = this.el.object3D, vr = this.el.sceneEl.is('vr-mode'), ease = (u) => (u < .5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2);
      const yawDoor = this.face(q.inF[0] + q.sgn, q.inF[1], q.inF[0], q.inF[1]);        // inside the car, facing the doors
      const glide = (x0, y0, x1, y1, w0, w1, u) => {
        this.px = x0 + (x1 - x0) * u; this.py = y0 + (y1 - y0) * u;
        let d = w1 - w0; d = Math.atan2(Math.sin(d), Math.cos(d)); rig.rotation.y = w0 + d * u - this.camYaw();
      };
      q.t += dt; const D = { open1: .9, in: vr ? 0 : 1.3, close1: .9, open2: .9, out: vr ? 0 : 1.2, close2: .9 }, u = D[q.ph] ? Math.min(1, q.t / D[q.ph]) : 1;
      const next = (ph) => { q.ph = ph; q.t = 0; };
      switch (q.ph) {
        case 'open1': this.setDoors(q.from, ease(u)); if (u >= 1) next('in'); break;
        case 'in': glide(q.x0, q.y0, q.inF[0], q.inF[1], q.yaw0, yawDoor, ease(u)); if (u >= 1) next('close1'); break;
        case 'close1': this.setDoors(q.from, 1 - ease(u)); if (u >= 1) {
          next('ride');
          this.pending = { t: 'fn', fn: () => { this.setDoors(q.to, 0); this.setPos(q.inT[0], q.inT[1], this.LZ[q.to], yawDoor); this.announce('Lift', (V.layout.levels[q.to] || {}).name); } };
          this.fadeDir = 1;
        } break;
        case 'ride': if (!this.pending && this.fadeDir === 0) { next('open2'); this.ding(); } break;      // fade out, move, fade in
        case 'open2': this.setDoors(q.to, ease(u)); if (u >= 1) next('out'); break;
        case 'out': glide(q.inT[0], q.inT[1], q.out[0], q.out[1], yawDoor, yawDoor, ease(u)); if (u >= 1) { next('close2'); this.announce('Lift lobby', (V.layout.levels[q.to] || {}).name); } break;
        case 'close2': this.setDoors(q.to, 1 - ease(u)); if (u >= 1) { this.liftSeq = null; this.lastLv = this.levelOf(this.z); } break;
      }
      this.z = this.LZ[this.levelOf(this.z)]; this.vel.set(0, 0);
      return true;
    },

    /* ---------------- moving the rig ---------------- */
    camYaw() { return this._e.setFromQuaternion(this.cam.object3D.quaternion, 'YXZ').y; },
    face(lx, ly, x, y) { return Math.atan2(-(lx - x), (ly - y)); },      // yaw (three) to look from (x,y) toward (lx,ly) in plan coords
    setPos(x, y, z, yaw) {
      const rig = this.el.object3D; this.px = x; this.py = y; this.z = z; this.zShow = z;
      rig.position.copy(V.B(x, y, z)); rig.rotation.y = yaw - this.camYaw(); this.vel.set(0, 0);
      if (this.seated) this.setSeated(null);
    },
    place(i) {
      const s = V.layout.spots[i]; this.spotIdx = i;
      this.setPos(s.x, s.y, this.LZ[s.lv], this.face(s.lx, s.ly, s.x, s.y));
      const lz = s.lz == null ? 1.4 : s.lz, look = Math.atan2(lz - 1.6, Math.hypot(s.lx - s.x, s.ly - s.y));
      const lc = this.cam.components['look-controls'];
      if (lc && !this.el.sceneEl.is('vr-mode')) { lc.pitchObject.rotation.x = look; lc.yawObject.rotation.y = 0; this.el.object3D.rotation.y = this.face(s.lx, s.ly, s.x, s.y); }
      this.chips && this.chips.forEach((c, k) => c.setAttribute('aria-current', k === i));
      this.announce(s.name, (V.layout.levels[s.lv] || {}).name);
    },
    announce(room, floor) {
      this.lastRoom = room;
      const wr = document.getElementById('wroom'), wf = document.getElementById('wfloor');
      if (wr) wr.textContent = room; if (wf) wf.textContent = floor || '';
    },
    applyPending(p) {
      if (p.t === 'fn') return p.fn();                        // guided tour: the guide's teleports, applied behind the fade
      if (p.t === 'mood') { this.holdFade = true; V.setMood(p.mood, this.el.sceneEl).finally(() => { this.moodBusy = false; this.holdFade = false; }); return; }
      if (p.t === 'spot') this.place(p.i);
      else if (p.t === 'sit') this.sitDown(p.s);
      else if (p.t === 'stand') this.standUp();
      else if (p.t === 'lift') {
        const L = V.layout.lift, z = this.LZ[p.to];
        let tx = L.x + L.out, ty = L.y;
        if (this.standable(tx, ty, z) === null) {                // search outward for open floor in front of the doors
          search: for (let r = .1; r < 2; r += .1) for (let a = 0; a < 360; a += 15) {
            const x = L.x + L.out + r * Math.cos(a * Math.PI / 180), y = L.y + r * Math.sin(a * Math.PI / 180);
            if (Math.sign(x - L.x) === Math.sign(L.out) && this.standable(x, y, z) !== null) { tx = x; ty = y; break search; }
          }
        }
        this.setPos(tx, ty, z, -Math.PI / 2 * Math.sign(L.out));     // step out of the lift facing away from it
        this.announce('Lift lobby', (V.layout.levels[p.to] || {}).name);
      }
    },

    readInput() {
      const k = this.keys; let ix = 0, iz = 0; const btn = [];
      if (k.KeyD || k.ArrowRight) ix += 1; if (k.KeyA || k.ArrowLeft) ix -= 1;
      if (k.KeyW || k.ArrowUp) iz += 1; if (k.KeyS || k.ArrowDown) iz -= 1;
      const pads = navigator.getGamepads ? navigator.getGamepads() : []; this.padInfo = '';
      for (const p of pads) {
        if (!p || !p.connected) continue;
        let ax = p.axes[0] || 0, ay = p.axes[1] || 0;
        if (p.mapping !== 'standard' && p.axes.length >= 4 && Math.hypot(p.axes[2], p.axes[3]) > Math.hypot(ax, ay)) { ax = p.axes[2]; ay = p.axes[3]; }
        if (Math.hypot(ax, ay) > DEAD) { ix += ax; iz -= ay; }
        const b = p.buttons;
        if (b[12] && b[12].pressed) iz += 1; if (b[13] && b[13].pressed) iz -= 1; if (b[14] && b[14].pressed) ix -= 1; if (b[15] && b[15].pressed) ix += 1;
        b.forEach((x, j) => { if (x && x.pressed) btn[j] = true; });
        this.padInfo += `pad ${p.index} "${p.id.slice(0, 40)}" map=${p.mapping || '-'} axes=[${Array.from(p.axes, (v) => v.toFixed(2))}] btn=[${Array.from(b, (x, j) => (x.pressed ? j : '')).join('')}]\n`;
      }
      const len = Math.hypot(ix, iz); if (len > 1) { ix /= len; iz /= len; }
      return { ix, iz, btn };
    },

    tick(time, dtMs) {
      if (!this.ready) return;
      const dt = Math.min(dtMs / 1000, .05), rig = this.el.object3D, cam = this.cam.object3D, vr = this.el.sceneEl.is('vr-mode');
      if (V.doors) V.doors.tick(this, dt);
      if (V.furn) V.furn.tick(this, dt);
      const inp = this.readInput(), pb = this.prevBtn;
      if (inp.btn[0] && !pb[0]) this.confirm();
      if ((inp.btn[1] && !pb[1]) || (inp.btn[5] && !pb[5])) this.step(1);
      if ((inp.btn[2] && !pb[2]) || (inp.btn[4] && !pb[4])) this.step(-1);
      // button 3 (Y): hold to speak a command (day / evening is by voice, not a button)
      const talk = V.voice && V.voice.supported;
      if (inp.btn[3] && !pb[3] && talk) { if (V.voice.holdStart) V.voice.holdStart(); else V.voice.start(); }
      if (!inp.btn[3] && pb[3] && talk) { if (V.voice.holdStop) V.voice.holdStop(); else V.voice.stop(); }
      if (V.voice) V.voice.tick();
      this.prevBtn = inp.btn;

      // walk relative to gaze on the floor plane; plan coords: x = three x, y = -three z
      cam.getWorldQuaternion(this._q); this._f.set(0, 0, -1).applyQuaternion(this._q); this._f.y = 0;
      if (this._f.lengthSq() < 1e-4) this._f.set(-Math.sin(rig.rotation.y), 0, -Math.cos(rig.rotation.y));
      this._f.normalize();
      const fx = this._f.x, fy = -this._f.z, rx = fy, ry = -fx;           // forward and right in plan coords
      const lifting = this.liftTick(dt);                                   // the lift ride drives the rig itself
      const still = !!this.seated || lifting;
      if (still && !this.pending && performance.now() - this.seatT > 700 && Math.hypot(inp.ix, inp.iz) > .6) this.stand();
      const tx = still ? 0 : (fx * inp.iz + rx * inp.ix) * SPEED, ty = still ? 0 : (fy * inp.iz + ry * inp.ix) * SPEED;
      const kk = 1 - Math.exp(-dt / .2);
      this.vel.x += (tx - this.vel.x) * kk; this.vel.y += (ty - this.vel.y) * kk;
      if (Math.hypot(this.vel.x, this.vel.y) > .01 && this.fadeDir === 0) {
        this.walk(dt);
        const lv = this.levelOf(this.z);
        if (lv !== this.lastLv) { this.lastLv = lv; this.announce(this.nearestSpotName(), (V.layout.levels[lv] || {}).name); }
      }
      if (this.fadeDir === 0 && !lifting && !this.seated && (this.roomT = (this.roomT || 0) + dt) > .4) {      // walked into another room: say so (twice in a row = not just brushing the edge)
        this.roomT = 0; const r = V.dims && V.dims.current(), nm = r && (r.spot || r.name);
        if (nm && nm !== this.lastRoom && nm === this.maybeRoom) this.announce(nm, (V.layout.levels[this.levelOf(this.z)] || {}).name);
        this.maybeRoom = nm;
      }
      this.zShow += (this.z - this.zShow) * (1 - Math.exp(-dt / .12));      // smooth the steps
      rig.position.set(this.px, this.zShow, -this.py);
      const sp = this.vel.length();
      this.vig += ((sp / SPEED) - this.vig) * (1 - Math.exp(-dt / .25));
      this.vigMat.opacity = vr ? Math.min(.45, this.vig * .45) : 0; this.vigMesh.visible = this.vigMat.opacity > .02;
      if (!vr) {     // a gentle head bob on a flat screen
        this.bobAmp = (this.bobAmp || 0) + (Math.min(sp / SPEED, 1) - (this.bobAmp || 0)) * (1 - Math.exp(-dt / .25));
        this.bob = (this.bob || 0) + sp * dt * (Math.PI * 2 / .72);
        cam.position.set(Math.sin(this.bob * .5) * .008 * this.bobAmp, 1.6 + Math.sin(this.bob) * .014 * this.bobAmp, 0);
      }
      // fade
      if (this.fadeDir === 1) { this.fade = Math.min(1, this.fade + dt / .16); if (this.fade >= 1) { this.applyPending(this.pending); this.pending = null; this.fadeDir = -1; } }
      else if (this.fadeDir === -1 && !this.holdFade) { this.fade = Math.max(0, this.fade - dt / .35); if (this.fade <= 0) this.fadeDir = 0; }
      this.fadeMat.opacity = this.fade; this.fadeMesh.visible = this.fade > .002;

      // which rings and badges show: same floor, in sight, not where you stand (re-checked a few times a second)
      this._vis = (this._vis || 0) + dt;
      if (this._vis > .2) {
        this._vis = 0; const lv = this.levelOf(this.z);
        this.spots.forEach((g) => {
          const s = g.userData.s, d = Math.hypot(this.px - s.x, this.py - s.y);
          g.visible = !this.modal && !this.seated && s.lv === lv && d > 1 && d < 16 && this.sight(this.px, this.py, s.x, s.y, this.z);
        });
        this.acts.forEach((a) => {
          if (this.modal || a.show) { a.sp.visible = !this.modal && a.show(); return; }
          if (a.kind === 'seat') {                       // nearby, same floor, in sight of the open floor in front of it
            const s = a.s, d = Math.hypot(this.px - s.x, this.py - s.y);
            a.sp.visible = !this.seated && a.lv === lv && d > .5 && d < 5 && this.sight(this.px, this.py, s.x + s.fx * .6, s.y + s.fy * .6, this.z);
            return;
          }
          const L = V.layout.lift; a.sp.visible = !this.seated && !this.liftSeq && a.lv === lv && Math.hypot(this.px - L.x, this.py - L.y) < 5;
        });
      }
      // gaze picking
      cam.getWorldPosition(this._o); cam.getWorldQuaternion(this._q); this._f.set(0, 0, -1).applyQuaternion(this._q);
      this._ray.set(this._o, this._f); this._ray.far = 18; let tgt = null;
      const m = this.modal;
      if (this.fadeDir === 0) for (const h of this._ray.intersectObjects(m ? m.hits : this.hits, false)) { if (m || this.visibleHit(h.object.userData)) { tgt = h.object.userData; this.targetPoint.copy(h.point); break; } }
      this.target = tgt;
      if (m) m.look(tgt);
      const tt = time / 1000;
      this.spots.forEach((g, i) => {
        const u = g.userData, on = tgt && tgt.t === 'spot' && tgt.i === i;
        u.ring.scale.setScalar(on ? 1.22 : 1 + .05 * Math.sin(tt * 3 + i)); u.ringMat.opacity = on ? 1 : .7;
        u.beamMat.opacity = on ? .3 : .08; u.sp.scale.set(on ? 1 : .8, on ? .31 : .25, 1);
      });
      let hover = null;
      this.acts.forEach((a, i) => { const on = tgt && tgt.t === 'act' && tgt.i === i; a.sp.scale.setScalar(a.size * (on ? 1.35 : 1)); if (on) hover = a; });
      if (hover) {
        if (this.hoverText !== hover.label) { this.hoverText = hover.label; drawLabel(this.hoverC, hover.label); this.hoverT.needsUpdate = true; }
        this.hover.position.copy(hover.sp.position); this.hover.position.y += .3; this.hover.visible = true;
      } else this.hover.visible = false;
      this.ret.visible = vr || !!V.showReticle; this.retMat.color.set(tgt ? 0xF1C98A : 0xffffff); this.ret.scale.setScalar(tgt ? 1.8 : 1);

      if (this.dbg && ((this._dt = (this._dt || 0) + dt) > .25)) {
        this._dt = 0; const inf = this.el.sceneEl.renderer.info;
        this.dbg.textContent = `fps ${(1 / dt).toFixed(0)}  calls ${inf.render.calls}  tris ${inf.render.triangles}  tex ${inf.memory.textures}\nplan ${this.px.toFixed(2)}, ${this.py.toFixed(2)}  z ${this.z.toFixed(2)}  lv ${this.levelOf(this.z)}  target ${tgt ? tgt.t + ':' + tgt.i : '-'}\n${V.Q.hq ? 'HIGH' : 'standard'} · ${(V.Q.gpu || '').replace('ANGLE (', '').slice(0, 46)}${new URLSearchParams(location.search).get('why') ? ' · fell back: ' + new URLSearchParams(location.search).get('why') : ''}\nkey ${this.lastKey || '-'}\n${this.padInfo || 'no gamepad'}`;
      }
    },
    nearestSpotName() {
      let best = '', bd = 1e9; const lv = this.levelOf(this.z);
      V.layout.spots.forEach((s) => { if (s.lv !== lv) return; const d = Math.hypot(s.x - this.px, s.y - this.py); if (d < bd) { bd = d; best = s.name; } });
      return best;
    },
  });
})();
