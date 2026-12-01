// Living-room styling: before / after screenshots, the edge at the dining room, and how long a swap takes.
// node tools/styletest.mjs   (dev server running; PW=<dir with playwright-core>; QS="&q=low" to test the standard tier)
import { createRequire } from 'module';
import { mkdirSync } from 'fs';
const { chromium } = createRequire((process.env.PW || '.') + '/package.json')('playwright-core');
const out = new URL('../build/shots/', import.meta.url).pathname.replace(/^\/(\w:)/, '$1'); mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1400, height: 800 } });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
page.on('console', (m) => { const t = m.text(); if (/\[style\]|error|Shader/i.test(t) && !/GPU stall|favicon/.test(t)) console.log('[page]', m.type(), t.slice(0, 300)); });
await page.goto('http://127.0.0.1:8090/?debug' + (process.env.QS || '') + '&spot=Living');
await page.waitForFunction(() => document.body.classList.contains('ready') && V.style && Object.keys(V.style.surfaces).length, null, { timeout: 180000 });
const view = (x, y, lx, ly, pitch = 0) => page.evaluate(([x, y, lx, ly, pitch]) => {
  const n = V.nav, lc = document.getElementById('cam').components['look-controls'];
  n.setPos(x, y, n.LZ[1], 0); lc.yawObject.rotation.y = 0; lc.pitchObject.rotation.x = pitch; n.el.object3D.rotation.y = Math.atan2(-(lx - x), ly - y);
}, [x, y, lx, ly, pitch]);
const shot = async (name) => { await page.waitForTimeout(900); await page.screenshot({ path: out + 'style_' + name + '.png' }); console.log('shot', name); };
console.log('surfaces', await page.evaluate(() => Object.keys(V.style.surfaces).join(', ')));
// 1. the room as designed, looking at the TV wall and sofa
await view(10.6, 11.4, 7.2, 13.6, -.12); await shot('0_designed');
// 2. a styled room; time the swap (frames until it is drawn)
const ms = await page.evaluate(() => new Promise((ok) => {
  const t0 = performance.now();
  V.style.apply('walls', 'sage'); V.style.apply('feature', 'stone'); V.style.apply('wood', 'oakw'); V.style.apply('sofa', 'navy'); V.style.apply('floor', 'oakp');
  requestAnimationFrame(() => requestAnimationFrame(() => ok(performance.now() - t0)));
}));
console.log('swap of 5 surfaces drawn in', ms.toFixed(0), 'ms (two frames)');
await shot('1_sage_stone_oak_navy');
await page.evaluate(() => { V.style.apply('walls', 'terracotta'); V.style.apply('feature', 'fluted'); V.style.apply('wood', 'smoked'); V.style.apply('sofa', 'mustard'); V.style.apply('floor', 'terrazzo'); });
await shot('2_terracotta_fluted_terrazzo');
await page.evaluate(() => { V.style.apply('walls', 'navy'); V.style.apply('feature', 'marblew'); V.style.apply('wood', 'walnutw'); V.style.apply('sofa', 'leather'); V.style.apply('floor', 'statuario'); });
await shot('3_navy_marble_leather');
// 3. the edge: stand in the dining room looking back at the living room (walls + floor change exactly at the room's edge)
await page.evaluate(() => { V.style.apply('walls', 'sage'); V.style.apply('floor', 'oakp'); });
await view(10.6, 7.2, 10.6, 13.0, -.25); await shot('4_edge_from_dining');
// 4. the panel, the link and a reload with the link
await page.evaluate(() => V.style.focus('floor')); await shot('5_panel');
const hash = await page.evaluate(() => location.hash); console.log('link keeps', hash);
await page.reload(); await page.waitForFunction(() => document.body.classList.contains('ready') && V.style && Object.keys(V.style.surfaces).length, null, { timeout: 180000 });
console.log('after reload', JSON.stringify(await page.evaluate(() => V.style.state)));
console.log('parse', JSON.stringify(await page.evaluate(() => ['make the walls sage', 'oak planks on the floor', 'a navy velvet sofa', 'teak tv unit', 'put it back as designed for the room'].map((t) => V.style.parse(t)))));
await browser.close();
