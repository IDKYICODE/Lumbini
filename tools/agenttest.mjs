// What the voice guide can do: swap furniture, style by any colour (closest finish), open the right window first, walk to the room.
// node tools/agenttest.mjs   (dev server on 8090; PW=<dir with playwright-core>). Calls the guide's tools directly; the sample
// presentation is served by the test. LIVE=<wav file> speaks to the real guide instead (relay on 8091, uses one conversation).
import { createRequire } from 'module'; import { readFileSync } from 'fs'; import { fileURLToPath } from 'url';
const { chromium } = createRequire((process.env.PW || '.') + '/package.json')('playwright-core');
const root = fileURLToPath(new URL('..', import.meta.url)), LIVE = process.env.LIVE, cat = JSON.parse(readFileSync(root + 'relay/catalog.seed.json', 'utf8')), surfaces = {};
cat.surfaces.forEach((s) => (surfaces[s.key] = { label: s.label, original: true, first: 'original', items: cat.items.filter((i) => i.surfaces.includes(s.key)) }));
const SET = { code: 'TEST-AGENT', client: 'Guide test', surfaces, picks: {} };
const b = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', '--autoplay-policy=no-user-gesture-required'].concat(LIVE ? ['--use-file-for-fake-audio-capture=' + LIVE + '%noloop'] : []) });
const ctx = await b.newContext({ viewport: { width: 1100, height: 700 }, serviceWorkers: 'block' });
await ctx.route(/:8091\/api\//, (r) => r.fulfill({ contentType: 'application/json', headers: { 'access-control-allow-origin': '*' }, body: JSON.stringify(r.request().method() === 'GET' ? SET : { ok: true }) }));
const open = async (q) => { const p = await ctx.newPage(); p.on('pageerror', (e) => { bad++; console.log('FAIL page error', e.message); }); await p.goto('http://127.0.0.1:8090/?q=low&noprobes&spot=' + q); await p.waitForFunction(() => document.body.classList.contains('ready') && V.furn.spots.length, null, { timeout: 180000 }); await p.waitForTimeout(1500); return p; };
let bad = 0; const ok = (n, c, i = '') => { if (!c) bad++; console.log(c ? 'PASS' : 'FAIL', n, typeof i === 'string' ? i : JSON.stringify(i)); };
let p = await open('Kitchen&design=' + SET.code);
const tool = (n, a) => p.evaluate(([n, a]) => V.agent.tool(n, a), [n, a || {}]), state = () => p.evaluate(() => ({ room: document.getElementById('wroom').textContent, styling: document.body.classList.contains('styling'), strip: (document.getElementById('furnStrip') || { classList: { contains: () => false } }).classList.contains('on'), vr: !!V.nav.modal, walls: V.style.state.walls, sofa: V.furn.current('living_sofa') }));
if (LIVE) {
  if (process.env.AT) await p.evaluate(([x, y]) => { const n = V.nav; n.setPos(x, y, n.LZ[1], 0); n.tx = x; n.ty = y; n.tz = n.LZ[1]; }, process.env.AT.split(',').map(Number)), await p.waitForTimeout(1500);      // AT=13.6,4.2: already standing there
  p.on('websocket', (w) => /google/.test(w.url()) && w.on('framereceived', (f) => { const t = String(f.payload); if (/toolCall"/.test(t)) console.log('  guide calls', JSON.stringify(JSON.parse(t).toolCall.functionCalls.map((c) => [c.name, c.args]))); }));
  await p.evaluate(() => { window.SAID = []; V.agent.start(); setInterval(() => { const t = (document.querySelector('#agentCap .who') || {}).textContent + ': ' + (document.querySelector('#agentCap .txt') || {}).textContent, l = SAID.length - 1; if (t.length < 12) return; if (l >= 0 && t.startsWith(SAID[l].slice(0, 14))) SAID[l] = t; else if (SAID[l] !== t) SAID.push(t); }, 150); });
  await p.waitForTimeout(+process.env.SECS * 1000 || 60000); console.log((await p.evaluate(() => SAID)).join('\n')); console.log(JSON.stringify(await state()), JSON.stringify(await p.evaluate(() => [V.style.state, V.furn.picks()])));
  await p.evaluate(() => V.agent.end('')); await b.close(); process.exit(0);
}
let r = await tool('open_styling'), s = await state();
ok('"I want to style": goes to the living room, opens the window, changes nothing', r.ok && s.room === 'Living' && s.styling && s.walls === 'original', s);
r = await tool('open_styling'); ok('asked again: it knows the window is open', r.window === 'already open', r.window);
await tool('close_window'); ok('close the window', !(await state()).styling);
r = await tool('style_room', { surface: 'walls', color_hex: '#FFA500', asked_for: 'orange' }); s = await state();
ok('orange walls = Terracotta, window opens first', s.walls === 'terracotta' && s.styling && r.now === 'Terracotta paint' && r.closest_to === 'orange' && r.close, r);
for (const [word, hex, want] of [['red', '#E02020', /Terracotta/], ['burnt sienna', '#E97451', /Terracotta/], ['green', '#2E8B57', /Sage|Olive/], ['mint', '#98D8B0', /Sage/], ['sky blue', '#87CEEB', /Dusty blue/], ['royal blue', '#2C4FA3', /navy|blue/i], ['pink', '#F4A6B8', /Blush/], ['black', '#000000', /Charcoal/], ['white', '#FFFFFF', /Ivory/], ['grey', '#808080', /Charcoal|Greige/], ['beige', '#E8D8B8', /Ivory|Sand/], ['cream', '#FFF6DC', /Ivory/]]) { r = await tool('style_room', { surface: 'walls', color_hex: hex, asked_for: word }); ok(word + ' walls', want.test(r.now || ''), r.now); }
for (const [surface, word, hex, want] of [['sofa', 'orange', '#FFA500', /Rust|Mustard|Tan/], ['sofa', 'yellow', '#FFD400', /Mustard/], ['sofa', 'blue', '#2040C0', /Navy/], ['sofa', 'green', '#308040', /Sage/], ['floor', 'dark grey', '#404040', /Granite/], ['wood', 'very dark brown', '#3A2416', /walnut/i], ['wood', 'pale', '#EADCC0', /Teak|Washed|Natural/]]) { r = await tool('style_room', { surface, color_hex: hex, asked_for: word }); ok(word + ' ' + surface, want.test(r.now || ''), r.now || r); }
r = await tool('style_room', { surface: 'walls', option: 'sage' }); ok('a finish by name is not called "closest"', r.now === 'Sage paint' && !r.closest_to, r.now);
r = await tool('style_room', { surface: 'all', option: 'As designed' }); ok('everything back as designed', (await state()).walls === 'original');
r = await tool('change_furniture', { piece: 'living_sofa', option: 'leather' }); s = await state(); ok('leather sofa: catalogue replaces the styling window, sofa swapped', s.sofa === 1 && s.strip && !s.styling && /Leather/.test(r.now), r);
r = await tool('change_furniture', { piece: 'living_sofa', option: 'next' }); ok('"another one"', (await state()).sofa === 2, r.now);
r = await tool('change_furniture', { piece: 'bed2_bed', option: 'kids bed' }); s = await state(); ok('kids bed: walks to Bedroom 2 and swaps it', r.ok && s.room === 'Bedroom 2' && (await p.evaluate(() => V.furn.current('bed2_bed'))) === 1, r);
r = await tool('change_furniture', { piece: 'theatre' }); s = await state(); ok('"what theatre seats do you have": shows them, changes nothing', r.options.length === 3 && s.room === 'Home theatre' && (await p.evaluate(() => V.furn.current('theatre'))) === 0, r.options);
r = await tool('change_furniture', { piece: 'theatre', option: 'a jacuzzi' }); ok('something we do not have: says so', !r.ok && r.options.length === 3, r.error);
// the room they said (or stand in) decides which sofa it is, even when the model picks the living room one
const reset = () => p.evaluate(async () => { for (const k of ['living_sofa', 'hall_sofa', 'lounge_sofa']) await V.furn.pick(k, 0); });
for (const [words, room] of [['drawing area', 'Drawing hall'], ['drawing room', 'Drawing hall'], ['dining area', 'Drawing hall'], ['the hall', 'Drawing hall'], ['living room', 'Living'], ['family lounge', 'Family lounge']]) {
  await reset(); r = await tool('change_furniture', { room_words: words, piece: 'living_sofa', option: 'next' }); s = await state(); ok('sofa in the ' + words, r.room === room && s.room === room && (s.sofa === 1) === (room === 'Living'), r.room); }
await reset(); await tool('close_window'); await p.evaluate(() => { const n = V.nav; n.setPos(13.6, 4.2, n.LZ[1], 0); n.tx = 13.6; n.ty = 4.2; n.tz = n.LZ[1]; }); await p.waitForTimeout(2500);
ok('walked into the drawing hall: the room name follows', (await state()).room === 'Drawing hall', (await state()).room);
r = await tool('change_furniture', { room_words: 'here', piece: 'living_sofa', option: 'next' }); ok('"change the sofa" while standing there', r.room === 'Drawing hall' && (await state()).sofa === 0, r.room);
// headset: the same, on the floating boards
await p.evaluate(() => { const sc = document.querySelector('a-scene'); sc.addState('vr-mode'); document.body.classList.add('vr'); sc.emit('enter-vr', null, false); });
const board = () => p.evaluate(() => (V.nav.modal ? [...new Set(V.nav.modal.hits.filter((m) => m.userData.kind === 'option').map((m) => m.userData.key))].join() : ''));
r = await tool('style_room', { surface: 'walls', color_hex: '#FFA500', asked_for: 'orange' }); ok('headset: styling board opens at the walls and changes them', (await board()) === 'walls' && (await state()).walls === 'terracotta', await board());
r = await tool('style_room', { surface: 'sofa', color_hex: '#2040C0', asked_for: 'blue' }); ok('headset: moves to the sofa tab', (await board()) === 'sofa', r.now);
r = await tool('change_furniture', { piece: 'living_chairs', option: 'egg' }); ok('headset: furniture board takes over', (await board()) === 'living_chairs' && r.ok, r.now);
r = await tool('open_styling'); ok('headset: and back', /walls|sofa|floor|wood|feature/.test(await board()), await board());
await p.close(); p = await open('Kitchen'); r = await tool('open_styling'); ok('no design link: says why, does not move them', !r.ok && (await state()).room === 'Kitchen', r.error);
r = await tool('change_furniture', { piece: 'dining', option: 'marble' }); ok('no design link: furniture still works', r.ok, r.now);
console.log('agent checks bad', bad); await b.close(); process.exit(bad ? 1 : 0);
