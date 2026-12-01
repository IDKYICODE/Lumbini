// Service worker (web/sw.js): the second visit gets every villa file from the device (the server only answers 304),
// a changed file is fetched fresh, and a stored file still loads offline.
// PW_EXPERIMENTAL_SERVICE_WORKER_NETWORK_EVENTS=1 node tools/swtest.mjs   (web server :8090 running; PW=<dir with playwright-core>)
import { createRequire } from 'module';
import { writeFileSync, unlinkSync } from 'fs';
const { chromium } = createRequire((process.env.PW || '.') + '/package.json')('playwright-core');
const W = 'http://127.0.0.1:8090/?q=high&spot=Living';
const probe = new URL('../web/assets/_swtest.txt', import.meta.url);
let bad = 0; const check = (ok, what, info) => { if (!ok) bad++; console.log(ok ? 'PASS' : 'FAIL', what, info === undefined ? '' : JSON.stringify(info)); };

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 } });
const page = await ctx.newPage();
// what actually crossed the network for villa files (the worker's own requests): status -> count, and bytes
let net = null; ctx.on('response', async (r) => { if (!net || !/\/assets\//.test(r.url()) || r.fromServiceWorker()) return;
  net[r.status()] = (net[r.status()] || 0) + 1; if (r.status() === 200) net.bytes += Number(r.headers()['content-length'] || 0); });
page.on('pageerror', (e) => console.log('[pageerror]', e.message));
const ready = async () => { await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 300000 }); await page.waitForFunction(() => !V.Q || !V.Q.hq || V.hqMeta, null, { timeout: 300000 }).catch(() => {}); await page.waitForTimeout(8000); };

// 1. first visit: installs the worker and stores what it downloads
net = { bytes: 0 }; let t0 = Date.now(); await page.goto(W); await ready(); const first = Date.now() - t0; console.log('first visit network', net);
check(await page.evaluate(async () => !!(await navigator.serviceWorker.ready).active), 'worker installed');
// 2. second visit: everything should come back as 304 (nothing downloaded again)
net = { bytes: 0 }; t0 = Date.now(); await page.reload(); await ready(); const second = Date.now() - t0;
check(await page.evaluate(() => !!navigator.serviceWorker.controller), 'second visit is served through the worker');
check(net[304] > 10 && net.bytes < 1e6, 'second visit: files confirmed (304), not downloaded again', net);
console.log('load ms: first', first, 'second', second);
// 3. a changed file is never stale
writeFileSync(probe, 'one'); const get = () => page.evaluate(() => fetch('assets/_swtest.txt').then((r) => r.text()));
check((await get()) === 'one', 'probe first version');
check((await get()) === 'one', 'probe unchanged (304)');
await new Promise((ok) => setTimeout(ok, 1200)); writeFileSync(probe, 'two');   // Last-Modified has 1 s resolution
check((await get()) === 'two', 'changed file is fetched fresh');
// 4. offline: the stored copy
await ctx.setOffline(true); check((await get().catch((e) => 'ERR ' + e.message)) === 'two', 'offline: stored copy used'); await ctx.setOffline(false);
unlinkSync(probe);
console.log('sw checks bad', bad);
await browser.close();
