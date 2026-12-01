// Room sizes on the floor: show them in a few rooms (screenshots), the voice command, and "not in a room".
// node tools/dimstest.mjs   (dev server running; PW=<dir with playwright-core>)
import { createRequire } from 'module';
import { mkdirSync } from 'fs';
const { chromium } = createRequire((process.env.PW || '.') + '/package.json')('playwright-core');
const out = new URL('../build/shots/', import.meta.url).pathname.replace(/^\/(\w:)/, '$1'); mkdirSync(out, { recursive: true });
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
await page.goto('http://127.0.0.1:8090/?q=low');
await page.waitForFunction(() => document.body.classList.contains('ready') && V.dims && V.dims.rooms().length, null, { timeout: 180000 });
let bad = 0;
for (const [spot, pitch] of [['Living', -.55], ['Master bedroom', -.5], ['Bedroom 3', -.5], ['Kitchen', -.5]]) {
  const r = await page.evaluate(async ([spot, pitch]) => {
    V.nav.place(V.layout.spots.findIndex((s) => s.name === spot));
    document.getElementById('cam').components['look-controls'].pitchObject.rotation.x = pitch;
    await new Promise((ok) => setTimeout(ok, 300));
    return V.dims.show();
  }, [spot, pitch]);
  await page.waitForTimeout(900);
  await page.screenshot({ path: out + 'dims_' + spot.replace(/\W+/g, '_') + '.png' });
  const ok = r && r.room === spot; if (!ok) bad++;
  console.log(ok ? 'PASS' : 'FAIL', spot, JSON.stringify(r));
}
// the built-in voice command
const v = await page.evaluate(() => { const m = V.voice.match(['how big is this room']); V.voice.run(m); return m && m.kind; });
if (v !== 'dims') bad++; console.log(v === 'dims' ? 'PASS' : 'FAIL', 'voice "how big is this room" ->', v);
// outside at the gate there is no room: no label, no error
const s = await page.evaluate(() => { V.nav.place(V.layout.spots.findIndex((s) => s.name === 'Arrival')); return new Promise((ok) => setTimeout(() => ok(V.dims.show({ quiet: true })), 300)); });
if (s !== null) bad++; console.log(s === null ? 'PASS' : 'FAIL', 'the gate is not a room ->', JSON.stringify(s));
console.log('dims checks bad', bad);
await browser.close();
