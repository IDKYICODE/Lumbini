/* The voice guide: a live spoken conversation with Gemini about the villa.
   Tap the mic pill to toggle, or hold X (or remote button 3) while speaking. The guide knows the villa from
   assets/agent/villa_facts.md and assets/agent/business.md, knows which room the visitor is in, and can move them
   (go to a room, take the lift, switch day and evening). The Gemini key never reaches the browser: the relay mints a
   single-use 15-minute token (relay/server.js). If the guide cannot start, the old voice commands (voice.js) answer.
   Nothing is downloaded until the first conversation starts. */
(function () {
  const V = (window.V = window.V || {});
  const qs = new URLSearchParams(location.search);
  const local = /^(localhost|127\.0\.0\.1|192\.168\.|10\.)/.test(location.hostname);
  const RELAY = (qs.get('relay') || (local ? (location.protocol === 'https:' ? `https://${location.host}/relay` : `ws://${location.hostname}:8091`) : location.hostname.endsWith('.onrender.com') ? 'wss://vana-villa-relay.onrender.com' : `wss://${location.host}/relay`)).replace(/^ws/, 'http');
  const WS = 'wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContentConstrained?access_token=';
  const IDLE_END = 120e3;                    // end the conversation after two quiet minutes

  // ---------------- the guide's brief ----------------
  const PERSONA = `You are the voice guide inside a 3D walkthrough of a luxury villa. The visitor walks through the
house in a browser or a VR headset and talks to you out loud.
Who you are: a warm, polished sales host. Friendly and welcoming, never pushy. You love this house and help the
visitor picture living in it.
How you speak: English only. Short spoken answers, usually one to three sentences, like a person walking beside them.
No lists, no markdown, no reading out numbers with units in a robotic way. Ask a light follow-up question now and then.
What you know: only the facts below and what the visitor can see. Sizes are approximate. Never invent prices, dates,
approvals, brands or anything not written here. If you do not know, say so warmly and offer to have the sales team
follow up. Finishes shown in the walkthrough are indicative; final specifications come from the sales team.
Where the visitor is: you receive context notes like "(The visitor is now in the Kitchen, Ground floor.)". Use them for
"this room", "here", "what is this". Do not read the notes out.
Questions about this or that ("what is this floor made of", "what material is this", "what is that"): call
describe_view first, then answer from what it returns and the facts (the room's floor, walls and ceiling are listed
under Room sizes and finishes). Room size questions: give length by width and the area in square feet (and metres if
they ask), from Room sizes and finishes.
What you can do: call go_to_room to move the visitor to a room, take_lift to ride the lift to a floor, set_lighting
for day or evening. Do it when they ask ("show me the kitchen", "take me upstairs", "what does it look like at night")
and briefly say what you are doing.
Styling: call open_styling when they want to style, decorate, see colours or finishes without naming one; call style_room
when they name one. The tools open the styling window and walk them to the living room by themselves, so never ask first.
Be flexible with colours: take ANY colour, shade or mood word ("orange", "peacock", "something warmer", "like the sea"). If it is not one of the
listed options, leave option empty and pass color_hex, your best hex for what they meant: the tool applies the closest option and
returns it. Then say so plainly: "Terracotta is the closest to orange we have, so I have put that on the walls." If the result
says close is false, be honest that nothing is very near and name what you used. For a material ("dark wood", "leather") choose the closest listed
option yourself and say it is the closest. If they do not say which surface, choose the sensible one. Never refuse a colour just because its name is not listed.
Furniture: call change_furniture to swap a bed, sofa, chairs, dining set, nightstands or theatre seats, in any room. Use loose matches ("a kids
bed", "something in leather", "bean bags", "the other one"). When they ask for a change without saying which ("change the sofa", "a different model"), do not ask which one: pass option "next" so it changes at once, then name the other choice. Leave option empty only when they ask what the choices are. Say what it is now, and if it is not exactly what they asked, say it is the closest.
Report only what the tool result says happened. If they seem unsure where to go, suggest one or two rooms worth seeing.`;

  let facts = null;
  async function brief() {
    if (!facts) {
      const get = (u) => fetch(u, { cache: 'no-cache' }).then((r) => (r.ok ? r.text() : '')).catch(() => '');
      const [villa, biz] = await Promise.all([get('assets/agent/villa_facts.md'), get('assets/agent/business.md')]);
      facts = villa + '\n\n' + biz;
    }
    const rooms = (V.layout.spots || []).map((s) => s.name).join(', ');
    return `${PERSONA}\n\nRooms you can take them to: ${rooms}.\n\n${facts}`;
  }

  // ---------------- tools the guide can call ----------------
  const levels = () => (V.layout.lift ? V.layout.lift.levels : []).map((lv) => (V.layout.levels[lv] || {}).name);
  function toolDecls() {
    const rooms = (V.layout.spots || []).map((s) => s.name);
    return [{
      functionDeclarations: [
        { name: 'go_to_room', description: 'Move the visitor to a room or place in the villa.',
          parameters: { type: 'OBJECT', properties: { room: { type: 'STRING', enum: rooms } }, required: ['room'] } },
        { name: 'take_lift', description: 'Ride the lift to a floor (the visitor walks in, the doors close and open on that floor).',
          parameters: { type: 'OBJECT', properties: { floor: { type: 'STRING', enum: levels() } }, required: ['floor'] } },
        { name: 'describe_view', description: 'What the visitor is looking at right now (the object and the surface material at the centre of their view). Call it whenever they say this, that, here, or ask what something is made of.',
          parameters: { type: 'OBJECT', properties: {} } },
        { name: 'set_lighting', description: 'Show the villa in daylight or in the evening with the lights on.',
          parameters: { type: 'OBJECT', properties: { mood: { type: 'STRING', enum: ['day', 'evening'] } }, required: ['mood'] } },
        { name: 'move_door', description: 'Open or close the nearest door, or every door in the house.',
          parameters: { type: 'OBJECT', properties: { open: { type: 'BOOLEAN' }, all: { type: 'BOOLEAN' } }, required: ['open'] } },
      ].concat(V.dims ? [
        { name: 'show_room_size', description: 'Show the size of the room the visitor is standing in, drawn on the floor, and get it. Call it whenever they ask how big a room is, its dimensions, area or square feet. Say the size in feet and inches and the area in square feet; if exact is false, say it is approximate.',
          parameters: { type: 'OBJECT', properties: {} } },
      ] : []).concat(V.style ? [
        { name: 'open_styling', description: 'Open the styling window (walls, TV wall, wood, sofa fabric, floor) without changing anything. Use it whenever they ask for styling, decorating, colours or finishes in general.',
          parameters: { type: 'OBJECT', properties: { surface: { type: 'STRING', enum: Object.keys(V.style.surfaces) } } } },
        { name: 'close_window', description: 'Close the styling window or the furniture catalogue.', parameters: { type: 'OBJECT', properties: {} } },
        { name: 'style_room', description: 'Opens the styling window if needed, then changes a finish in the ' + V.style.room.name.toLowerCase() + ' (only that room can be styled for now). Options per surface: ' +
            V.style.catalogue().map((c) => c.surface + ' (' + c.label + '): ' + c.options.join(', ')).join('; ') + '. "As designed" puts a surface back; surface "all" with "As designed" resets the room.',
          parameters: { type: 'OBJECT', properties: { surface: { type: 'STRING', enum: Object.keys(V.style.surfaces).concat(['all']) }, option: { type: 'STRING', description: 'a listed option, or empty when they asked for a colour that is not listed' },
            color_hex: { type: 'STRING', description: 'for a colour that is not listed: the hex of what they asked for, like #FFA500 for orange' }, asked_for: { type: 'STRING', description: 'their own word for it, like orange' } } } },
      ] : []).concat(V.furn && V.furn.catalogue().length ? [
        { name: 'change_furniture', description: 'Opens the furniture catalogue at a piece and swaps it. Takes the visitor to that room by itself. "Current" is the original piece. Pieces (id: room, piece: options): ' +
            V.furn.catalogue().map((c) => c.key + ': ' + c.room + ', ' + c.piece + ': ' + c.options.map((o) => o.name).join(', ')).join('; ') + '. The drawing hall (also called drawing room or drawing area) and the living room are two different rooms, each with its own sofa and chairs. If they do not name a room, use the room they are in.',
          parameters: { type: 'OBJECT', properties: { room_words: { type: 'STRING', description: 'the exact words they used for the room, like "drawing area"; "here" if they named none' }, piece: { type: 'STRING', enum: V.furn.catalogue().map((c) => c.key) }, option: { type: 'STRING', description: 'one of that piece\'s options, "next" when they want it changed or different without saying to what, or empty only when they ask what the choices are' } }, required: ['room_words', 'piece'] } },
      ] : []),
    }];
  }
  // what each surface in the 3D scene is made of, in words (material names come from blender/kit.py and villa.py)
  const MAT = {
    marble: 'polished white marble floor tiles', marbleWall: 'book-matched marble cladding', bathMarble: 'marble wall slabs',
    oakFloor: 'oak wood plank flooring', bathFloor: 'granite floor tiles', granite: 'granite tiles', terraceTile: 'terrazzo tiles',
    poolTile: 'glass mosaic pool tiles', poolCoping: 'pale stone pool edge', poolWater: 'water', carpetDark: 'dark carpet', deck: 'wooden decking', paver: 'concrete paver tiles',
    liftFloor: 'granite floor tiles (lift car)', pebble: 'decorative pebbles', lawn: 'lawn grass', field: 'grass',
    paint: 'painted plaster wall, warm white', paintWarm: 'painted plaster wall, warm beige', ceiling: 'painted gypsum ceiling',
    render: 'white exterior render', stoneClad: 'stone cladding', stoneFront: 'stone cladding', plinth: 'stone plinth', plinthStone: 'stone plinth',
    jaali: 'patterned jaali screen', jaaliFlat: 'jaali screen panel', mural: 'a painted mural', acoustic: 'acoustic fabric panels', theatreSoffit: 'dark painted soffit',
    walnut: 'walnut veneer', walnutV: 'walnut veneer panelling', walnutTrim: 'walnut skirting and trims', vanityWalnut: 'walnut veneer vanity',
    flutedWalnut: 'fluted walnut panelling', fluted: 'fluted wood panelling', flutedDark: 'dark fluted wood panelling', teak: 'teak wood',
    lacquer: 'lacquered cabinetry, off white', lacquerGrey: 'grey lacquered panel', lacquerTaupe: 'taupe lacquered kitchen cabinetry',
    quartz: 'quartz stone worktop', backsplash: 'marble backsplash', hobGlass: 'induction hob glass', tvBlack: 'black glass appliance front',
    brass: 'brass', brushedBrass: 'brushed brass', bronze: 'bronze metal', bronzeGlass: 'bronze-tinted glass', greyGlass: 'grey glass shelves',
    chrome: 'polished chrome', brushedSteel: 'brushed stainless steel', steelDark: 'dark steel', gunmetal: 'gunmetal finish', blackMetal: 'black powder-coated metal',
    alu: 'aluminium window frame', liftFrame: 'dark steel lift frame', liftCeil: 'lift ceiling', glass: 'clear glass', mirror: 'mirror',
    linenWhite: 'white linen', quiltGrey: 'grey quilted fabric', boucle: 'boucle upholstery', boucleWhite: 'white boucle upholstery',
    sofaCamel: 'camel velvet upholstery', sageVelvet: 'sage velvet upholstery', tealVelvet: 'teal velvet upholstery', taupe: 'taupe fabric',
    headLeather: 'leather headboard', reclinerLeather: 'leather recliner upholstery', outdoorFab: 'outdoor fabric', rattan: 'rattan weave',
    drape: 'linen curtains', rugCloud: 'wool rug', rugLiving: 'wool rug', rugLounge: 'wool rug', ceramic: 'glazed ceramic',
    ceramicGloss: 'glossy ceramic', ceramicMatte: 'matte ceramic', terryWhite: 'cotton towels', terrySand: 'cotton towels', water: 'water',
  };
  const say = (name) => MAT[name] || (name || '').replace(/_\d+$/, '').replace(/_/g, ' ').replace(/([a-z])([A-Z])/g, '$1 $2').toLowerCase();
  let ITEMS = null;
  async function describeView() {
    const n = V.nav, sceneEl = n && n.el.sceneEl; if (!sceneEl || !V.root) return { ok: false };
    if (!ITEMS) ITEMS = await fetch('assets/agent/items.json').then((r) => r.json()).catch(() => []);
    const T = AFRAME.THREE, cam = sceneEl.camera, rc = new T.Raycaster(); rc.setFromCamera(new T.Vector2(0, 0), cam); rc.far = 25;
    const hit = rc.intersectObject(V.root, true).find((h) => h.object.visible && h.face && !h.object.userData.noProbe
      && ![].concat(h.object.material)[0].transparent);
    if (!hit) return { ok: true, looking_at: 'nothing close, open view' };
    const mats = [].concat(hit.object.material), mat = mats[hit.face.materialIndex] || mats[0];
    const p = hit.point, px = p.x, py = -p.z, pz = p.y;        // plan coordinates
    let item = null, best = 1e9;
    for (const [nm, x0, y0, z0, x1, y1, z1] of ITEMS || []) {
      if (px < x0 - .04 || px > x1 + .04 || py < y0 - .04 || py > y1 + .04 || pz < z0 - .04 || pz > z1 + .04) continue;
      const vol = (x1 - x0) * (y1 - y0) * (z1 - z0); if (vol < best) { best = vol; item = nm; }
    }
    const kind = Math.abs(hit.face.normal.y) > .7 ? (hit.face.normal.y > 0 ? 'a floor or top surface' : 'a ceiling or underside') : 'a wall or vertical surface';
    const styled = V.style && mat && V.style.describe(mat.name, hit.point);
    return { ok: true, object: item || 'part of the room', surface_material: styled ? styled + ' (chosen finish)' : say(mat && mat.name), surface_kind: kind, distance_m: +hit.distance.toFixed(1),
             room: (document.getElementById('wroom') || {}).textContent || '' };
  }

  // everyday words for each place, most specific first (the spot names are in layout.json)
  const PLACES = [
    [/master balcony|bedroom balcony|\bbalcony\b/, 'Master balcony'], [/master|main bedroom|primary bedroom/, 'Master bedroom'],
    [/guest/, 'Guest bedroom'], [/bedroom (2|two)|second bedroom|front bedroom/, 'Bedroom 2'], [/bedroom (3|three)|third bedroom/, 'Bedroom 3'],
    [/pool|swim/, 'Plunge pool'], [/terrace|roof|pergola|rooftop/, 'Terrace'], [/theat|cinema|movie|screen/, 'Home theatre'],
    [/pooja|puja|pray|temple|mandir|prayer/, 'Pooja room'], [/family lounge|lounge|family room|upstairs living/, 'Family lounge'],
    [/upper lobby|top floor lobby|lift lobby/, 'Upper lobby'], [/drawing|sitting room|formal|drawing hall/, 'Drawing hall'],
    [/entrance|entry|front door|main door|foyer|way in/, 'Entrance'], [/gate|outside|front garden|front yard|driveway|street|\broad\b|\bcar\b/, 'Arrival'],
    [/deck|back garden|backyard|lawn|garden/, 'Deck'], [/kitchen|cook/, 'Kitchen'], [/dining|dinner|\beat\b/, 'Dining'],
    [/living|\bhall\b|\btv\b/, 'Living'], [/stair/, 'Staircase'],
  ];
  // nav.go ignores a request while a move or lift ride is still running, so wait for it (up to 30 s)
  function goWhenFree(i) {
    const n = V.nav, t0 = performance.now();
    (function tryGo() { if (!n.pending) n.go(i); else if (performance.now() - t0 < 30e3) setTimeout(tryGo, 300); })();
  }
  function matchRoom(text) {
    const t = text.toLowerCase(), spots = V.layout.spots || [];
    let i = spots.findIndex((s) => s.name.toLowerCase() === t.trim());
    if (i < 0) i = spots.findIndex((s) => t.includes(s.name.toLowerCase()));
    if (i < 0) { const p = PLACES.find(([re]) => re.test(t)); if (p) i = spots.findIndex((s) => s.name === p[1]); }
    return i;
  }

  const pause = (ms) => new Promise((r) => setTimeout(r, ms)), roomNow = () => (document.getElementById('wroom') || {}).textContent || '';
  async function arrive(room, there) {                       // take them to the room first when they are somewhere else, and wait until the view is back
    const n = V.nav, i = V.layout.spots.findIndex((s) => s.name === room); if (there()) return true; if (i < 0) return false;
    goWhenFree(i); for (let t = 0; t < 60; t++) { await pause(200); if (there() && !n.pending && n.fadeDir === 0) return true; } return false;
  }
  // the room they said decides which sofa, chairs or bed it is, not the model's guess; no room said = the one they are standing in
  function pieceIn(key, words) {
    const all = V.furn.catalogue(), c = all.find((x) => x.key === key), w = String(words || '').toLowerCase(), i = w ? matchRoom(w) : -1; if (!c) return null;
    const there = (room) => all.find((x) => x.room === room && x.piece === c.piece);
    return (/draw|\bhall\b|dining/.test(w) && !/living/.test(w) && there('Drawing hall'))                  // "drawing" is often heard as "dining", which has no sofa
      || (i >= 0 ? there(V.layout.spots[i].name) : !w || /\b(here|this|current)\b/.test(w) ? there(roomNow()) : null) || c;
  }
  async function runTool(name, args) {
    if (name === 'describe_view') return describeView();
    const n = V.nav; if (!n) return { ok: false, error: 'not ready' };
    if (name === 'go_to_room') {
      const i = matchRoom(String(args.room || ''));
      if (i < 0) return { ok: false, error: 'no such room' };
      goWhenFree(i); return { ok: true, now_in: V.layout.spots[i].name };
    }
    if (name === 'take_lift') {
      const lv = V.layout.levels.findIndex((l) => l.name.toLowerCase() === String(args.floor || '').toLowerCase());
      if (lv < 0 || !V.layout.lift.levels.includes(lv)) return { ok: false, error: 'the lift does not go there' };
      if (n.levelOf(n.z) === lv) return { ok: true, note: 'already on that floor' };
      if (n.startLift) n.startLift(lv); else { n.pending = { t: 'lift', to: lv }; n.fadeDir = 1; }
      return { ok: true, riding_to: V.layout.levels[lv].name };
    }
    if (name === 'show_room_size' && V.dims) {
      const d = V.dims.show(); return d ? { ok: true, ...d } : { ok: false, error: 'the visitor is not inside a room (corridor, stairs or outside)' };
    }
    if (name === 'close_window') { if (V.style) V.style.closeAll(); if (V.furn) V.furn.close(); return { ok: true }; }
    if (name === 'change_furniture' && V.furn) {
      const c = pieceIn(args.piece, args.room_words), want = String(args.option || '').toLowerCase().trim(); if (!c) return { ok: false, error: 'that piece cannot be changed' };
      if (!(await arrive(c.room, () => roomNow() === c.room))) return { ok: false, error: 'could not get to that room, try again' };
      V.furn.reveal(c.key); const names = c.options.map((o) => o.name);
      if (!want) return { ok: true, catalogue: 'open', room: c.room, piece: c.piece, now: c.now, options: names };
      const i = c.options.findIndex((o) => o.name === c.now), words = want.split(/\W+/).filter((w) => w.length > 2);
      const o = /^(next|another|other|different)/.test(want) ? c.options[(i + 1) % c.options.length] : /^(original|as designed|default|first)/.test(want) ? c.options.find((x) => x.k === 0)
        : c.options.find((x) => x.name.toLowerCase() === want) || c.options.find((x) => words.some((w) => x.name.toLowerCase().includes(w)));
      if (!o) return { ok: false, catalogue: 'open', error: 'no such option', options: names };
      await pause(500); const done = await V.furn.change(c.key, o.k);
      return done ? { ok: true, room: c.room, piece: c.piece, now: o.name, other_options: names.filter((x) => x !== o.name) } : { ok: false, error: 'that piece could not load' };
    }
    if ((name === 'style_room' || name === 'open_styling') && V.style) {
      if (!V.style.available()) return { ok: false, error: 'No finishes are set up for this visitor: styling opens from the design link their designer sends. Furniture can still be changed.' };
      const S = V.style.surfaces, want = String(args.option || '').toLowerCase().trim(), key = S[args.surface] ? args.surface : (V.style.openKey || 'walls');
      if (!(await arrive(V.style.room.spot, V.style.inRoom))) return { ok: false, error: 'could not get to the living room, try again' };
      const win = V.style.dashboard(args.surface === 'all' || (name === 'open_styling' && !args.surface) ? undefined : key);
      if (name === 'open_styling') return { ok: !!win, window: win, options: V.style.catalogue() };
      if (win === 'opened') await pause(600);                // they see the window first, then the change
      if (args.surface === 'all') { Object.keys(S).forEach((k) => V.style.apply(k, 'original')); return { ok: true, now: 'as designed' }; }
      const s = S[key], o = want && (s.options.find((x) => x.name.toLowerCase() === want) || s.options.find((x) => x.name.toLowerCase().includes(want) || want.includes(x.name.toLowerCase())));
      const near = o ? null : await V.style.closest(s.key, args.color_hex);
      if (!o && !near) return { ok: false, error: 'no such option: pass color_hex for a colour, or pick the closest of these', options: s.options.map((x) => x.name) };
      V.style.apply(s.key, (o || near).id); V.style.dashboard(s.key);
      return o ? { ok: true, window: 'open', surface: s.label, now: o.name } : { ok: true, window: 'open', surface: s.label, now: near.name, closest_to: args.asked_for || args.color_hex, close: near.gap < .14 };
    }
    if (name === 'move_door') { const d = V.doors.command(!!args.open, !!args.all); return d ? { ok: true, door: d } : { ok: false, error: 'no door here' }; }
    if (name === 'set_lighting') {
      const want = args.mood === 'evening' ? 'night' : 'day';
      if (V.mood !== want) n.toggleMood();
      return { ok: true, lighting: args.mood };
    }
    return { ok: false, error: 'unknown tool' };
  }

  // ---------------- audio: microphone in (16 kHz PCM), voice out (24 kHz PCM) ----------------
  const CAPTURE = `class Cap extends AudioWorkletProcessor {
    constructor() { super(); this.ratio = sampleRate / 16000; this.acc = 0; this.buf = []; }
    process(inputs) {
      const ch = inputs[0] && inputs[0][0]; if (!ch) return true;
      for (let i = 0; i < ch.length; i++) { this.acc += 1; if (this.acc >= this.ratio) { this.acc -= this.ratio; this.buf.push(ch[i]); } }
      if (this.buf.length >= 640) {                              // 40 ms at 16 kHz
        const out = new Int16Array(this.buf.length);
        for (let i = 0; i < out.length; i++) { const s = Math.max(-1, Math.min(1, this.buf[i])); out[i] = s * 0x7fff; }
        this.port.postMessage(out.buffer, [out.buffer]); this.buf = [];
      }
      return true;
    }
  }
  registerProcessor('cap', Cap);`;
  const b64 = (buf) => { const u = new Uint8Array(buf); let s = ''; for (let i = 0; i < u.length; i += 0x8000) s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000)); return btoa(s); };

  let ac = null, mic = null, node = null, src = null, playAt = 0, playing = [];
  async function startAudio() {
    ac = ac || new (window.AudioContext || window.webkitAudioContext)();
    if (ac.state === 'suspended') await ac.resume();
    mic = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    if (!node) {
      await ac.audioWorklet.addModule(URL.createObjectURL(new Blob([CAPTURE], { type: 'application/javascript' })));
      node = new AudioWorkletNode(ac, 'cap');
    }
    node.port.onmessage = (e) => { if (ws && ws.readyState === 1 && ready && micOpen) send({ realtimeInput: { audio: { data: b64(e.data), mimeType: 'audio/pcm;rate=16000' } } }); };
    src = ac.createMediaStreamSource(mic); src.connect(node);
  }
  function stopAudio() {
    try { src && src.disconnect(); } catch (_) {}
    if (mic) mic.getTracks().forEach((t) => t.stop());
    src = null; mic = null; flush();
  }
  function play(b) {
    const bin = atob(b), n = bin.length >> 1, pcm = new Float32Array(n);
    for (let i = 0; i < n; i++) { let v = bin.charCodeAt(2 * i) | (bin.charCodeAt(2 * i + 1) << 8); if (v > 32767) v -= 65536; pcm[i] = v / 32768; }
    const buf = ac.createBuffer(1, n, 24000); buf.copyToChannel(pcm, 0);
    const s = ac.createBufferSource(); s.buffer = buf; s.connect(ac.destination);
    playAt = Math.max(playAt, ac.currentTime + .04); s.start(playAt); playAt += buf.duration;
    playing.push(s); s.onended = () => { playing = playing.filter((x) => x !== s); };
  }
  function flush() { playing.forEach((s) => { try { s.stop(); } catch (_) {} }); playing = []; playAt = 0; }

  // ---------------- captions (page) and the pill in the headset ----------------
  let cap = null, capUser = '', capGuide = '', capHide = 0;
  function caption() {
    if (!cap) {
      cap = document.createElement('div'); cap.id = 'agentCap';
      cap.innerHTML = '<span class="who"></span><span class="txt"></span>';
      document.body.appendChild(cap);
    }
    const guide = !!capGuide, txt = guide ? capGuide : capUser;
    cap.querySelector('.who').textContent = guide ? 'Guide' : (capUser ? 'You' : '');
    cap.querySelector('.txt').textContent = txt;
    cap.classList.toggle('on', !!txt);
    if (V.voice && document.body.classList.contains('vr') && txt) V.voice.say(txt.length > 60 ? '…' + txt.slice(-58) : txt, !guide, 4000);
    capHide = performance.now() + 6000;
  }
  setInterval(() => { if (cap && performance.now() > capHide && !active) cap.classList.remove('on'); }, 1000);

  // ---------------- the session ----------------
  let ws = null, localMode = false, ready = false, active = false, ptt = false, holding = false, micOpen = true, lastActivity = 0, idleTimer = null, lastToggle = 0;
  const send = (m) => { if (ws && ws.readyState === 1) ws.send(JSON.stringify(m)); };
  const where = () => {
    const n = V.nav; if (!n) return '';
    const lv = n.levelOf(n.z), name = (document.getElementById('wroom') || {}).textContent || n.nearestSpotName();
    return `(The visitor is now in the ${name}, ${(V.layout.levels[lv] || {}).name}.)`;
  };
  function setState(s, text) {
    document.body.classList.toggle('agent-on', s !== 'off');
    document.body.classList.toggle('agent-talking', s === 'talking');
    document.body.classList.toggle('agent-listening', s !== 'off' && ptt && holding);
    const t = document.querySelector('#mic span');
    if (t) t.textContent = s === 'off' ? 'Ask the guide' : s === 'connecting' ? 'Connecting…' : (ptt && holding) ? 'Listening…' : (ptt ? 'Hold X to talk' : 'Talking · tap to end');
    if (text && V.voice) V.voice.say(text, false, 2600);
  }

  // ---------------- local mode: browser speech in and out, the relay forwards to Ollama (relay GUIDE_LLM=ollama) ----------------
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let rec = null, chat = [], speaking = false, busy = false, srErr = '';
  const ollamaTools = () => toolDecls()[0].functionDeclarations.map((d) => ({ type: 'function', function: {
    name: d.name, description: d.description,
    parameters: JSON.parse(JSON.stringify(d.parameters).replace(/"(OBJECT|STRING)"/g, (_, t) => `"${t.toLowerCase()}"`)) } }));
  // Chrome quirks: cancel() right before speak() can drop the new utterance, an utterance that is garbage-collected
  // never fires onend, and network voices stop after ~15 s. So: keep a reference, prefer local voices, and a timeout.
  let utter = null;
  function speak(text) {
    return new Promise((done) => {
      const u = (utter = new SpeechSynthesisUtterance(text.replace(/[*_#`]/g, '')));
      const vs = speechSynthesis.getVoices().filter((v) => /^en/i.test(v.lang));
      const pick = (list) => list.find((v) => /natural/i.test(v.name) && /female|aria|jenny|neerja|ava|emma/i.test(v.name))
        || list.find((v) => /en-IN/i.test(v.lang)) || list.find((v) => /zira|samantha|female/i.test(v.name)) || list[0];
      u.voice = pick(vs.filter((v) => v.localService)) || pick(vs) || null;
      u.rate = 1.02; speaking = true;
      let fin = false;
      const finish = () => { if (fin) return; fin = true; clearTimeout(guard); speaking = false; utter = null; done(); };
      const guard = setTimeout(() => { speechSynthesis.cancel(); finish(); }, 4000 + text.length * 90);
      u.onend = u.onerror = finish;
      if (speechSynthesis.speaking || speechSynthesis.pending) speechSynthesis.cancel();
      setTimeout(() => speechSynthesis.speak(u), 50);
    });
  }
  async function localTurn(userText, noTools) {
    busy = true; lastActivity = performance.now();
    chat.push({ role: 'user', content: userText });
    try {
      for (let round = 0; round < 4; round++) {             // a reply may need a tool call or two first
        const r = await fetch(RELAY + '/chat', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ messages: chat, tools: noTools ? undefined : ollamaTools() }) });
        if (!r.ok) throw new Error('chat ' + r.status);
        const msg = (await r.json()).message || {};
        chat.push(msg);
        if (msg.tool_calls && msg.tool_calls.length) {
          for (const tc of msg.tool_calls) {
            const f = tc.function || {}, args = typeof f.arguments === 'string' ? JSON.parse(f.arguments || '{}') : (f.arguments || {});
            chat.push({ role: 'tool', tool_name: f.name, content: JSON.stringify(await runTool(f.name, args)) });
          }
          continue;
        }
        if (!active) return;
        capGuide = (msg.content || '').trim(); caption();
        if (capGuide) await speak(capGuide);
        capGuide = ''; capUser = '';
        return;
      }
    } catch (e) { console.warn('[agent] local:', e.message); capGuide = 'Sorry, I lost my train of thought. Could you say that again?'; caption(); await speak(capGuide); capGuide = ''; }
    finally { busy = false; lastActivity = performance.now(); if (chat.length > 30) chat = [chat[0], ...chat.slice(-20)]; listen(); }
  }
  // a small local model rarely calls describe_view on its own, so look for it and hand over what is in view
  async function localAsk(said) {
    busy = true;                                          // stop listening while thinking
    let note = where();
    // "take me to / show me / go to …": move them here, the small model only says a line about it
    if (/\b(take|bring|show|go|move|walk|lead|head|get|let'?s|where('?s| is| can)|visit|see)\b/i.test(said)) {
      const i = matchRoom(said);
      if (i >= 0 && V.nav) {
        const name = V.layout.spots[i].name, lv = (V.layout.levels[V.layout.spots[i].lv] || {}).name || '';
        goWhenFree(i);
        return localTurn(`(You have just moved the visitor to the ${name}, ${lv}. Do not call any tool. Welcome them there in one or two sentences with one highlight of the ${name} from the facts.) ${said}`, true);
      }
    }
    if (/\b(this|that|these|those|here|made of|material|finish|floor|wall|ceiling)\b/i.test(said)) {
      const v = await describeView();
      if (v.ok && v.surface_material) note += ` (At the centre of their view: ${v.object}, ${v.surface_kind}, made of ${v.surface_material}. Answer "this/that" questions from this.)`;
    }
    return localTurn(note + ' ' + said);
  }
  function listen() {
    if (!active || busy || speaking || (ptt && !holding)) return;
    try { rec.start(); } catch (_) { /* already listening */ }
  }
  async function startLocal() {
    if (!SR) throw new Error('this browser has no speech recognition');
    chat = [{ role: 'system', content: await brief() }];
    rec = new SR(); rec.lang = 'en-IN'; rec.interimResults = true; rec.continuous = false;
    rec.onresult = (e) => {
      const r = e.results[e.results.length - 1], said = r[0].transcript.trim();
      capUser = said; capGuide = ''; caption(); lastActivity = performance.now();
      if (r.isFinal && said) { try { rec.stop(); } catch (_) {} localAsk(said); }
    };
    rec.onend = () => { if (!ptt || holding) setTimeout(listen, 250); };             // keep listening between turns unless push-to-talk
    rec.onerror = (e) => {
      srErr = e.error; console.warn('[agent] speech recognition:', e.error);
      if (e.error === 'not-allowed' || e.error === 'service-not-allowed') end('Microphone blocked: allow it in the address bar');
      else if (e.error === 'network' || e.error === 'audio-capture') end(e.error === 'network' ? 'This browser cannot recognise speech: use Chrome or Edge' : 'No microphone found');
    };
    rec.onstart = () => { srErr = ''; capUser = 'Listening…'; caption(); };
    ready = true; setState('talking');
    idleTimer = setInterval(() => { if (performance.now() - lastActivity > IDLE_END && !speaking && !busy) end('Guide ended · tap to talk again'); }, 5000);
    lastActivity = performance.now();
    if (!ptt || holding) listen();
  }

  async function start() {
    if (active) return;
    active = true; setState('connecting');
    try {
      const r = await fetch(RELAY + '/gemini-token', { cache: 'no-store' });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).error || ('token ' + r.status));
      const tok = await r.json();
      if (tok.local) { localMode = true; return await startLocal(); }
      await startAudio();                                   // asks for the mic and unlocks audio (still within the tap's grace period)
      const { token, model } = tok;
      const system = await brief();
      ws = new WebSocket(WS + encodeURIComponent(token));
      ws.onopen = () => send({
        setup: {
          model: 'models/' + model,
          generationConfig: { responseModalities: ['AUDIO'], speechConfig: { voiceConfig: { prebuiltVoiceConfig: { voiceName: 'Aoede' } } } },
          systemInstruction: { parts: [{ text: system }] },
          tools: toolDecls(),
          inputAudioTranscription: {}, outputAudioTranscription: {},
          realtimeInputConfig: { automaticActivityDetection: { silenceDurationMs: 700, prefixPaddingMs: 300 } },
        },
      });
      ws.onmessage = async (ev) => {
        const raw = typeof ev.data === 'string' ? ev.data : await ev.data.text();
        let m; try { m = JSON.parse(raw); } catch { return; }
        if (m.setupComplete) {
          ready = true;
          if (ptt && !holding) micOpen = false;
          const ctx = where();
          if (ctx) send({ clientContent: { turns: [{ role: 'user', parts: [{ text: ctx }] }], turnComplete: false } });
          setState('talking');
          return;
        }
        if (m.toolCall) {
          const functionResponses = await Promise.all((m.toolCall.functionCalls || []).map(async (fc) => ({ id: fc.id, name: fc.name, response: await runTool(fc.name, fc.args || {}) })));
          send({ toolResponse: { functionResponses } });
          return;
        }
        const sc = m.serverContent; if (!sc) return;
        lastActivity = performance.now();
        if (sc.interrupted) { flush(); capGuide = ''; }
        for (const p of (sc.modelTurn && sc.modelTurn.parts) || []) if (p.inlineData && p.inlineData.data) play(p.inlineData.data);
        if (sc.inputTranscription && sc.inputTranscription.text) { if (capGuide) { capGuide = ''; capUser = ''; } capUser += sc.inputTranscription.text; caption(); }
        if (sc.outputTranscription && sc.outputTranscription.text) { capGuide += sc.outputTranscription.text; caption(); }
        if (sc.turnComplete) { capUser = ''; setTimeout(() => { capGuide = ''; }, 2500); }
      };
      ws.onclose = (e) => { if (active) end(e.code === 1000 ? '' : 'The guide disconnected'); };
      ws.onerror = () => {};
      lastActivity = performance.now();
      idleTimer = setInterval(() => { if (performance.now() - lastActivity > IDLE_END && !playing.length) end('Guide ended · tap to talk again'); }, 5000);
    } catch (e) {
      console.warn('[agent] could not start:', e.message || e);
      const shouldStart = !ptt || holding;
      end('');
      V.agent.ok = false;                                   // fall back to the old commands for this visit
      if (shouldStart && V.voice && V.voice._fallbackStart) V.voice._fallbackStart();
    }
  }
  function end(msg) {
    active = false; ready = false; ptt = false; holding = false; micOpen = true;
    clearInterval(idleTimer); idleTimer = null;
    try { ws && ws.close(1000); } catch (_) {}
    if (rec) { rec.onend = null; try { rec.abort(); } catch (_) {} rec = null; }
    if (window.speechSynthesis) speechSynthesis.cancel();
    ws = null; stopAudio(); capUser = capGuide = ''; speaking = busy = false;
    setState('off', msg);
  }
  function toggle() {
    const now = performance.now(); if (now - lastToggle < 600) return;     // a held key repeats: one press, one toggle
    lastToggle = now;
    if (active) end('');
    else { ptt = false; holding = false; micOpen = true; start(); }
  }
  function holdStart() {
    if (!V.agent.ok) { if (V.voice && V.voice._fallbackStart) V.voice._fallbackStart(); return; }
    if (holding) return;
    ptt = true; holding = true; micOpen = true; lastActivity = performance.now();
    if (document.body.classList.contains('vr') && V.voice) V.voice.say('Listening…', true);
    if (!active) { start(); return; }
    flush();
    if (window.speechSynthesis) speechSynthesis.cancel();
    speaking = false; capGuide = '';
    if (localMode) listen();
    setState(ready ? 'talking' : 'connecting');
  }
  function holdStop() {
    if (!V.agent.ok) { if (V.voice) V.voice.stop(); return; }
    if (!holding) return;
    holding = false; micOpen = false; lastActivity = performance.now();
    if (document.body.classList.contains('vr') && V.voice && !capUser && !capGuide) V.voice.say('', false, 0);
    if (ready) {
      if (localMode && rec) { try { rec.stop(); } catch (_) {} }
      else if (ws && ws.readyState === 1) send({ realtimeInput: { audioStreamEnd: true } });
    }
    setState(!active ? 'off' : ready ? 'talking' : 'connecting');
  }
  // tell the guide whenever the visitor arrives somewhere new
  function hookNav() {
    const n = V.nav; if (!n || n._agentHooked) return; n._agentHooked = true;
    const ann = n.announce.bind(n);
    n.announce = (room, floor) => { ann(room, floor); if (ready && room) send({ clientContent: { turns: [{ role: 'user', parts: [{ text: `(The visitor is now in the ${room}, ${floor || ''}.)` }] }], turnComplete: false } }); };
  }
  const t = setInterval(() => { if (V.nav && V.nav.announce) { hookNav(); clearInterval(t); } }, 500);

  V.agent = { ok: !!(window.WebSocket && window.AudioWorkletNode && navigator.mediaDevices), get local() { return localMode; },
    ask: async (t) => { if (!chat.length) chat = [{ role: 'system', content: await brief() }]; active = true; await localAsk(t); return chat.slice(-6); },
    toggle, start, end, tool: runTool, look: describeView, match: matchRoom, get srErr() { return srErr; }, get active() { return active; } };

  // the mic pill, V and remote button 3 now start and end a conversation; the old commands stay as the fallback
  if (V.voice) {
    const sr = { start: V.voice.start, stop: V.voice.stop };
    V.voice._fallbackStart = sr.start;
    V.voice.supported = V.voice.supported || V.agent.ok;
    V.voice.start = () => (V.agent.ok ? toggle() : sr.start());
    V.voice.stop = () => { if (!V.agent.ok) sr.stop(); };
    V.voice.holdStart = () => holdStart();
    V.voice.holdStop = () => holdStop();
    const lbl = () => { const t = document.querySelector('#mic span'); if (t && V.agent.ok && !active) t.textContent = 'Ask the guide'; };
    document.readyState === 'loading' ? document.addEventListener('DOMContentLoaded', lbl) : lbl();
  }
})();
