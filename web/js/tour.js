/* Auto tour: takes the visitor through every room on its own. In each room it speaks a short description (the
   browser's own voice: no AI, no key), shows the room's size on the floor the first time in that room, waits a few
   seconds and moves on. The visitor can ask the voice guide (Gemini) a question at any point: the tour waits until
   that conversation ends. Walking around or sitting holds the tour too; N / P or the remote's next / previous skip.
   Start: the "Auto tour" button, the T key, or a link with ?tour (&dwell=seconds to wait in each room, default 7).
   The stops and their words: assets/tour.json. */
(function () {
  const V = (window.V = window.V || {}), qs = new URLSearchParams(location.search);
  const DWELL = (qs.get('dwell') ? +qs.get('dwell') : 7) * 1000;
  let STOPS = [], on = false, paused = false, k = 0, phase = 'idle', t0 = 0, anchor = null, warned = -1;
  const said = new Set(), sized = new Set();
  const loaded = fetch('assets/tour.json').then((r) => r.json()).then((j) => (STOPS = j.stops || [])).catch(() => {});
  const spotOf = (i) => (STOPS[i] && V.layout ? V.layout.spots.findIndex((s) => s.name === STOPS[i].spot) : -1);
  const vr = () => document.body.classList.contains('vr');

  /* ---------------- the page: a start button, and a bar with the words, the countdown and the controls ---------------- */
  const css = document.createElement('style');
  css.textContent = `#tourBtn{position:fixed;left:50%;bottom:96px;transform:translateX(-50%);z-index:12;display:none;align-items:center;gap:8px;font:500 13px Jost,sans-serif;letter-spacing:.06em;color:var(--ink);background:var(--panel);border:1px solid rgba(185,144,92,.55);border-radius:999px;padding:9px 18px 9px 14px;cursor:pointer;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px)}
  #tourBtn svg{width:14px;height:14px}body.ready:not(.vr):not(.touring):not(.seated):not(.agent-on) #tourBtn{display:flex}body[class*=guided-] #tourBtn{display:none!important}
  #tourBar{position:fixed;left:16px;top:252px;z-index:12;width:300px;display:none;flex-direction:column;gap:8px;font:500 14.5px/1.45 Jost,sans-serif;color:var(--ink);background:var(--panel);border:1px solid rgba(185,144,92,.55);border-radius:18px;padding:12px 16px;backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px)}
  body.touring:not(.vr):not(.agent-on) #tourBar{display:flex}@media (max-width:700px),(max-height:560px){#tourBar{left:50%;transform:translateX(-50%);width:calc(100vw - 32px);top:auto;bottom:118px}body.touring.seated #tourBar{bottom:142px}}   /* left, under the mini-map: the floor (room sizes) and the top buttons stay clear */
  #tourBar p{margin:0}#tourSize{font:600 13px Jost,sans-serif;letter-spacing:.05em;color:var(--gold)}#tourSize:empty{display:none}#tourBar .row{display:flex;gap:8px;align-items:center;flex-wrap:wrap}#tourNext{flex-basis:100%;font-size:12.5px;letter-spacing:.04em;color:#E9DCC9}
  #tourBar button{font:500 12.5px Jost,sans-serif;letter-spacing:.05em;color:var(--ink);background:transparent;border:1px solid rgba(185,144,92,.55);border-radius:999px;padding:6px 13px;cursor:pointer}
  #tourBar button:hover,#tourBar button:focus-visible,#tourBtn:hover{border-color:var(--gold);outline:none}`;
  document.head.appendChild(css);
  const btn = document.createElement('button'); btn.id = 'tourBtn';
  btn.innerHTML = '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M7 4.5v15l12.5-7.5z"/></svg><span>Auto tour</span>';
  const bar = document.createElement('div'); bar.id = 'tourBar'; bar.setAttribute('aria-live', 'polite');
  bar.innerHTML = '<p id="tourSize"></p><p id="tourTxt"></p><div class="row"><span id="tourNext"></span><button id="tourPause">Pause</button><button id="tourSkip">Next room</button><button id="tourEnd">End tour</button></div>';
  const mount = () => { document.body.appendChild(btn); document.body.appendChild(bar); };
  document.body ? mount() : document.addEventListener('DOMContentLoaded', mount);
  const $ = (id) => document.getElementById(id);
  const stop = (e) => e.stopPropagation();          // clicks on the bar must not teleport the visitor
  btn.onclick = (e) => { stop(e); start(); };
  bar.addEventListener('click', stop);
  bar.querySelector('#tourPause').onclick = () => setPaused(!paused);
  bar.querySelector('#tourSkip').onclick = () => skip();
  bar.querySelector('#tourEnd').onclick = () => end();

  /* ---------------- speaking: sentence by sentence (long utterances get cut off in some browsers) ---------------- */
  let voice = null, speakEnd = 0, speaking = false;
  function pickVoice() {
    const vs = (window.speechSynthesis && speechSynthesis.getVoices()) || [];
    voice = vs.find((v) => /en-IN/i.test(v.lang)) || vs.find((v) => /en-GB/i.test(v.lang)) || vs.find((v) => /^en/i.test(v.lang)) || null;
  }
  if (window.speechSynthesis) { pickVoice(); speechSynthesis.onvoiceschanged = pickVoice; }
  function speak(text) {
    $('tourTxt').textContent = text; speaking = true;
    speakEnd = performance.now() + 1500 + text.split(/\s+/).length * 420;   // also the fallback when the browser cannot speak
    if (!window.speechSynthesis) return;
    speechSynthesis.cancel();
    const parts = text.match(/[^.!?]+[.!?]*/g) || [text];
    parts.forEach((p, i) => {
      const u = new SpeechSynthesisUtterance(p.trim()); if (voice) { u.voice = voice; u.lang = voice.lang; } u.rate = .97;
      if (i === parts.length - 1) u.onend = () => { if (speaking) speakEnd = Math.min(speakEnd, performance.now() + 300); };
      u.onerror = () => {};
      speechSynthesis.speak(u);
    });
  }
  function hush() { if (speaking && window.speechSynthesis) speechSynthesis.cancel(); speaking = false; }   // never cut the guide's own (local mode) voice

  /* ---------------- the tour ---------------- */
  async function start(from) {
    await loaded;
    const n = V.nav; if (!n || !n.ready || !STOPS.length || V.guided) return;
    on = true; paused = false; said.clear(); sized.clear();
    document.body.classList.add('touring');
    const here = STOPS.findIndex((s, i) => spotOf(i) === n.spotIdx);
    go(from != null ? from : here >= 0 ? here : 0);
  }
  function end() {
    on = false; phase = 'idle'; hush(); document.body.classList.remove('touring');
  }
  function go(i) {
    k = i; phase = 'move'; warned = -1;
    const n = V.nav, sp = spotOf(i);
    if (sp < 0) return next();                                    // a stop whose viewpoint is missing: skip it
    $('tourSize').textContent = '';
    if (n.spotIdx === sp && !n.pending) arrive(); else n.go(sp);
    $('tourNext').textContent = 'Going to ' + STOPS[i].spot + '…';
  }
  function next() { if (k + 1 >= STOPS.length) finish(); else go(k + 1); }
  function finish() {
    phase = 'done'; hush(); $('tourNext').textContent = 'That was the whole house';
    bar.querySelector('#tourPause').style.display = 'none'; bar.querySelector('#tourSkip').style.display = 'none';
    setTimeout(() => { if (phase === 'done') { end(); bar.querySelector('#tourPause').style.display = bar.querySelector('#tourSkip').style.display = ''; } }, 6000);
  }
  function skip() {
    const n = V.nav; if (!on) return;
    if (n.seated) n.stand();
    hush(); said.add(k); phase = 'wait'; t0 = -1e9;                 // the wait ends on the next tick (after standing up)
  }
  function setPaused(p) {
    paused = p; bar.querySelector('#tourPause').textContent = p ? 'Resume' : 'Pause';
    if (p) { if (phase === 'speak') { hush(); said.add(k); phase = 'wait'; } }
    t0 = performance.now();
  }
  function arrive() {
    const n = V.nav; phase = 'settle'; t0 = performance.now(); anchor = { x: n.px, y: n.py };
  }
  const asking = () => !!(V.agent && V.agent.active);

  function tick() {
    if (!on) return;
    const n = V.nav; if (!n || !n.ready) return;
    const now = performance.now(), sp = spotOf(k);
    // the visitor jumped on their own (N / P, a ring, a seat badge, the voice guide): carry on from there
    if (phase !== 'move' && phase !== 'done' && !n.pending && n.fadeDir === 0 && n.spotIdx !== sp && n._tourSeen !== n.spotIdx) {
      const j = STOPS.findIndex((s, i) => spotOf(i) === n.spotIdx);
      n._tourSeen = n.spotIdx;
      if (j >= 0) { hush(); k = j; arrive(); return; }
    }
    if (phase === 'move') {
      if (n.spotIdx === sp && !n.pending && n.fadeDir === 0) { n._tourSeen = sp; arrive(); }
      else if (!n.pending && n.fadeDir === 0 && !n.seated) n.go(sp);        // a teleport that did not start (busy): ask again
      return;
    }
    if (phase === 'settle') {
      if (now - t0 < 700) return;
      // the room's size: drawn on the floor the first time in each room, and always on the card (sizes: assets/rooms.json)
      const r = V.dims && V.dims.current();
      $('tourSize').textContent = r ? `${r.name} · ${V.dims.sizeText(r)} · ${V.dims.area(r)} sq ft${r.source === 'brochure' ? '' : ' · approx.'}` : '';
      if (r && !sized.has(r.name)) { sized.add(r.name); V.dims.show({ quiet: true, ms: 12000 }); }
      if (!said.has(k) && !asking() && !paused) { said.add(k); speak(STOPS[k].say); phase = 'speak'; }
      else { $('tourTxt').textContent = STOPS[k].say; phase = 'wait'; t0 = now; }
      return;
    }
    if (phase === 'speak') {
      if (asking()) { hush(); phase = 'wait'; t0 = now; return; }       // the visitor wants to ask: stop talking at once
      if (now > speakEnd) { speaking = false; phase = 'wait'; t0 = now; anchor = { x: n.px, y: n.py }; }
      $('tourNext').textContent = STOPS[k].spot;
      return;
    }
    if (phase === 'wait') {
      const moved = anchor && Math.hypot(n.px - anchor.x, n.py - anchor.y) > .3;
      if (moved) anchor = { x: n.px, y: n.py };
      const hold = paused || asking() || n.seated || n.pending || n.fadeDir !== 0;
      if ((hold || moved) && t0 > 0) t0 = now;                           // t0 < 0: skip asked for, go regardless of walking
      const last = k + 1 >= STOPS.length, left = Math.ceil((DWELL - (now - t0)) / 1000);
      $('tourNext').textContent = paused ? 'Paused' : asking() ? 'Waiting while you ask the guide' : n.seated ? 'Stand up to carry on'
        : last ? 'Last stop' : `Next: ${STOPS[k + 1].spot} in ${Math.max(0, left)} s`;
      if (vr() && !hold && !last && left === 3 && warned !== k && V.voice && V.voice.say) { warned = k; V.voice.say('Next: ' + STOPS[k + 1].spot, false, 2600); }
      if (!hold && now - t0 >= DWELL) next();
    }
  }
  setInterval(tick, 200);

  addEventListener('keydown', (e) => {
    if (e.code !== 'KeyT' || e.repeat || /INPUT|TEXTAREA/.test((document.activeElement || {}).tagName) || V.guided) return;
    on ? end() : start();
  });
  if (qs.has('tour')) { const t = setInterval(() => { if (V.nav && V.nav.ready) { clearInterval(t); start(); } }, 300); }

  V.tour = { start, end, skip, pause: setPaused, get on() { return on; }, get phase() { return phase; }, get stop() { return STOPS[k] && STOPS[k].spot; }, get paused() { return paused; } };
})();
