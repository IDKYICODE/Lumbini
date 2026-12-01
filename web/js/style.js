/* Style a room: change the walls, feature wall, wood, sofa and floor of the living room (experiment; more rooms later).
   How it works: the baked lighting is separate from surface colour, so a new colour or texture is lit correctly at
   once. Each restyled material gets a "style zone" (villa.js patchSurface): inside the room's box the shader takes the
   colour / texture / relief / gloss from uniforms, outside it keeps the original - so a wall or floor that runs on
   into the dining room changes only up to the room's edge. Every swap is a uniform change (no shader rebuild), and
   all option textures are uploaded to the GPU at start, so swaps are instant.
   Laptop: the Style pill opens the panel; click a wall / sofa / floor to jump to it. Headset: look at a surface and
   press button 0 (or Enter) to step through its options. The design is kept in the link (#style=...). */
(function () {
  const T = AFRAME.THREE, V = (window.V = window.V || {});

  /* ---------------- the room (plan metres: x east, y north; heights above ground) ---------------- */
  const ROOM = { key: 'living', name: 'Living room', spot: 'Living', x0: 6.97, y0: 10.54, x1: 12.07, y1: 15.36, z0: .40, z1: 3.70 };

  /* ---------------- catalogue ---------------- */
  // paint keeps the wall's own plaster texture and only re-tints it; finishes bring their own texture (tile = metres per repeat)
  const paint = (id, name, color) => ({ id, name, color });
  const fin = (id, name, tex, tile, o = {}) => ({ id, name, tex, tile: [].concat(tile, tile).slice(0, 2), ...o });
  const PAINTS = [
    paint('ivory', 'Ivory', '#F3EBDA'), paint('sand', 'Sand', '#DCC7A6'), paint('greige', 'Greige', '#BDB3A5'), paint('sage', 'Sage', '#A9B79B'),
    paint('olive', 'Olive grove', '#7E8766'), paint('dusk', 'Dusty blue', '#93A6B7'), paint('navy', 'Midnight navy', '#34445F'),
    paint('terracotta', 'Terracotta', '#C47652'), paint('blush', 'Blush', '#E3C2B6'), paint('charcoal', 'Charcoal', '#4C4E51'),
  ];
  const WOODS = [
    fin('walnutw', 'Walnut', 'walnut_veneer', 1.2), fin('teakw', 'Teak', 'teak_veneer', 1.5), fin('oakw', 'Natural oak', 'oak_veneer_01', 1.2),
    fin('smoked', 'Smoked walnut', 'walnut_veneer', 1.2, { color: '#7C6A5E' }), fin('whiteoak', 'Washed oak', 'oak_veneer_01', 1.2, { color: '#F2ECE2' }),
  ];
  const SURFACES = [
    { key: 'walls', label: 'Walls', mat: 'paint', options: PAINTS },
    { key: 'feature', label: 'TV feature wall', mat: 'walnutV', options: WOODS.concat([
      fin('fluted', 'Fluted panel', 'fluted', [.48, 3], { color: '#C9B9A2' }), fin('stone', 'Stone cladding', 'stone_tile_wall', 2),
      fin('marblew', 'Book-matched marble', 'marble_01', 1.6, { gloss: .22 }), paint('fsage', 'Sage paint', '#A9B79B'), paint('fnavy', 'Navy paint', '#34445F')]) },
    { key: 'wood', label: 'Wood finish (TV unit, shelves)', mat: 'walnut', options: WOODS },
    { key: 'sofa', label: 'Sofa fabric', mat: 'boucle', options: [
      paint('sand2', 'Sand bouclé', '#D9C8AE'), paint('grey2', 'Grey bouclé', '#B7B3AC'),
      fin('sage', 'Sage velvet', 'velour_velvet_g', .6, { color: '#7E9472' }), fin('navy', 'Navy velvet', 'velour_velvet_g', .6, { color: '#2E3F6E' }),
      fin('rust', 'Rust velvet', 'velour_velvet_g', .6, { color: '#A65A3C' }), fin('mustard', 'Mustard velvet', 'velour_velvet_g', .6, { color: '#C99A3E' }),
      fin('linen', 'Grey linen', 'rough_linen_g', .4, { color: '#A29C93' }), fin('herring', 'Herringbone wool', 'poly_wool_herringbone_g', .5, { color: '#C2B6A4' }),
      fin('leather', 'Tan leather', 'fabric_leather_02', .8, { color: '#C98F5E' })] },
    { key: 'floor', label: 'Floor', mat: 'marble', options: [
      fin('statuario', 'Statuario marble', 'marble_01', 2.4, { gloss: .55 }), fin('oakp', 'Oak planks', 'oak_wood_planks', 2.0, { gloss: .08 }),
      fin('oakl', 'Light oak planks', 'oak_planks', 2.4, { gloss: .1 }), fin('terrazzo', 'Terrazzo', 'terrazzo_tiles', 1.6, { gloss: .25 }),
      fin('granite', 'Granite tile', 'granite_tile', 1.2, { gloss: .2 })] },
  ];
  SURFACES.forEach((s) => s.options.unshift({ id: 'original', name: 'As designed', original: true }));

  /* ---------------- setup: give the room's materials a style zone, upload every option texture ---------------- */
  const S = {}, state = {}, texCache = {};
  let renderer = null, ready = false;
  const box = { min: new T.Vector3(ROOM.x0, ROOM.z0, -ROOM.y1), max: new T.Vector3(ROOM.x1, ROOM.z1, -ROOM.y0) };
  const white = new T.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); white.needsUpdate = true;
  const flat = new T.DataTexture(new Uint8Array([128, 128, 255, 255]), 1, 1); flat.needsUpdate = true;
  function texOf(name) {
    if (texCache[name]) return texCache[name];
    let t = V.hqTex && V.hqTex[name];                       // compressed high tier when loaded
    if (!t) {
      t = new T.TextureLoader().load('assets/tex/' + name + '.jpg', (x) => renderer && renderer.initTexture(x));
      t.flipY = false; t.colorSpace = T.SRGBColorSpace; t.anisotropy = V.Q.aniso;
    }
    t.wrapS = t.wrapT = T.RepeatWrapping;
    if (renderer && t.image) renderer.initTexture(t);
    return (texCache[name] = t);
  }
  const norOf = (name) => (V.hqNor && V.hqNor[name]) || null;

  V.beforeProbes = (r) => {
    renderer = r;
    const gf = V.zones && V.zones.gf; if (!gf) return;
    SURFACES.forEach((s) => {
      const m = gf.meshes.map((o) => o.material).find((x) => x && !Array.isArray(x) && x.name === s.mat && x.userData.k === 'std');
      if (!m) { console.warn('[style] no material', s.mat); return; }
      const u = { uSMin: { value: box.min }, uSMax: { value: box.max }, uSOn: { value: 0 }, uSColor: { value: new T.Color(1, 1, 1) },
        uSMap: { value: white }, uSHasMap: { value: 0 }, uSRep: { value: new T.Vector2(1, 1) }, uSNor: { value: flat }, uSHasNor: { value: 0 },
        uSGloss: { value: m.userData.glossWant || 0 } };
      m.userData.sty = { u }; V.patchSurface(m);
      S[s.key] = { ...s, m, u, tile: m.userData.tile || [1, 1], gloss0: m.userData.glossWant || 0 };
      s.options.forEach((o) => o.tex && texOf(o.tex));                        // upload now: swaps never wait
    });
    ready = true;
    const want = decode(location.hash);
    Object.keys(S).forEach((k) => apply(k, want[k] || 'original', { quiet: true }));
    console.log('[style] living room ready:', Object.keys(S).join(', '));
  };

  /* ---------------- applying a choice ---------------- */
  let recapT = 0;
  function apply(key, id, opts = {}) {
    const s = S[key]; if (!s) return null;
    const o = s.options.find((x) => x.id === id) || s.options[0], u = s.u;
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
      u.uSGloss.value = o.gloss != null ? o.gloss : s.gloss0;
    }
    if (!opts.quiet) {
      syncHash(); render();
      // the floor and glass reflect the room: refresh this room's reflections a moment after the last change
      clearTimeout(recapT); recapT = setTimeout(() => V.recapture && V.recapture(['living']), 350);
      document.dispatchEvent(new CustomEvent('vstyle', { detail: { key, id: o.id, from: opts.from || 'local' } }));
    }
    return o;
  }
  function cycle(key, d = 1) {
    const s = S[key], i = s.options.findIndex((o) => o.id === state[key]);
    const o = apply(key, s.options[(i + d + s.options.length) % s.options.length].id);
    if (V.voice) V.voice.say(s.label.replace(/ \(.*/, '') + ': ' + o.name, false, 2200);
  }
  const encode = () => Object.entries(state).filter(([, v]) => v !== 'original').map(([k, v]) => k + '.' + v).join(',');
  function decode(h) {
    const m = /style=([^&]*)/.exec(h || ''), out = {};
    if (m) decodeURIComponent(m[1]).split(',').forEach((p) => { const [k, v] = p.split('.'); if (k && v) out[k] = v; });
    return out;
  }
  function syncHash() { const e = encode(); history.replaceState(null, '', location.pathname + location.search + (e ? '#style=' + e : '')); }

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
      const s = Object.values(S).find((x) => x.m.name === m.name && m.userData.sty);
      return s ? s.key : null;
    }
    return null;
  }

  /* ---------------- panel ---------------- */
  const css = document.createElement('style');
  css.textContent = `
  #styleBtn{position:fixed;top:14px;right:220px;z-index:12;display:none;align-items:center;gap:7px;font:500 12.5px Jost,sans-serif;letter-spacing:.06em;color:var(--ink);background:var(--panel);border:1px solid rgba(185,144,92,.55);border-radius:999px;padding:8px 14px 8px 11px;cursor:pointer;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px)}
  #styleBtn svg{width:16px;height:16px} body.ready:not(.vr) #styleBtn{display:flex} body.styling #styleBtn{background:#B9905C;color:#2B1E16;border-color:#B9905C}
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
  panel.innerHTML = `<header><div><h2>Style the ${ROOM.name.toLowerCase()}</h2><p>Pick a finish: it changes in place. Click a wall, the sofa or the floor to jump to its options.</p></div><button class="x" aria-label="Close">×</button></header>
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
    const img = `url(assets/tex/${o.tex}.jpg)`;
    return { cls: 't', style: o.color ? `background:${o.color} ${img} center/160%;background-blend-mode:multiply` : `background-image:${img}` };
  }
  function render() {
    const g = document.getElementById('styleGroups'); if (!g || !document.body.classList.contains('styling')) return;
    g.innerHTML = '';
    Object.values(S).forEach((s) => {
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
    n.confirm = () => {                                     // in the headset: nothing targeted + looking at a styled surface = next option
      if (!n.target && sc.is('vr-mode') && V.guided !== 'client') { const k = surfaceAt(new T.Vector2(0, 0)); if (k) return cycle(k, 1); }
      return confirm();
    };
    let hover = null;
    sc.addEventListener('enter-vr', () => (hover = null));
    setInterval(() => {                                     // headset hint when the gaze lands on a styled surface
      if (!sc.is('vr-mode') || n.target || V.guided === 'client') { hover = null; return; }
      const k = surfaceAt(new T.Vector2(0, 0));
      if (k && k !== hover && V.voice) V.voice.say(S[k].label.replace(/ \(.*/, '') + ' · press to change', false, 1800);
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

  V.style = { room: ROOM, surfaces: S, state, apply, cycle, parse, run, focus, encode, decode,
    // for the voice guide: what can be changed, and what a surface currently is
    catalogue: () => Object.values(S).map((s) => ({ surface: s.key, label: s.label, current: (s.options.find((o) => o.id === state[s.key]) || {}).name, options: s.options.map((o) => o.name) })),
    describe: (matName, point) => { const s = Object.values(S).find((x) => x.m.name === matName); if (!s || !inBox(point) || state[s.key] === 'original') return null; return (s.options.find((o) => o.id === state[s.key]) || {}).name; },
  };
})();
