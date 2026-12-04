// Styling inside the headset: the message stays up, the swatch picker opens, picks, switches surface and closes.
// node tools/vrstyletest.mjs   (no servers needed: files and a sample presentation are served by the test itself;
// PW=<dir with playwright-core>). "In the headset" is A-Frame's vr-mode state on a desktop camera, not a real headset.
import { createRequire } from 'module';
import { existsSync, mkdirSync, readFileSync, statSync } from 'fs';
import { fileURLToPath } from 'url';
const { chromium } = createRequire((process.env.PW || '.') + '/package.json')('playwright-core');
const root = fileURLToPath(new URL('..', import.meta.url)), out = root + 'build/shots/'; mkdirSync(out, { recursive: true });
const cat = JSON.parse(readFileSync(root + 'relay/catalog.seed.json', 'utf8'));
const surfaces = {};
cat.surfaces.forEach((s) => (surfaces[s.key] = { label: s.label, original: true, first: 'original', items: cat.items.filter((i) => i.surfaces.includes(s.key)) }));
const SET = { code: 'VRTEST-1234', client: 'VR test', surfaces, picks: {} };

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 1100, height: 900 }, serviceWorkers: 'block' });
await ctx.route('http://127.0.0.1:8090/**', (r) => {
  const p = decodeURIComponent(new URL(r.request().url()).pathname), f = root + 'web' + (p === '/' ? '/index.html' : p);
  return existsSync(f) && statSync(f).isFile() ? r.fulfill({ path: f }) : r.fulfill({ status: 404, body: '' });
});
await ctx.route('http://127.0.0.1:8091/**', (r) => r.fulfill({ contentType: 'application/json', headers: { 'access-control-allow-origin': '*' },
  body: JSON.stringify(r.request().url().endsWith(SET.code) ? SET : { ok: true }) }));
const page = await ctx.newPage();
const errors = [];
page.on('pageerror', (e) => errors.push(e.message));
await page.goto('http://127.0.0.1:8090/?q=low&noprobes&design=' + SET.code + '&spot=Living');
await page.waitForFunction(() => document.body.classList.contains('ready') && V.style && V.style.code && V.style.state.walls, null, { timeout: 240000 });
await page.waitForTimeout(1500);

let failed = 0;
const check = async (name, fn) => {
  try { const r = await fn(); if (r !== true) throw new Error('got ' + JSON.stringify(r)); console.log('PASS', name); }
  catch (e) { failed++; console.log('FAIL', name, '-', e.message.split('\n')[0]); }
};
const wait = (ms = 300) => page.waitForTimeout(ms);
const press = async () => { await page.keyboard.press('Enter'); await wait(); };       // what the remote button does
const vr = (on) => page.evaluate((on) => { const sc = document.querySelector('a-scene'); on ? sc.addState('vr-mode') : sc.removeState('vr-mode'); document.body.classList.toggle('vr', on); sc.emit(on ? 'enter-vr' : 'exit-vr', null, false); }, on);
const goLiving = async () => { await page.evaluate(() => V.nav.place(V.layout.spots.findIndex((s) => s.name === 'Living'))); await wait(600); };
// turn the head toward a world point
const aimAt = (v) => page.evaluate((v) => {
  const sc = document.querySelector('a-scene'), eye = sc.camera.getWorldPosition(new AFRAME.THREE.Vector3());
  const lc = V.nav.cam.components['look-controls'], dx = v[0] - eye.x, dy = v[1] - eye.y, dz = v[2] - eye.z;
  V.nav.el.object3D.rotation.y = Math.atan2(-dx, -dz); lc.yawObject.rotation.y = 0; lc.pitchObject.rotation.x = Math.atan2(dy, Math.hypot(dx, dz));
}, v);
// turn the head to one control of the open picker
const aimUi = async (want) => {
  const v = await page.evaluate((want) => {
    const h = V.nav.modal && V.nav.modal.hits.find((m) => Object.entries(want).every(([k, x]) => m.userData[k] === x));
    return h ? h.getWorldPosition(new AFRAME.THREE.Vector3()).toArray() : null;
  }, want);
  if (!v) throw new Error('no picker control ' + JSON.stringify(want));
  await aimAt(v); await wait();
};
const isOpen = () => page.evaluate(() => !!V.nav.modal);
const hintOn = () => page.evaluate(() => (document.getElementById('voiceMsg').classList.contains('on') ? document.getElementById('voiceTxt').textContent : ''));
const pill = () => page.evaluate(() => { const m = V.nav.cam.object3D.children.find((o) => o.renderOrder === 1001); return !!(m && m.visible); });
// look around the living room until the gaze message appears on a surface
const lookAtSurface = async () => {
  for (const [x, y, z] of [[7.0, 12.0, 2.8], [7.0, 14.6, 2.4], [9.6, 15.3, 2.6], [7.0, 13.4, 3.1], [9.0, 12.2, .45], [10.2, 13.2, .45]]) {
    await aimAt([x, z, -y]); await wait(900);
    const t = await hintOn(); if (t) return t;
  }
  return '';
};

await vr(true);
await check('headset message stays up for its full time', async () => {
  await page.evaluate(() => V.voice.say('Hello', false, 1500)); await wait(500);
  const during = await pill(); await wait(1500); const after = await pill();
  return during && !after ? true : { during, after };
});
await goLiving();
let hint = '';
await check('looking at a surface shows a message that fits the pill', async () => { hint = await lookAtSurface(); return /press to choose/.test(hint) && hint.length <= 30 ? true : hint; });
await check('pressing on a surface opens the picker, nothing changed yet', async () => {
  const before = await page.evaluate(() => JSON.stringify(V.style.state)); await press();
  const after = await page.evaluate(() => JSON.stringify(V.style.state));
  return (await isOpen()) && before === after ? true : { open: await isOpen(), before, after };
});
await wait(600); await page.screenshot({ path: out + 'vr_picker_from_surface.png' });
await check('dragging to look over an option does not select it, clean click selects it', async () => {
  await aimUi({ kind: 'tab', key: 'walls' }); await press();
  await aimUi({ kind: 'option', key: 'walls', id: 'ivory' });
  // simulate dragging to look across the canvas onto an option (must NOT trigger confirm/apply)
  await page.mouse.move(400, 400); await page.mouse.down(); await page.mouse.move(560, 420, { steps: 5 }); await page.mouse.up();
  await wait(300);
  const afterDrag = await page.evaluate(() => V.style.state.walls);
  if (afterDrag !== 'original') return { afterDrag };
  // clean click without drag SHOULD select the hovered option
  await aimUi({ kind: 'option', key: 'walls', id: 'ivory' });
  await page.mouse.click(550, 450); await wait(300);
  const afterClick = await page.evaluate(() => V.style.state.walls);
  return afterClick === 'ivory' ? true : { afterClick };
});
await check('walls tab, then a swatch, applies that finish and keeps the picker open', async () => {
  await aimUi({ kind: 'tab', key: 'walls' }); await press();
  await aimUi({ kind: 'option', key: 'walls', id: 'sage' }); await press();
  const got = await page.evaluate(() => V.style.state.walls);
  return got === 'sage' && (await isOpen()) ? true : got;
});
await wait(400); await page.screenshot({ path: out + 'vr_picker_walls.png' });
await check('next page on walls lets you pick charcoal', async () => {
  await aimUi({ kind: 'page', dir: 1 }); await press();
  await aimUi({ kind: 'option', key: 'walls', id: 'charcoal' }); await press();
  const got = await page.evaluate(() => V.style.state.walls);
  return got === 'charcoal' && (await isOpen()) ? true : got;
});
await check('another surface tab lists that surface; picking works there too', async () => {
  await aimUi({ kind: 'tab', key: 'sofa' }); await press();
  await aimUi({ kind: 'option', key: 'sofa', id: 'v_navy' }); await press();
  const got = await page.evaluate(() => ({ s: V.style.state.sofa, wallTiles: V.nav.modal.hits.filter((m) => m.userData.kind === 'option' && m.userData.key === 'walls').length }));
  return got.s === 'v_navy' && got.wallTiles === 0 ? true : got;
});
await wait(600); await page.screenshot({ path: out + 'vr_picker_sofa.png' });
await check('"As designed" tile puts the surface back', async () => {
  await aimUi({ kind: 'option', key: 'sofa', id: 'original' }); await press();
  const got = await page.evaluate(() => V.style.state.sofa); return got === 'original' ? true : got;
});
await check('Reset ("As designed") button resets all surfaces', async () => {
  await aimUi({ kind: 'reset' }); await press();
  const got = await page.evaluate(() => Object.values(V.style.state).every((v) => v === 'original'));
  return got ? true : await page.evaluate(() => V.style.state);
});
await check('looking down while open does not show the waist minimap', async () => {
  await page.evaluate(() => { const lc = V.nav.cam.components['look-controls']; lc.pitchObject.rotation.x = -1.1; });
  await wait(400);
  const vis = await page.evaluate(() => {
    const sc = document.querySelector('a-scene').object3D;
    return sc.children.some((o) => o.visible && (o.renderOrder === 995 || o.renderOrder === 996));
  });
  return !vis ? true : 'waist dock visible while modal open';
});
await check('teleport rings and seat badges are off while it is open', async () => {
  const n = await page.evaluate(() => V.nav.spots.filter((g) => g.visible).length + V.nav.acts.filter((a) => a.sp.visible).length);
  return n === 0 ? true : n;
});
await check('the board stays out of the floor reflections (recapture hides noProbe objects)', async () =>
  page.evaluate(() => V.nav.modal.hits[0].parent.userData.noProbe === true));
await check('pressing on the board between controls does nothing', async () => {
  await aimUi({ kind: 'board' }); const before = await page.evaluate(() => [V.nav.px, V.nav.py]);
  const tgt = await page.evaluate(() => V.nav.target && V.nav.target.kind); await press(); await wait(600);
  const after = await page.evaluate(() => [V.nav.px, V.nav.py]);
  return tgt === 'board' && (await isOpen()) && String(before) === String(after) ? true : { tgt, before, after };
});
await check('Close closes it and the rings come back', async () => {
  await aimUi({ kind: 'close' }); await press(); await wait(500);
  const rings = await page.evaluate(() => V.nav.spots.filter((g) => g.visible).length);
  return !(await isOpen()) && rings > 0 ? true : { open: await isOpen(), rings };
});
const aimBadge = async () => {
  const v = await page.evaluate(() => { const a = V.nav.acts.find((x) => x.kind === 'style'); return a && a.sp.visible ? a.sp.getWorldPosition(new AFRAME.THREE.Vector3()).toArray() : null; });
  if (!v) throw new Error('no visible style badge'); await aimAt(v); await wait();
};
await goLiving();
await check('the paintbrush badge in the living room opens the picker', async () => { await aimBadge(); await page.screenshot({ path: out + 'vr_badge.png' }); await press(); return (await isOpen()) || 'closed'; });
await check('pressing with nothing targeted closes it', async () => { await aimAt([9.0, 9.0, -11]); await wait(); await press(); return !(await isOpen()) || 'still open'; });
await check('going to another room closes it', async () => {
  await goLiving(); await aimBadge(); await press(); const was = await isOpen();
  await page.keyboard.press('KeyN'); await wait(1200); return was && !(await isOpen()) ? true : { was, open: await isOpen() };
});
await check('waist-dock Style button (with no map) opens dashboard from Arrival and Go to room jumps to Living', async () => {
  await page.evaluate(() => {
    V.nav.place(0);
    const lc = V.nav.cam.components['look-controls'];
    lc.pitchObject.rotation.x = -0.73;     // ~ -42 deg: aim at the Style room pill
  });
  await wait(700);
  await page.screenshot({ path: out + 'vr_waist_dock.png' });
  const mapVisible = await page.evaluate(() => document.querySelector('a-scene').object3D.children.some((o) => o.visible && o.renderOrder === 995));
  if (mapVisible) return 'VR map should not be visible';
  await press();
  if (!(await isOpen())) return 'did not open from waist dock';
  await wait(300);
  await page.screenshot({ path: out + 'vr_picker_outside.png' });
  const hasGo = await page.evaluate(() => V.nav.modal.hits.some((m) => m.userData.kind === 'go'));
  if (!hasGo) return 'missing Go to room button';
  await aimUi({ kind: 'go' }); await press(); await wait(1200);
  const room = await page.evaluate(() => document.getElementById('wroom').textContent);
  return !(await isOpen()) && room === 'Living' ? true : { open: await isOpen(), room };
});
await check('leaving VR closes it and hides the badge', async () => {
  await goLiving(); await aimBadge(); await press(); const was = await isOpen();
  await vr(false); await wait(600);
  const badge = await page.evaluate(() => V.nav.acts.some((a) => a.kind === 'style' && a.sp.visible));
  return was && !(await isOpen()) && !badge ? true : { was, open: await isOpen(), badge };
});
await check('no page errors', async () => (errors.length ? errors : true));
await browser.close();
console.log(failed ? failed + ' FAILED' : 'all passed');
process.exit(failed ? 1 : 0);
