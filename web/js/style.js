/* Style a room: change the walls, feature wall, wood, sofa and floor of the living room (experiment; more rooms later).
   How it works: the baked lighting is separate from surface colour, so a new colour or texture is lit correctly at
   once. Each restyled material gets a "style zone" (villa.js patchSurface): inside the room's box the shader takes the
   colour / texture / relief / gloss from uniforms, outside it keeps the original - so a wall or floor that runs on
   into the dining room changes only up to the room's edge. Every swap is a uniform change (no shader rebuild), and
   all option textures are uploaded to the GPU at start, so swaps are instant.
   Laptop: the Style pill opens the panel; click a wall / sofa / floor to jump to it. Headset: page buttons cannot be
   seen in stereo, so look at a surface (or the paintbrush badge) and press button 0 (or Enter): a swatch picker opens
   in the room itself. The design is kept in the link (#style=...). */
(function () {
  const T = AFRAME.THREE, V = (window.V = window.V || {});

  /* ---------------- the room (plan metres: x east, y north; heights above ground) ---------------- */
  const ROOM = { key: 'living', name: 'Living room', spot: 'Living', x0: 7.50, y0: 12.34, x1: 16.55, y1: 18.44, z0: .40, z1: 3.70 };

  /* ---------------- which surfaces can change (their options come from the client's presentation) ---------------- */
  // Options are set per client on the admin board (admin.html): open the tour with ?design=CODE and only the options
  // agreed with that client appear. Without a code the room stays as designed and the Style button is hidden.
  const SURFACES = [
    { key: 'walls', label: 'Walls', short: 'Walls', mat: 'paint' }, { key: 'feature', label: 'TV feature wall', short: 'TV wall', mat: 'walnutV', paintOver: true },
    { key: 'wood', label: 'Wood finish (TV unit, shelves)', short: 'Wood', mat: 'walnut', paintOver: true }, { key: 'sofa', label: 'Sofa fabric', short: 'Sofa', mat: 'velTaupe' },
    { key: 'floor', label: 'Floor', short: 'Floor', mat: 'marble' },
  ];
  SURFACES.forEach((x) => (x.options = [{ id: 'original', name: 'As designed', original: true }]));
  const qs = new URLSearchParams(location.search);
  const localHost = /^(localhost|127\.|192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)/.test(location.hostname);
  const RELAY = (qs.get('relay') || (localHost ? (location.protocol === 'https:' ? `https://${location.host}/relay` : `http://${location.hostname}:8091`) : location.hostname.endsWith('.onrender.com') ? 'https://vana-villa-relay.onrender.com' : `https://${location.host}/relay`)).replace(/^ws/, 'http');
  let design = null;                                        // the loaded presentation { code, client, surfaces }
  const toOption = (it) => ({ id: it.id, name: it.name, color: it.kind === 'color' ? it.color : (it.color || null),
    tex: it.kind === 'texture' ? it.tex : null, tile: (it.tileCm || [100, 100]).map((c) => c / 100), gloss: it.gloss });
  const srcUrl = (t) => (t.startsWith('/data/') ? RELAY + t : t);
  async function loadSet(code) {
    code = String(code || '').toUpperCase().trim(); if (!code) return false;
    if (design && design.code === code) return true;
    let err = null, got = null;
    for (let i = 0; i < 4 && !got; i++) {                  // a dropped request or a sleeping relay must not turn styling off: try again
      try {
        const r = await fetch(RELAY + '/api/sets/' + encodeURIComponent(code), { cache: 'no-store' });
        if (r.status === 404) { err = new Error('no presentation with code ' + code); break; }          // really not there: no point retrying
        if (!r.ok) throw new Error('relay ' + r.status);
        got = await r.json();
      } catch (e) { err = e; console.warn('[style] try', i + 1, e.message); await new Promise((ok) => setTimeout(ok, 1200 * (i + 1))); }
    }
    if (!got) { toastSoon(err && /no presentation/.test(err.message) ? 'Design code not found: styling is off' : 'Could not reach the design server: reload to try again'); return false; }
    design = got; V.furnHide = got.hide || []; if (V.furn) V.furn.setHidden(V.furnHide);
    SURFACES.forEach((x) => {
      const d = design.surfaces[x.key] || { items: [], original: true, first: 'original' };
      x.options = (d.original ? [{ id: 'original', name: 'As designed', original: true }] : []).concat(d.items.map(toOption));
      if (!x.options.length) x.options = [{ id: 'original', name: 'As designed', original: true }];
      x.first = d.first; if (S[x.key]) S[x.key].options = x.options;
    });
    document.body.classList.toggle('style-on', SURFACES.some((x) => x.options.length > 1));
    console.log('[style] presentation', design.code, 'for', design.client || '(no name)');
    whenBoth(); return true;
  }
  let toastSoon = () => {};

  /* ---------------- setup: give the room's materials a style zone, upload every option texture ---------------- */
  const S = {}, state = {}, texCache = {};
  let renderer = null, ready = false;
  const box = { min: new T.Vector3(ROOM.x0, ROOM.z0, -ROOM.y1), max: new T.Vector3(ROOM.x1, ROOM.z1, -ROOM.y0) };
  const white = new T.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); white.needsUpdate = true;
  const flat = new T.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1); flat.needsUpdate = true;
  const baseName = (src) => (src.startsWith('assets/tex/') ? src.slice(11).replace(/\.\w+$/, '') : null);
  function texOf(src) {
    if (texCache[src]) return texCache[src];
    const name = baseName(src);
    let t = name && V.hqTex && V.hqTex[name];               // compressed high tier when loaded
    if (!t) {
      t = new T.TextureLoader().load(srcUrl(src), (x) => renderer && renderer.initTexture(x));
      t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.anisotropy = V.Q.aniso;
    }
    t.wrapS = t.wrapT = T.RepeatWrapping;
    if (renderer && t.image) renderer.initTexture(t);
    return (texCache[src] = t);
  }
  const norOf = (src) => { const n = baseName(src); return (n && V.hqNor && V.hqNor[n]) || null; };

  V.beforeProbes = (r) => {
    renderer = r;
    const gf = V.zones && V.zones.gf; if (!gf) return;
    SURFACES.forEach((s) => {
      let m = gf.meshes.map((o) => o.material).find((x) => x && !Array.isArray(x) && x.name === s.mat && x.userData.k === 'std');
      if (!m && s.key === 'sofa') m = { name: s.mat, userData: {} };      // the sofa is a furniture choice now (furniture.js): its fabric is adopted when it loads
      if (!m) { console.warn('[style] no material', s.mat); return; }
      const u = { uSMin: { value: box.min }, uSMax: { value: box.max }, uSOn: { value: 0 }, uSColor: { value: new T.Color(1, 1, 1) },
        uSMap: { value: white }, uSHasMap: { value: 0 }, uSRep: { value: new T.Vector2(1, 1) }, uSNor: { value: flat }, uSHasNor: { value: 0 },
        uSGloss: { value: m.userData.glossWant || 0 }, uSKeep: { value: 1 } };
      m.userData.sty = { u }; if (m.isMaterial) V.patchSurface(m);
      S[s.key] = { ...s, m, u, tile: m.userData.tile || [1, 1], gloss0: m.userData.glossWant || 0 };
    });
    ready = true; pendingAdopt.splice(0).forEach(([m, key]) => adopt(m, key));
    console.log('[style] living room ready:', Object.keys(S).join(', '));
    whenBoth();
  };
  // furniture.js: a sofa choice just loaded in the living room: its upholstery follows the 'Sofa fabric' surface
  const FABRICS = new Set(['velTaupe', 'linenSand', 'velSage']), pendingAdopt = [];
  function adopt(m, spotKey) {
    if (spotKey !== 'living_sofa' || !FABRICS.has(m.name)) return;
    if (!ready) { pendingAdopt.push([m, spotKey]); return; }
    if (!S.sofa) return;
    m.userData.sty = { u: S.sofa.u }; m.userData.styKey = 'sofa'; V.patchSurface(m); m.needsUpdate = true;
  }
  // both the room and the presentation are here: upload every option texture (swaps never wait), show the first choices
  function whenBoth() {
    if (!ready || !design) return;
    Object.values(S).forEach((s) => { s.options = (SURFACES.find((x) => x.key === s.key) || {}).options || s.options; s.options.forEach((o) => o.tex && texOf(o.tex)); });
    const want = decode(location.hash), picks = design.picks || {};
    Object.values(S).forEach((s) => {
      const first = [want[s.key], picks[s.key], (SURFACES.find((x) => x.key === s.key) || {}).first].find((id) => id && s.options.some((o) => o.id === id));
      apply(s.key, first || s.options[0].id, { quiet: true });
    });
    if (V.furn) Object.entries(picks).forEach(([k, v]) => { const sp = /^f_(\w+)$/.exec(k); if (sp && !(sp[1] in V.furn.decode(location.hash))) V.furn.pick(sp[1], +v, { quiet: true }); });
    render(); if (typeof place === 'function') place();
  }

  /* ---------------- applying a choice ---------------- */
  let recapT = 0;
  function apply(key, id, opts = {}) {
    const s = S[key]; if (!s) return null;
    const o = s.options.find((x) => x.id === id) || (opts.quiet ? s.options[0] : null), u = s.u;
    if (!o) return null;                                    // not one of this client's options: leave the surface as it is
    state[key] = o.id;
    if (o.original) u.uSOn.value = 0;
    else {
      u.uSOn.value = 1;
      u.uSColor.value.set(o.color || '#ffffff');
      if (o.tex) {
        u.uSMap.value = texOf(o.tex); u.uSHasMap.value = 1;
        u.uSRep.value.set(s.tile[0] / o.tile[0], s.tile[1] / o.tile[1]);
        const n = norOf(o.tex); u.uSNor.value = n || flat; u.uSHasNor.value = n ? 1 : 0;
      } else { u.uSHasMap.value = 0; u.uSMap.value = white; }
      u.uSKeep.value = !o.tex && s.paintOver ? 0 : 1;      // a plain colour on a wood surface is paint over it, not a tint of the grain (olive x brown = brown)
      u.uSGloss.value = o.gloss != null ? o.gloss : s.gloss0;
    }
    if (!opts.quiet) {
      syncHash(); render();
      // the floor and glass reflect the room: refresh this room's reflections a moment after the last change
      clearTimeout(recapT); recapT = setTimeout(() => V.recapture && V.recapture(['living']), 350);
      document.dispatchEvent(new CustomEvent('vstyle', { detail: { key, id: o.id, from: opts.from || 'local' } }));
      postPicks();
    }
    return o;
  }
  function postPicks() {
    if (design) { clearTimeout(apply.t); apply.t = setTimeout(() => fetch(RELAY + '/api/sets/' + design.code + '/picks', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ picks: { ...state, ...(V.furn ? V.furn.picks() : {}) } }) }).catch(() => {}), 400); }
  }
  const encode = () => Object.entries(state).filter(([, v]) => v !== 'original').map(([k, v]) => k + '.' + v).join(',');
  function decode(h) {
    const m = /style=([^&]*)/.exec(h || ''), out = {};
    if (m) decodeURIComponent(m[1]).split(',').forEach((p) => { const [k, v] = p.split('.'); if (k && v) out[k] = v; });
    return out;
  }
  function syncHash() { const e = [encode(), V.furn ? V.furn.encode() : ''].filter(Boolean).join(','); history.replaceState(null, '', location.pathname + location.search + (e ? '#style=' + e : '')); }

  /* ---------------- which styled surface is at a screen point / the centre of the view ---------------- */
  const rc = new T.Raycaster(), inBox = (p) => p.x > box.min.x && p.x < box.max.x && p.y > box.min.y && p.y < box.max.y && p.z > box.min.z && p.z < box.max.z;
  function surfaceAt(ndc) {
    const sc = document.querySelector('a-scene'); if (!ready || !V.root || !sc.camera) return null;
    rc.setFromCamera(ndc, sc.camera); rc.far = 14;
    for (const h of rc.intersectObject(V.root, true)) {
      if (!h.object.visible || h.object.userData.noProbe) continue;
      const mats = [].concat(h.object.material), m = mats[h.face && h.face.materialIndex] || mats[0];
      if (!m || m.transparent) continue;
      if (!inBox(h.point)) return null;
      const s = Object.values(S).find((x) => (x.m.name === m.name || m.userData.styKey === x.key) && m.userData.sty);
      return s && s.options.length > 1 ? s.key : null;
    }
    return null;
  }

  /* ---------------- panel ---------------- */
  const css = document.createElement('style');
  css.textContent = `
  #styleBtn{position:fixed;top:14px;right:220px;z-index:12;display:none;align-items:center;gap:7px;font:500 12.5px Jost,sans-serif;letter-spacing:.06em;color:var(--ink);background:var(--panel);border:1px solid rgba(185,144,92,.55);border-radius:999px;padding:8px 14px 8px 11px;cursor:pointer;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px)}
  #styleBtn svg{width:16px;height:16px} body.ready.style-on:not(.vr) #styleBtn{display:flex} body.styling #styleBtn{background:#B9905C;color:#2B1E16;border-color:#B9905C}
  #stylePanel{position:fixed;top:0;right:0;bottom:0;width:340px;z-index:13;background:rgba(36,26,20,.9);color:#FBF8F3;border-left:1px solid rgba(185,144,92,.45);backdrop-filter:blur(10px);-webkit-backdrop-filter:blur(10px);display:flex;flex-direction:column;transform:translateX(100%);transition:transform .28s ease}
  body.styling #stylePanel{transform:none} body.vr #stylePanel,body.vr #styleBtn{display:none!important}
  #stylePanel header{padding:18px 20px 6px;display:flex;justify-content:space-between;align-items:flex-start;gap:10px}
  #stylePanel h2{margin:0;font:600 26px/1.05 'Cormorant Garamond',serif} #stylePanel header p{margin:5px 0 0;font:400 12px/1.4 Jost,sans-serif;color:#D9C4A4}
  #stylePanel .x{font:400 22px/1 Jost,sans-serif;background:none;border:0;color:#FBF8F3;cursor:pointer;padding:2px 4px}
  #styleGroups{flex:1;overflow:auto;padding:4px 20px 12px}
  .sgrp{margin:14px 0 2px;border-radius:12px;transition:background .3s} .sgrp.hot{background:rgba(185,144,92,.18)}
  .sgrp h3{margin:0 0 8px;font:500 10.5px Jost,sans-serif;letter-spacing:.2em;text-transform:uppercase;color:#D9C4A4;display:flex;justify-content:space-between;gap:8px}
  .sgrp h3 span{letter-spacing:.02em;text-transform:none;font-size:12.5px;color:#FBF8F3;text-align:right}
  .ssw{display:flex;flex-wrap:wrap;gap:8px}
  .ssw button{width:38px;height:38px;border-radius:50%;border:2px solid rgba(255,255,255,.14);cursor:pointer;padding:0;background-size:cover;background-position:center;position:relative}
  .ssw button.t{border-radius:9px;width:46px} .ssw button[aria-pressed="true"]{border-color:#FBF8F3;box-shadow:0 0 0 2px #B9905C}
  .ssw button.orig{background:repeating-linear-gradient(135deg,#3a2c22 0 6px,#4a3a2e 6px 12px);border-radius:9px;width:46px;font:600 9px Jost,sans-serif;color:#D9C4A4}
  #stylePanel footer{padding:12px 20px calc(14px + env(safe-area-inset-bottom));display:flex;gap:8px;border-top:1px solid rgba(185,144,92,.35)}
  #stylePanel footer button{flex:1;font:500 13px Jost,sans-serif;border-radius:999px;padding:9px 0;cursor:pointer;border:1px solid rgba(185,144,92,.5);background:transparent;color:#FBF8F3}
  #stylePanel footer .go{background:#B9905C;color:#2B1E16;border-color:#B9905C}
  #styleToast{position:fixed;left:calc(50% - 170px);top:58px;transform:translateX(-50%);z-index:14;font:500 13px Jost,sans-serif;color:#FBF8F3;background:rgba(36,26,20,.88);border:1px solid rgba(185,144,92,.5);border-radius:999px;padding:7px 15px;opacity:0;transition:opacity .25s;pointer-events:none}
  #styleToast.on{opacity:1} body.styling .a-enter-vr,body.styling #dbg{display:none!important} body.guided-client #styleBtn{display:none!important}
  @media (max-width:760px){#stylePanel{top:auto;left:0;width:auto;height:58vh;border-left:0;border-top:1px solid rgba(185,144,92,.45);border-radius:18px 18px 0 0;transform:translateY(100%)} #styleBtn{right:16px;top:58px} #styleToast{left:50%}}`;
  document.head.appendChild(css);
  const btn = document.createElement('button'); btn.id = 'styleBtn'; btn.setAttribute('aria-label', 'Style the living room');
  btn.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20c2-1 3-3 3-5a3 3 0 1 1 3 3c-2 0-4 1-6 2z"/><path d="M10 15 20 5a2 2 0 0 0-3-3L7 12"/></svg><span>Style</span>';
  const panel = document.createElement('aside'); panel.id = 'stylePanel'; panel.setAttribute('aria-label', 'Style the living room');
  panel.innerHTML = `<header><div><h2>Style the ${ROOM.name.toLowerCase()}</h2><p id="styleWho">The options agreed with your designer. Click a wall, the sofa or the floor to jump to its options.</p></div><button class="x" aria-label="Close">×</button></header>
    <div id="styleGroups"></div><footer><button class="reset">As designed</button><button class="copy">Copy link</button><button class="go">Go there</button></footer>`;
  const toastEl = document.createElement('div'); toastEl.id = 'styleToast';
  // sit just left of the guide's pill (its label changes width), or under the row when there is no room
  function place() {
    const mic = document.getElementById('mic'), mood = document.getElementById('mood');
    const ref = [mic, mood].find((e) => e && getComputedStyle(e).display !== 'none' && e.getBoundingClientRect().top < 60);      // fixed elements have no offsetParent
    btn.style.top = ''; btn.style.right = '';
    if (!ref) return;
    const r = ref.getBoundingClientRect(), w = btn.offsetWidth || 90, right = innerWidth - r.left + 10;
    if (r.left - w - 10 > 220) { btn.style.top = r.top + 'px'; btn.style.right = right + 'px'; }
    else { btn.style.top = (r.bottom + 10) + 'px'; btn.style.right = (innerWidth - r.right) + 'px'; }
  }
  const mount = () => {
    document.body.append(btn, panel, toastEl);
    addEventListener('resize', place);
    const ro = window.ResizeObserver && new ResizeObserver(place);
    const watch = () => { const m = document.getElementById('mic'), d = document.getElementById('mood'); if (ro) [m, d].forEach((e) => e && ro.observe(e)); place(); };
    new MutationObserver(place).observe(document.body, { attributes: true, attributeFilter: ['class'] });   // ready / voice / agent states show and resize the pills
    watch();
  };
  document.body ? mount() : document.addEventListener('DOMContentLoaded', mount);
  const toast = (t) => { toastEl.textContent = t; toastEl.classList.add('on'); clearTimeout(toast.h); toast.h = setTimeout(() => toastEl.classList.remove('on'), 1800); };
  toastSoon = (t) => setTimeout(() => toast(t), 1500);
  const open = (on) => { document.body.classList.toggle('styling', on); if (on) render(); };
  btn.onclick = (e) => { e.stopPropagation(); open(!document.body.classList.contains('styling')); };
  panel.addEventListener('click', (e) => e.stopPropagation());
  panel.addEventListener('pointerdown', (e) => e.stopPropagation());
  panel.querySelector('.x').onclick = () => open(false);
  panel.querySelector('.reset').onclick = () => { Object.keys(S).forEach((k) => apply(k, 'original')); toast('Back to the original design'); };
  panel.querySelector('.copy').onclick = () => {
    const u = location.href; (navigator.clipboard ? navigator.clipboard.writeText(u) : Promise.reject()).then(() => toast('Link copied: it opens with this design'), () => toast(u));
  };
  panel.querySelector('.go').onclick = () => { const i = V.layout.spots.findIndex((s) => s.name === ROOM.spot); if (i >= 0 && V.nav) V.nav.go(i); };

  function swatch(o) {
    if (o.original) return { cls: 'orig', style: '', text: 'AS<br>BUILT' };
    if (!o.tex) return { cls: '', style: `background:${o.color}` };
    const img = `url(${srcUrl(o.tex)})`;
    return { cls: 't', style: o.color ? `background:${o.color} ${img} center/160%;background-blend-mode:multiply` : `background-image:${img}` };
  }
  function render() {
    const g = document.getElementById('styleGroups'); if (!g || !document.body.classList.contains('styling')) return;
    g.innerHTML = '';
    const who = document.getElementById('styleWho'); if (who && design) who.textContent = (design.client ? design.client + ': ' : '') + 'the options agreed with your designer. Click a wall, the sofa or the floor to jump to its options.';
    Object.values(S).forEach((s) => {
      if (s.options.length < 2) return;                      // nothing to choose on this surface
      const sel = s.options.find((o) => o.id === state[s.key]) || s.options[0];
      const d = document.createElement('section'); d.className = 'sgrp'; d.id = 'sg-' + s.key;
      d.innerHTML = `<h3>${s.label}<span>${sel.name}</span></h3>`;
      const row = document.createElement('div'); row.className = 'ssw';
      s.options.forEach((o) => {
        const b = document.createElement('button'), sw = swatch(o);
        b.className = sw.cls; b.style.cssText = sw.style; if (sw.text) b.innerHTML = sw.text;
        b.title = o.name; b.setAttribute('aria-label', s.label + ': ' + o.name); b.setAttribute('aria-pressed', o.id === state[s.key]);
        b.onclick = () => apply(s.key, o.id); row.appendChild(b);
      });
      d.appendChild(row); g.appendChild(d);
    });
  }
  function focus(key) {
    open(true);
    const el = document.getElementById('sg-' + key); if (!el) return;
    el.classList.add('hot'); el.scrollIntoView({ behavior: 'smooth', block: 'center' }); setTimeout(() => el.classList.remove('hot'), 1400);
  }

  /* ---------------- headset dashboard: a floating swatch board in VR ---------------- */
  // Accessible from anywhere in VR via the waist dock (minimap.js), or in the living room via the paintbrush badge
  // or looking at any styled surface. Surface tabs on top, color/material tiles below (paged if > 10), actions at bottom.
  let picker = null;                                        // { group, key, page, x, y, z }
  const choosable = () => Object.values(S).filter((s) => s.options.length > 1);
  const available = () => V.guided !== 'client' && choosable().length > 0;
  const inRoom = () => {
    const n = V.nav;
    return !!(n && n.px >= ROOM.x0 - .35 && n.px <= ROOM.x1 + .35 && n.py >= ROOM.y0 - .35 && n.py <= ROOM.y1 + .35 && n.levelOf(n.z) === n.levelOf(ROOM.z0));
  };
  const imgs = {};
  function withImg(src, fn) {
    const i = imgs[src] || (imgs[src] = Object.assign(new Image(), { crossOrigin: 'anonymous', src: srcUrl(src) }));
    if (i.complete && i.naturalWidth) fn(i); else i.addEventListener('load', () => fn(i), { once: true });
  }
  function plate(w, h, userData, draw) {                     // a flat canvas-drawn rectangle, w x h metres
    const c = document.createElement('canvas'); c.width = Math.round(w * 1200); c.height = Math.round(h * 1200);
    const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace;
    draw(c.getContext('2d'), c.width, c.height, () => (tex.needsUpdate = true));
    const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ map: tex, transparent: true, depthTest: false, depthWrite: false, toneMapped: false, fog: false }));
    m.renderOrder = userData.kind === 'board' ? 990 : 991; m.userData = userData; return m;      // drawn over walls and furniture
  }
  function box2d(x, w, h, r, fill, stroke, lw = 6) {
    x.beginPath(); x.roundRect(4, 4, w - 8, h - 8, r); x.fillStyle = fill; x.fill();
    if (stroke) { x.lineWidth = lw; x.strokeStyle = stroke; x.stroke(); }
  }
  function words(x, text, cx, cy, size, color, max, align = 'center', weight = 500) {
    x.fillStyle = color; x.font = `${weight} ${size}px Jost, Helvetica, Arial, sans-serif`; x.textAlign = align; x.textBaseline = 'middle'; x.fillText(text, cx, cy, max);
  }
  const button = (w, h, text, on, userData, opts = {}) => plate(w, h, userData, (x, W, H) => {
    box2d(x, W, H, H / 2 - 4, on ? '#B9905C' : (opts.fill || 'rgba(68,50,39,.96)'), opts.stroke || 'rgba(185,144,92,.85)');
    words(x, text, W / 2, H / 2 + 2, opts.size || 34, on ? '#2B1E16' : (opts.ink || '#FBF8F3'), W - 24);
  });
  const tabButton = (k, on) => plate(.18, .072, { kind: 'tab', key: k.key }, (x, W, H) => {
    const cur = (k.options.find((o) => o.id === state[k.key]) || k.options[0]) || {};
    box2d(x, W, H, H / 2 - 4, on ? '#B9905C' : 'rgba(64,48,37,.96)', on ? '#FBF8F3' : 'rgba(185,144,92,.75)');
    const cx = 34, cy = H / 2, r = 11;
    x.beginPath(); x.arc(cx, cy, r, 0, 7);
    if (cur.original) { x.strokeStyle = on ? 'rgba(43,30,22,.5)' : 'rgba(217,196,164,.55)'; x.lineWidth = 3; x.stroke(); }
    else { x.fillStyle = cur.color || '#D9C4A4'; x.fill(); x.strokeStyle = on ? '#2B1E16' : '#FBF8F3'; x.lineWidth = 2.5; x.stroke(); }
    words(x, k.short, W / 2 + 10, H / 2 + 2, 32, on ? '#2B1E16' : '#FBF8F3', W - 56, 'center', 600);
  });
  const tile = (key, o, on) => plate(.18, .2, { kind: 'option', key, id: o.id }, (x, W, H, done) => {
    box2d(x, W, H, 22, on ? '#B9905C' : 'rgba(60,44,34,.96)', on ? '#FBF8F3' : 'rgba(185,144,92,.35)');
    const x0 = 20, y0 = 16, w = W - 40, h = H - 76, cx = W / 2, cy = y0 + h / 2;
    words(x, o.name, W / 2, H - 30, 28, on ? '#2B1E16' : '#FBF8F3', W - 20, 'center', on ? 600 : 500);
    if (o.original) {
      x.save(); x.beginPath(); x.roundRect(x0, y0, w, h, 14); x.clip();
      x.fillStyle = '#3a2c22'; x.fillRect(x0, y0, w, h);
      x.strokeStyle = '#4c3b2f'; x.lineWidth = 10;
      for (let k = -h; k < w + h; k += 24) { x.beginPath(); x.moveTo(x0 + k, y0); x.lineTo(x0 + k + h, y0 + h); x.stroke(); }
      words(x, 'AS BUILT', cx, cy, 28, '#D9C4A4', w); x.restore();
    } else if (!o.tex) {
      const rad = Math.min(w, h) * .42;
      x.beginPath(); x.arc(cx, cy, rad, 0, 7); x.fillStyle = o.color || '#ffffff'; x.fill();
      x.lineWidth = on ? 5 : 3; x.strokeStyle = on ? '#2B1E16' : 'rgba(255,255,255,.35)'; x.stroke();
    } else {
      x.save(); x.beginPath(); x.roundRect(x0, y0, w, h, 14); x.clip();
      x.fillStyle = o.color || '#8a7a68'; x.fillRect(x0, y0, w, h); x.restore();
      withImg(o.tex, (img) => {
        x.save(); x.beginPath(); x.roundRect(x0, y0, w, h, 14); x.clip();
        x.drawImage(img, x0 - w * .3, y0 - h * .3, w * 1.6, w * 1.6);
        if (o.color) { x.globalCompositeOperation = 'multiply'; x.fillStyle = o.color; x.fillRect(x0, y0, w, h); }
        x.restore(); done();
      });
    }
    if (on) {
      x.fillStyle = '#2B1E16'; x.beginPath(); x.arc(W - 28, 28, 16, 0, 7); x.fill();
      x.strokeStyle = '#FBF8F3'; x.lineWidth = 4; x.lineCap = x.lineJoin = 'round';
      x.beginPath(); x.moveTo(W - 35, 28); x.lineTo(W - 30, 34); x.lineTo(W - 21, 22); x.stroke();
    }
  });
  function drawPicker() {
    const g = picker.group, keys = choosable(), s = S[picker.key];
    g.children.slice().forEach((m) => { g.remove(m); m.geometry.dispose(); m.material.map.dispose(); m.material.dispose(); });
    const COLS = 5, PER_PAGE = 10, DX = .19, DY = .215;
    const pages = Math.max(1, Math.ceil(s.options.length / PER_PAGE));
    picker.page = Math.max(0, Math.min(pages - 1, picker.page || 0));
    const slice = s.options.slice(picker.page * PER_PAGE, (picker.page + 1) * PER_PAGE);
    const rows = Math.max(1, Math.ceil(slice.length / COLS));
    const gridTop = -.03, pageY = pages > 1 ? gridTop - rows * DY - .042 : null;
    const footerY = pages > 1 ? pageY - .085 : gridTop - rows * DY - .095;
    const top = .165, bottom = rows === 2 && pages === 1 ? -.65 : footerY - .07;
    const board = plate(1.01, top - bottom, { kind: 'board' }, (x, W, H) => box2d(x, W, H, 42, 'rgba(32,22,16,.93)', 'rgba(185,144,92,.65)'));
    board.position.set(0, (top + bottom) / 2, -.004); g.add(board);
    const curOpt = s.options.find((o) => o.id === state[s.key]) || s.options[0];
    const hdr = plate(.94, .068, { kind: 'hdr' }, (x, W, H) => {
      words(x, `${ROOM.name}${design && design.client ? ' · ' + design.client : ''}`, 12, H / 2, 31, '#FBF8F3', W * .52, 'left', 600);
      words(x, `${s.short}: ${curOpt ? curOpt.name : 'As designed'}`, W - 12, H / 2, 29, '#F1D7AE', W * .45, 'right', 500);
    });
    hdr.position.set(0, .108, 0); g.add(hdr);
    const add = (m, x, y) => { m.position.set(x, y, 0); g.add(m); };
    keys.forEach((k, i) => add(tabButton(k, k.key === picker.key), (i - (keys.length - 1) / 2) * DX, .02));
    slice.forEach((o, i) => add(tile(s.key, o, o.id === state[s.key]), (i % COLS - (COLS - 1) / 2) * DX, gridTop - DY / 2 - Math.floor(i / COLS) * DY));
    if (pages > 1) {
      if (picker.page > 0) add(button(.18, .064, '‹ Prev', false, { kind: 'page', dir: -1 }, { size: 30 }), -.22, pageY);
      const pg = plate(.18, .056, { kind: 'hdr' }, (x, W, H) => words(x, `${picker.page + 1} / ${pages}`, W / 2, H / 2, 30, '#D9C4A4', W));
      add(pg, 0, pageY);
      if (picker.page < pages - 1) add(button(.18, .064, 'Next ›', false, { kind: 'page', dir: 1 }, { size: 30 }), .22, pageY);
    }
    const acts = [];
    if (!inRoom()) acts.push({ w: .26, label: 'Go to room', ud: { kind: 'go' }, on: true });
    const anyCustom = Object.values(S).some((x) => state[x.key] && state[x.key] !== 'original');
    acts.push({ w: .26, label: 'As designed', ud: { kind: 'reset' }, on: false, ink: anyCustom ? '#FBF8F3' : '#9c8b76' });
    acts.push({ w: .24, label: 'Close', ud: { kind: 'close' }, on: false });
    const gap = .03, totW = acts.reduce((a, b) => a + b.w, 0) + gap * (acts.length - 1);
    let ax = -totW / 2;
    acts.forEach((a) => { add(button(a.w, .072, a.label, a.on, a.ud, { size: 32, ink: a.ink }), ax + a.w / 2, footerY); ax += a.w + gap; });
    g.updateMatrixWorld(true);                              // so the gaze can hit the new controls this very frame
  }
  function closePicker() {
    const n = V.nav; if (!picker) return;
    picker.group.children.forEach((m) => { m.geometry.dispose(); m.material.map.dispose(); m.material.dispose(); });
    picker.group.removeFromParent(); picker = null; n.modal = n.target = null; n._vis = 1;    // rings and badges come back at once
  }
  function pageForCurrent(key) {
    const s = S[key]; if (!s) return 0;
    const idx = s.options.findIndex((o) => o.id === state[key]);
    return idx >= 0 ? Math.floor(idx / 10) : 0;
  }
  function openPicker(key) {
    const n = V.nav, sc = document.querySelector('a-scene'), keys = choosable();
    if (picker || !keys.length || n.fadeDir !== 0 || n.liftSeq || V.guided === 'client') return;
    const eye = new T.Vector3(), dir = new T.Vector3();
    sc.camera.getWorldPosition(eye); sc.camera.getWorldDirection(dir); dir.y = 0;
    if (dir.lengthSq() < 1e-4) dir.set(0, 0, -1); else dir.normalize();
    const g = new T.Group(); g.userData.noProbe = true; g.position.copy(eye).addScaledVector(dir, 1.32); g.position.y -= .04; g.rotation.y = Math.atan2(-dir.x, -dir.z);
    sc.object3D.add(g);
    const startKey = keys.some((s) => s.key === key) ? key : keys[0].key;
    picker = { group: g, key: startKey, page: pageForCurrent(startKey), x: n.px, y: n.py, z: n.z };
    n.modal = {
      hits: g.children,
      confirm(t) {
        if (!t || t.kind === 'close') closePicker();        // pressing away from the board closes it too
        else if (t.kind === 'tab') { picker.key = t.key; picker.page = pageForCurrent(t.key); drawPicker(); }
        else if (t.kind === 'page') { picker.page += t.dir; drawPicker(); }
        else if (t.kind === 'option') apply(t.key, t.id);   // redrawn by the vstyle event below
        else if (t.kind === 'reset') { Object.keys(S).forEach((k) => apply(k, 'original')); drawPicker(); }
        else if (t.kind === 'go') { const i = V.layout.spots.findIndex((s) => s.name === ROOM.spot); closePicker(); if (i >= 0) n.go(i); }
      },
      look(t) {
        if (Math.hypot(n.px - picker.x, n.py - picker.y) > .8 || Math.abs(n.z - picker.z) > .5) return closePicker();    // walked or jumped away
        const hit = t && t.kind !== 'board' && t.kind !== 'hdr';
        g.children.forEach((m) => m.scale.setScalar(hit && m.userData === t ? 1.08 : 1));
      },
    };
    n._vis = 1; if (V.voice) V.voice.say('', false, 0);     // clear the "press to choose" message
    drawPicker();
  }
  // the voice guide: open the styling window (headset board or page panel) at a surface; says whether it was open already
  function dashboard(key) {
    const vr = document.querySelector('a-scene').is('vr-mode'); if (!available()) return null;
    if (V.furn) V.furn.close();
    if (!vr) { const was = document.body.classList.contains('styling'); if (key) focus(key); else open(true); return was ? 'already open' : 'opened'; }
    if (!picker) { openPicker(key); return picker ? 'opened' : null; }
    if (key && choosable().some((s) => s.key === key)) { picker.key = key; picker.page = pageForCurrent(key); drawPicker(); }
    return 'already open';
  }
  const closeAll = () => { open(false); closePicker(); };

  /* ---------------- the option closest to any colour ("orange" on these walls = Terracotta) ---------------- */
  function oklab(hex) {
    const [r, g, b] = [1, 3, 5].map((i) => { const c = parseInt(hex.slice(i, i + 2), 16) / 255; return c <= .04045 ? c / 12.92 : ((c + .055) / 1.055) ** 2.4; });
    const l = Math.cbrt(.4122 * r + .5363 * g + .0515 * b), m = Math.cbrt(.2119 * r + .6807 * g + .1074 * b), s = Math.cbrt(.0883 * r + .2817 * g + .63 * b);
    return [.2105 * l + .7936 * m - .0041 * s, 1.978 * l - 2.4286 * m + .4506 * s, .0259 * l + .7828 * m - .8087 * s];
  }
  // a real colour is matched by its hue first (a lighter or darker orange is still orange); black, white and grey by brightness
  function colorGap(want, have) {
    const a = oklab(want), b = oklab(have), c = Math.hypot(a[1], a[2]), grey = c < .035, w = Math.max(.4, 1 - (c - .035) * 7);      // pale shades: how light it is counts more
    return grey ? Math.hypot(a[0] - b[0], 5 * Math.hypot(b[1], b[2])) : Math.hypot(w * (a[0] - b[0]), a[1] - b[1], a[2] - b[2]);
  }
  console.assert(colorGap('#FFA500', '#C47652') < colorGap('#FFA500', '#DCC7A6') && colorGap('#000000', '#4C4E51') < colorGap('#000000', '#34445F'), '[style] colour match');
  const seen = {};                                           // option id -> the colour it stands for: its own strong tint, else the average of its texture
  const shownColor = (o) => seen[o.id] || (seen[o.id] = !o.tex || (o.color && Math.hypot(...oklab(o.color).slice(1)) > .05) ? Promise.resolve(o.color || null) : new Promise((ok) => {
    const t = setTimeout(() => ok(o.color || null), 4000);
    withImg(o.tex, (img) => {
      clearTimeout(t);
      try {
        const c = document.createElement('canvas'); c.width = c.height = 16; const x = c.getContext('2d'); x.drawImage(img, 0, 0, 16, 16);
        if (o.color) { x.globalCompositeOperation = 'multiply'; x.fillStyle = o.color; x.fillRect(0, 0, 16, 16); }
        const d = x.getImageData(0, 0, 16, 16).data, m = [0, 0, 0]; for (let i = 0; i < d.length; i += 4) for (let k = 0; k < 3; k++) m[k] += d[i + k] / 256;
        ok('#' + m.map((v) => Math.round(v).toString(16).padStart(2, '0')).join(''));
      } catch (e) { ok(o.color || null); }
    });
  }));
  async function closest(key, hex) {                        // -> { id, name, gap } or null
    if (!S[key] || !/^#[0-9a-f]{6}$/i.test(hex || '')) return null;
    const all = await Promise.all(S[key].options.filter((o) => !o.original).map(async (o) => { const c = await shownColor(o); return c && { id: o.id, name: o.name, gap: colorGap(hex, c) }; }));
    return all.filter(Boolean).sort((a, b) => a.gap - b.gap)[0] || null;
  }
  document.addEventListener('vstyle', () => picker && drawPicker());      // also when voice changes a finish
  function brushIcon() {                                     // round badge with a paintbrush, like the seat badge
    const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d');
    x.fillStyle = 'rgba(43,30,22,0.85)'; x.beginPath(); x.arc(64, 64, 58, 0, 7); x.fill();
    x.lineWidth = 5; x.strokeStyle = '#B9905C'; x.stroke();
    x.strokeStyle = '#FBF8F3'; x.lineWidth = 8; x.lineCap = x.lineJoin = 'round';
    x.beginPath(); x.moveTo(92, 34); x.lineTo(62, 66); x.stroke();
    x.fillStyle = '#FBF8F3'; x.beginPath(); x.moveTo(56, 66); x.bezierCurveTo(38, 68, 46, 88, 30, 94); x.bezierCurveTo(52, 102, 70, 90, 64, 74); x.fill();
    const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; return t;
  }
  function addBadge(sc) {                                    // in the headset: a paintbrush over the middle of the room
    const n = V.nav, cx = (ROOM.x0 + ROOM.x1) / 2, cy = (ROOM.y0 + ROOM.y1) / 2;
    const sp = new T.Sprite(new T.SpriteMaterial({ map: brushIcon(), transparent: true, depthWrite: false, toneMapped: false }));
    sp.position.copy(V.B(cx, cy, ROOM.z0 + 1.3)); sp.scale.setScalar(.22); sp.userData = { t: 'act', i: n.acts.length };
    n.markers.add(sp); n.hits.push(sp); sp.visible = false;
    n.acts.push({ kind: 'style', sp, size: .22, label: 'Style this room', run: () => openPicker(), show: () => {
      const d = Math.hypot(n.px - cx, n.py - cy);
      return sc.is('vr-mode') && available() && n.levelOf(n.z) === n.levelOf(ROOM.z0) && d < 5.5 && n.sight(n.px, n.py, cx, cy, n.z);
    } });
  }

  /* ---------------- clicks (laptop) and gaze + button (headset) ---------------- */
  document.addEventListener('villa-ready', () => {}, { once: true });
  function wire() {
    const sc = document.querySelector('a-scene'), cv = sc.canvas; let down = null;
    cv.addEventListener('pointerdown', (e) => (down = [e.clientX, e.clientY]));
    cv.addEventListener('pointerup', (e) => {
      if (!down || Math.hypot(e.clientX - down[0], e.clientY - down[1]) > 6 || !document.body.classList.contains('styling')) return;
      const r = cv.getBoundingClientRect(), k = surfaceAt(new T.Vector2((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1));
      if (k) focus(k);
    });
    const n = V.nav, confirm = n.confirm.bind(n);
    n.confirm = () => {                                     // in the headset: nothing targeted + looking at a styled surface = open the picker there
      if (!n.target && !n.modal && sc.is('vr-mode') && V.guided !== 'client') { const k = surfaceAt(new T.Vector2(0, 0)); if (k) return openPicker(k); }
      return confirm();
    };
    addBadge(sc);
    let hover = null, vrAt = 0;
    sc.addEventListener('enter-vr', () => { hover = surfaceAt(new T.Vector2(0, 0)); vrAt = performance.now(); open(false); if (available() && V.voice) V.voice.say('Look down for Style', false, 2200); });
    sc.addEventListener('exit-vr', closePicker);
    setInterval(() => {                                     // headset hint when the gaze lands on a styled surface
      if (!sc.is('vr-mode') || n.target || n.modal || V.guided === 'client' || performance.now() - vrAt < 2300) { if (!sc.is('vr-mode') || n.target || n.modal) hover = null; return; }
      const k = surfaceAt(new T.Vector2(0, 0));
      if (k && k !== hover && V.voice) V.voice.say(S[k].short + ' · press to choose', false, 1800);
      hover = k;
    }, 400);
  }
  const whenReady = () => (V.nav && V.nav.ready ? wire() : setTimeout(whenReady, 300));
  whenReady();

  /* ---------------- words: "make the walls sage", "oak floor", "navy sofa" (voice commands and the voice guide) ---------------- */
  const WORDS = { walls: /\bwalls?\b|paint/, feature: /feature|tv wall|panel/, wood: /\bwood\b|shelves|tv unit|cabinet/, sofa: /sofa|couch|fabric|upholster/, floor: /floor/ };
  function parse(text) {
    const t = ' ' + text.toLowerCase() + ' ';
    if (/as designed|original|reset|as built/.test(t) && /style|design|room|everything|all/.test(t)) return { reset: true };
    for (const [key, re] of Object.entries(WORDS)) {
      if (!re.test(t) || !S[key]) continue;
      const o = S[key].options.slice().sort((a, b) => b.name.length - a.name.length).find((x) => t.includes(x.name.toLowerCase()) || x.name.toLowerCase().split(' ').some((w) => w.length > 3 && !/paint|wall|plank|tile|velvet|marble/.test(w) && t.includes(' ' + w)));
      if (o) return { key, id: o.id, name: o.name, label: S[key].label };
    }
    return null;
  }
  function run(cmd) {
    if (!cmd) return false;
    if (cmd.reset) { Object.keys(S).forEach((k) => apply(k, 'original')); return true; }
    apply(cmd.key, cmd.id); return true;
  }

  if (qs.get('design')) loadSet(qs.get('design'));
  V.style = { room: ROOM, surfaces: S, state, apply, adopt, syncHash, postPicks, parse, run, focus, encode, decode, loadSet, openPicker, available, dashboard, closeAll, closest, inRoom, get openKey() { return picker && picker.key; }, ui: { plate, button, box2d, words }, get code() { return design && design.code; },
    // for the voice guide: what can be changed, and what a surface currently is
    catalogue: () => Object.values(S).filter((s) => s.options.length > 1).map((s) => ({ surface: s.key, label: s.label, current: (s.options.find((o) => o.id === state[s.key]) || {}).name, options: s.options.map((o) => o.name) })),
    describe: (matName, point) => { const s = Object.values(S).find((x) => x.m.name === matName); if (!s || !inBox(point) || state[s.key] === 'original') return null; return (s.options.find((o) => o.id === state[s.key]) || {}).name; },
  };
})();
