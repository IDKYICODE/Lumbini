// Auto tour (web/js/tour.js): starts, speaks in each room, shows the room size the first time, moves on by itself,
// waits while the visitor asks the guide or walks, follows N / P, and reaches the end of the house.
// node tools/tourtest.mjs   (web server :8090 running; PW=<dir with playwright-core>)
import { createRequire } from 'module';
import { mkdirSync } from 'fs';
const { chromium } = createRequire((process.env.PW || '.') + '/package.json')('playwright-core');
const out = new URL('../build/shots/', import.meta.url).pathname.replace(/^\/(\w:)/, '$1'); mkdirSync(out, { recursive: true });
let bad = 0; const check = (ok, what, info) => { if (!ok) bad++; console.log(ok ? 'PASS' : 'FAIL', what, info === undefined ? '' : JSON.stringify(info)); };

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
// the browser voice is replaced by a quick fake: every sentence "ends" after 150 ms; what was said is recorded
await page.addInitScript(() => {
  window.__said = []; window.__dims = [];
  document.addEventListener('vdims', (e) => window.__dims.push(e.detail.room));
  const fake = { speak: (u) => { window.__said.push(u.text); setTimeout(() => u.onend && u.onend(), 150); }, cancel: () => { window.__cancels = (window.__cancels || 0) + 1; }, getVoices: () => [], onvoiceschanged: null };
  Object.defineProperty(window, 'speechSynthesis', { value: fake, configurable: true });
});
await page.goto('http://127.0.0.1:8090/?q=low&dwell=1.5');
await page.waitForFunction(() => document.body.classList.contains('ready') && V.tour, null, { timeout: 180000 });
await page.waitForTimeout(1500);
check(await page.evaluate(() => getComputedStyle(document.getElementById('tourBtn')).display !== 'none'), 'Auto tour button shows');
await page.screenshot({ path: out + 'tour_button.png' });

// 1. start from the button: first stop Arrival, spoken
await page.click('#tourBtn');
await page.waitForFunction(() => V.tour.phase === 'wait' && V.tour.stop === 'Arrival', null, { timeout: 20000 });
check(await page.evaluate(() => __said.join(' ').includes('Welcome to Vana')), 'Arrival narration spoken');
check(await page.evaluate(() => getComputedStyle(document.getElementById('tourBtn')).display === 'none'), 'start button hidden while touring');
// 2. moves on by itself
await page.waitForFunction(() => V.tour.stop === 'Entrance' && V.nav.spotIdx === V.layout.spots.findIndex((s) => s.name === 'Entrance'), null, { timeout: 20000 });
check(true, 'moved to the Entrance on its own');
// 3. drawing hall: size shown the first time
await page.waitForFunction(() => V.tour.stop === 'Drawing hall' && V.tour.phase === 'wait', null, { timeout: 30000 });
check(await page.evaluate(() => __dims.length > 0), 'room size shown on arrival', await page.evaluate(() => __dims));
await page.screenshot({ path: out + 'tour_hall.png' });
// 4. asking the guide holds the tour (the guide's state is faked here: no Gemini call)
await page.evaluate(() => { window.__asking = true; Object.defineProperty(V.agent, 'active', { get: () => window.__asking, configurable: true }); });
await page.waitForTimeout(4000);
check(await page.evaluate(() => V.tour.stop === 'Drawing hall'), 'waits while the visitor asks', await page.evaluate(() => V.tour.stop));
check(await page.evaluate(() => /ask/.test(document.getElementById('tourNext').textContent)), 'bar says it is waiting', await page.evaluate(() => document.getElementById('tourNext').textContent));
await page.evaluate(() => { window.__asking = false; });
await page.waitForFunction(() => V.tour.stop === 'Living', null, { timeout: 15000 });
check(true, 'carries on after the question');
// 5. walking holds the countdown
await page.waitForFunction(() => V.tour.phase === 'wait', null, { timeout: 15000 });
const held = await page.evaluate(() => V.tour.stop);
const walk = setInterval(() => page.evaluate(() => { V.nav.px += .05; }).catch(() => {}), 150);
await page.waitForTimeout(3500); clearInterval(walk);
check(await page.evaluate((h) => V.tour.stop === h, held), 'walking holds the tour', await page.evaluate(() => V.tour.stop));
// 6. N skips ahead: the tour follows
const jumped = await page.evaluate(() => { V.nav.step(1); return V.layout.spots[(V.nav.spotIdx + 1) % V.layout.spots.length].name; });
await page.waitForFunction((n) => V.tour.stop === n, jumped, { timeout: 10000 });
check(true, 'N / next: the tour carries on from where the visitor went', jumped);
const after = await page.evaluate(() => { const r = JSON.parse(JSON.stringify(V.tour.stop)); return r; });
// 7. pause button holds; next room button skips
await page.click('#tourPause'); await page.waitForTimeout(3500);
check(await page.evaluate((n) => V.tour.stop === n && V.tour.paused, after), 'pause holds');
await page.click('#tourPause'); await page.click('#tourSkip');
await page.waitForFunction((n) => V.tour.stop !== n, after, { timeout: 10000 });
check(true, 'next room button skips', await page.evaluate(() => V.tour.stop));
// 8. the rest of the house, to the end
await page.waitForFunction(() => V.tour.stop === 'Plunge pool' && V.tour.phase === 'done' || !V.tour.on, null, { timeout: 240000 });
const said = await page.evaluate(() => __said.join(' '));
check(/home theatre/i.test(said) && /plunge pool/i.test(said), 'reached the end of the house');
const dims = await page.evaluate(() => [...new Set(__dims)]);
check(dims.length >= 8, 'room sizes shown in each room once', dims);
check(await page.evaluate(() => __dims.length === new Set(__dims).size), 'no room size shown twice');
console.log('tour checks bad', bad);
await browser.close();
