/* Furniture choices: tap (or look at and press) a bed, sofa, chair set, dining set, nightstands or the theatre seats
   and pick one of the pieces made for that spot. assets/furniture.json (blender/bake.py bake_choices) lists, per spot,
   the choices: a GLB lit per vertex like the props, a top-down shadow image per mood (multiplied onto the floor,
   which is baked with the spot empty) and a thumbnail. Choice 0 loads with the house; the others on first pick.
   Picks travel in the link next to the colours (#style=...,f_<spot>.<k>) and to the relay with the colour picks.
   A presentation can hide choices (set.hide = ['master_bed.2', ...]). */
(function () {
  const T = AFRAME.THREE, V = (window.V = window.V || {});
  const spots = [], files = new Map();                     // glb url -> Promise<gltf scene>
  const NAMES = { bed: 'bed', ns: 'nightstands', sofa: 'sofa', chairs: 'lounge chairs' };
  const what = (key) => (key === 'dining' ? 'dining set' : key === 'theatre' ? 'theatre seats' : NAMES[key.split('_').pop()] || key);
  let loader = null, root = null, nav = null, hidden = [], mood = 'day';
  const shadowMat = (t) => new T.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, toneMapped: false,
    blending: T.CustomBlending, blendEquation: T.AddEquation, blendSrc: T.DstColorFactor, blendDst: T.ZeroFactor, polygonOffset: true, polygonOffsetFactor: -2 });
  const texs = new Map();
  function tex(url) {
    if (!texs.has(url)) { const t = new T.TextureLoader().load('assets/' + url); t.colorSpace = T.NoColorSpace; t.flipY = true; t.userData.url = url; texs.set(url, t); }
    return texs.get(url);
  }
  function file(url) {
    if (!files.has(url)) files.set(url, loader.loadAsync('assets/' + url).then((g) => { g.scene.updateMatrixWorld(true); return g.scene; })
      .catch((e) => { files.delete(url); throw e; }));
    return files.get(url);
  }
  const allowed = (s, k) => k === 0 || (!(V.furnHide || hidden).includes(s.key + '.' + k) && !s.choices[k].bad);

  /* ---------------- showing a choice ---------------- */
  function show(s, k, scene) {
    if (s.node) {                                           // the piece that was there leaves the hit list and the mood list
      s.node.traverse((o) => { if (!o.isMesh) return; const i = nav ? nav.hits.indexOf(o) : -1; if (i >= 0) nav.hits.splice(i, 1);
        const p = V.plantMeshes.findIndex((q) => q.mesh === o); if (p >= 0) V.plantMeshes.splice(p, 1); });
      root.remove(s.node);
    }
    const g = new T.Group(); g.name = 'furniture ' + s.key; const sc = scene.clone(true);
    sc.traverse((o) => { if (o.isMesh) o.geometry = o.geometry.clone(); });      // takePlants rewrites attributes: keep the cached file intact
    V.takePlants(sc, 'furn', g);
    V.plantMeshes.forEach((p) => { if (p.zone === 'furn' && p.light[mood]) { const a = p.mesh.geometry.getAttribute('color'); a.array.set(p.light[mood]); a.needsUpdate = true; } });
    g.traverse((o) => {
      if (!o.isMesh) return;
      if (V.style && V.style.adopt) V.style.adopt(o.material, s.key);
      if (nav && s.act) { o.userData = { t: 'act', i: s.act.i, noProbe: true }; nav.hits.push(o); }
    });
    root.add(g); s.node = g; s.k = k; s.shadow.material.map = tex(s.choices[k][mood] || s.choices[k].day); s.shadow.material.needsUpdate = true;
  }
  async function pick(key, k, opts = {}) {
    const s = spots.find((x) => x.key === key); if (!s || !s.choices[k] || !allowed(s, k)) return false;
    const tok = (s.tok = (s.tok || 0) + 1);
    let scene;
    try { scene = await file(s.choices[k].glb); } catch (e) {
      console.warn('[furniture] could not load', s.choices[k].glb, e && e.message); s.choices[k].bad = true; if (!opts.quiet) toast('That piece could not load: try again later'); return false;
    }
    if (tok !== s.tok) return false;                        // a newer pick for this spot came in while this one loaded
    show(s, k, scene);
    if (!opts.quiet) { sync(); if (V.style && V.style.postPicks) V.style.postPicks(); document.dispatchEvent(new CustomEvent('vfurn', { detail: { key, k } })); }
    return true;
  }
  const current = (key) => { const s = spots.find((x) => x.key === key); return s ? s.k : -1; };

  /* ---------------- the link and the relay ---------------- */
  const encode = () => spots.filter((s) => s.k > 0).map((s) => 'f_' + s.key + '.' + s.k).join(',');
  function decode(h) {
    const m = /style=([^&]*)/.exec(h || ''), out = {};
    if (m) decodeURIComponent(m[1]).split(',').forEach((p) => { const r = /^f_(\w+)\.(\d+)$/.exec(p); if (r) out[r[1]] = +r[2]; });
    return out;
  }
  function sync() {
    if (V.style && V.style.syncHash) return V.style.syncHash();
    const rest = (/style=([^&]*)/.exec(location.hash) || [, ''])[1].split(',').filter((p) => p && !p.startsWith('f_')), e = [rest.join(','), encode()].filter(Boolean).join(',');
    history.replaceState(null, '', location.pathname + location.search + (e ? '#style=' + e : ''));
  }
  const picks = () => Object.fromEntries(spots.filter((s) => s.k > 0).map((s) => ['f_' + s.key, s.k]));

  /* ---------------- picker: a strip of thumbnails (laptop / phone), a floating catalogue board in the headset ---------------- */
  let strip = null;
  function toast(t) { const el = document.getElementById('toast'); if (el) { el.textContent = t; el.classList.add('on'); setTimeout(() => el.classList.remove('on'), 2600); } else console.log('[furniture]', t); }
  function open(s) {
    if (document.body.classList.contains('vr') || (V.renderer && V.renderer.xr && V.renderer.xr.isPresenting)) return openBoard(s);
    if (!strip) {
      strip = document.createElement('div'); strip.id = 'furnStrip'; document.body.appendChild(strip);
      const st = document.createElement('style'); st.textContent = `#furnStrip{position:fixed;left:50%;bottom:18px;transform:translateX(-50%);z-index:14;display:none;gap:10px;padding:12px 14px;background:rgba(36,26,20,.9);border:1px solid rgba(185,144,92,.45);border-radius:14px;color:#FBF8F3;font:400 12px Jost,sans-serif}
#furnStrip.on{display:flex;align-items:flex-end} #furnStrip h3{margin:0 8px 0 2px;font:600 18px/1.1 'Cormorant Garamond',serif;align-self:center;max-width:110px}
#furnStrip button{background:none;border:2px solid transparent;border-radius:10px;padding:3px;color:inherit;cursor:pointer;font:inherit;display:flex;flex-direction:column;gap:4px;align-items:center}
#furnStrip button img{width:96px;height:96px;border-radius:7px;object-fit:cover;display:block} #furnStrip button.cur{border-color:#B9905C} #furnStrip button:disabled{opacity:.35;cursor:default}
#furnStrip .x{align-self:flex-start;font-size:20px;padding:0 4px;border:0}`; document.head.appendChild(st);
    }
    strip.innerHTML = `<h3>Choose the ${what(s.key)}</h3>` + s.choices.map((c, k) => allowed(s, k) || c.bad ?
      `<button data-k="${k}" class="${k === s.k ? 'cur' : ''}" ${c.bad ? 'disabled' : ''}><img src="assets/${c.thumb}" alt=""><span>${s.labels[k]}</span></button>` : '').join('') + '<button class="x" aria-label="Close">×</button>';
    strip.querySelectorAll('button[data-k]').forEach((b) => (b.onclick = (e) => { e.stopPropagation(); pick(s.key, +b.dataset.k).then(() => open(s)); }));
    strip.querySelector('.x').onclick = (e) => { e.stopPropagation(); strip.classList.remove('on'); };
    strip.classList.add('on'); strip.dataset.spot = s.key;
  }

  // The headset catalogue: same look and controls as the style board (style.js): gaze + button, a tab per piece in this room,
  // a picture tile per choice. It owns nav.modal while open; pressing away from it, or walking off, closes it.
  let board = null;                                         // { group, key, busy, x, y, z }
  const cap = (t) => t[0].toUpperCase() + t.slice(1), pics = {};
  const inRoom = (s) => spots.filter((q) => q.room === s.room && q.choices.filter((c, k) => allowed(q, k)).length > 1);
  function pic(url, fn) {
    const i = pics[url] || (pics[url] = Object.assign(new Image(), { src: 'assets/' + url }));
    if (i.complete && i.naturalWidth) fn(i); else i.addEventListener('load', () => fn(i), { once: true });
  }
  const clear = (g) => g.children.slice().forEach((m) => { g.remove(m); m.geometry.dispose(); m.material.map.dispose(); m.material.dispose(); });
  function drawBoard() {
    const { plate, button, box2d, words } = V.style.ui, g = board.group, s = spots.find((q) => q.key === board.key), tabs = inRoom(s);
    const list = s.choices.map((c, k) => k).filter((k) => allowed(s, k)), W_ = .28, H_ = .33, DX = .3;
    const width = Math.max(.98, list.length * DX + .08), gridTop = tabs.length > 1 ? -.035 : .05, foot = gridTop - H_ - .07, top = .165, bottom = foot - .065;
    clear(g);
    const add = (m, x, y, z = 0) => { m.position.set(x, y, z); g.add(m); };
    add(plate(width, top - bottom, { kind: 'board' }, (x, W, H) => box2d(x, W, H, 42, 'rgba(32,22,16,.93)', 'rgba(185,144,92,.65)')), 0, (top + bottom) / 2, -.004);
    add(plate(width - .07, .068, { kind: 'hdr' }, (x, W, H) => {
      words(x, 'Furniture · ' + s.room, 12, H / 2, 31, '#FBF8F3', W * .55, 'left', 600);
      words(x, board.busy >= 0 ? 'Loading…' : s.labels[s.k], W - 12, H / 2, 29, '#F1D7AE', W * .42, 'right', 500);
    }), 0, .108);
    if (tabs.length > 1) tabs.forEach((q, i) => add(button(.25, .072, cap(what(q.key)), q === s, { kind: 'tab', key: q.key }, { size: 31 }), (i - (tabs.length - 1) / 2) * .265, .02));
    list.forEach((k, i) => {
      const on = k === s.k;
      add(plate(W_, H_, { kind: 'option', key: s.key, k }, (x, W, H, done) => {
        box2d(x, W, H, 26, on ? '#B9905C' : 'rgba(60,44,34,.96)', on ? '#FBF8F3' : 'rgba(185,144,92,.35)');
        words(x, k === board.busy ? 'Loading…' : s.labels[k], W / 2, H - 36, 30, on ? '#2B1E16' : '#FBF8F3', W - 28, 'center', on ? 600 : 500);
        pic(s.choices[k].thumb, (im) => {
          const x0 = 18, y0 = 18, w = W - 36, h = H - 90, z = Math.max(w / im.naturalWidth, h / im.naturalHeight), iw = w / z, ih = h / z;
          x.save(); x.beginPath(); x.roundRect(x0, y0, w, h, 16); x.clip(); x.drawImage(im, (im.naturalWidth - iw) / 2, (im.naturalHeight - ih) / 2, iw, ih, x0, y0, w, h); x.restore();
          if (on) {
            x.fillStyle = '#2B1E16'; x.beginPath(); x.arc(W - 42, 42, 20, 0, 7); x.fill(); x.strokeStyle = '#FBF8F3'; x.lineWidth = 5; x.lineCap = x.lineJoin = 'round';
            x.beginPath(); x.moveTo(W - 51, 42); x.lineTo(W - 45, 50); x.lineTo(W - 33, 34); x.stroke();
          }
          done();
        });
      }), (i - (list.length - 1) / 2) * DX, gridTop - H_ / 2);
    });
    add(button(.24, .072, 'Close', false, { kind: 'close' }, { size: 32 }), 0, foot);
    g.updateMatrixWorld(true);                              // so the gaze can hit the new controls this very frame
  }
  function closeBoard() {
    if (!board) return;
    clear(board.group); board.group.removeFromParent(); board = null; nav.modal = nav.target = null; nav._vis = 1;
  }
  async function choose(key, k) {
    const b = board; b.busy = k; drawBoard();
    await pick(key, k);
    if (board === b && b.busy === k) { b.busy = -1; drawBoard(); }          // not when closed, or a newer choice is loading
  }
  function openBoard(s) {
    const n = nav, sc = document.querySelector('a-scene');
    if (board || n.modal || n.fadeDir !== 0 || n.liftSeq || !inRoom(s).length) return;
    const eye = new T.Vector3(), dir = new T.Vector3(); sc.camera.getWorldPosition(eye); sc.camera.getWorldDirection(dir); dir.y = 0;
    if (dir.lengthSq() < 1e-4) dir.set(0, 0, -1); else dir.normalize();
    const g = new T.Group(); g.userData.noProbe = true; g.position.copy(eye).addScaledVector(dir, 1.32); g.position.y += .46; g.rotation.set(.24, Math.atan2(-dir.x, -dir.z), 0, 'YXZ'); sc.object3D.add(g);
    board = { group: g, key: s.key, busy: -1, x: n.px, y: n.py, z: n.z };
    n.modal = {
      hits: g.children,
      confirm(t) {
        if (!t || t.kind === 'close') closeBoard();
        else if (t.kind === 'tab') { board.key = t.key; board.busy = -1; drawBoard(); }
        else if (t.kind === 'option' && t.k !== spots.find((q) => q.key === t.key).k) choose(t.key, t.k);
      },
      look(t) {
        if (Math.hypot(n.px - board.x, n.py - board.y) > .8 || Math.abs(n.z - board.z) > .5) return closeBoard();
        const hit = t && t.kind !== 'board' && t.kind !== 'hdr'; g.children.forEach((m) => m.scale.setScalar(hit && m.userData === t ? 1.06 : 1));
      },
    };
    n._vis = 1; if (V.voice) V.voice.say('', false, 0);
    drawBoard();
  }

  /* ---------------- the voice guide: what can change, and showing it with the catalogue open ---------------- */
  const catalogue = () => spots.map((s) => ({ key: s.key, room: s.room, piece: what(s.key), now: s.labels[s.k], options: s.choices.map((c, k) => k).filter((k) => allowed(s, k)).map((k) => ({ k, name: s.labels[k] })) })).filter((s) => s.options.length > 1);
  const close = () => { if (strip) strip.classList.remove('on'); closeBoard(); };
  function reveal(key) {                                    // the catalogue at this piece; swaps the styling window away
    const s = spots.find((q) => q.key === key); if (!s) return false;
    if (V.style && V.style.closeAll) V.style.closeAll();
    if (board) { board.key = key; board.busy = -1; drawBoard(); } else open(s);
    return true;
  }
  async function change(key, k) {
    if (board && board.key === key) { await choose(key, k); return current(key) === k; }
    const ok = await pick(key, k); if (strip && strip.classList.contains('on')) open(spots.find((q) => q.key === key)); return ok;
  }

  /* ---------------- hooks: villa.js loads, nav.js sets up and ticks ---------------- */
  async function load(gltfLoader, sceneRoot, src) {
    loader = gltfLoader; root = sceneRoot;
    const fj = await fetch('assets/' + src, { cache: 'no-cache' }).then((r) => r.json());
    fj.spots.forEach((e) => {
      const [x0, y0, x1, y1] = e.shadow, w = x1 - x0, d = y1 - y0;
      const q = new T.Mesh(new T.PlaneGeometry(w, d), shadowMat(null)); q.rotation.x = -Math.PI / 2; q.position.copy(V.B((x0 + x1) / 2, (y0 + y1) / 2, e.z + .003)); q.renderOrder = 2;
      q.name = 'shadow ' + e.key; root.add(q);
      spots.push({ ...e, k: -1, shadow: q, node: null, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2 });
    });
    const want = decode(location.hash);
    await Promise.all(spots.map(async (s) => { if (!(await pick(s.key, want[s.key] || 0, { quiet: true })) && s.k < 0) await pick(s.key, 0, { quiet: true }); }));
  }
  function setup(n) {
    nav = n; document.querySelector('a-scene').addEventListener('exit-vr', closeBoard);
    spots.forEach((s) => {
      const sp = new T.Object3D(); sp.position.copy(V.B(s.cx, s.cy, s.z + 1.1)); n.markers.add(sp);
      const lv = n.levelOf(s.z + .1);
      s.act = { kind: 'furniture', lv, sp, size: .17, i: n.acts.length, label: 'Change · ' + what(s.key), run: () => open(s),
        show: () => !n.seated && !n.liftSeq && n.levelOf(n.z) === lv && Math.hypot(n.px - s.cx, n.py - s.cy) < 6 };
      n.acts.push(s.act);
      if (s.node) s.node.traverse((o) => { if (o.isMesh) { o.userData = { t: 'act', i: s.act.i, noProbe: true }; n.hits.push(o); } });
    });
  }
  function tick() {
    if (V.mood === mood) return;
    mood = V.mood; spots.forEach((s) => { if (s.k >= 0) { s.shadow.material.map = tex(s.choices[s.k][mood] || s.choices[s.k].day); s.shadow.material.needsUpdate = true; } });
  }
  function setHidden(list) { hidden = list || []; spots.forEach((s) => { if (!allowed(s, s.k)) pick(s.key, 0, { quiet: true }).then(sync); }); }
  V.furn = { spots, load, setup, tick, pick, current, encode, decode, picks, open, setHidden, catalogue, reveal, change, close };
})();
