// Admin board end to end: library, a client presentation with ticked options, an uploaded texture, the tour limited to
// those options, and the client's picks showing on the admin board.
// node tools/admintest.mjs   (web server :8090 and relay :8091 running; PW=<dir with playwright-core>)
// Cleans up after itself: the test presentation and the test texture are removed at the end.
import { createRequire } from 'module';
import { mkdirSync, readFileSync } from 'fs';
const { chromium } = createRequire((process.env.PW || '.') + '/package.json')('playwright-core');
const out = new URL('../build/shots/', import.meta.url).pathname.replace(/^\/(\w:)/, '$1'); mkdirSync(out, { recursive: true });
const R = 'http://127.0.0.1:8091', W = 'http://127.0.0.1:8090';
const j = async (p, o = {}) => { const r = await fetch(R + p, o); const t = await r.json(); if (!r.ok) throw new Error(p + ' ' + JSON.stringify(t)); return t; };
let bad = 0; const check = (ok, what, info) => { if (!ok) bad++; console.log(ok ? 'PASS' : 'FAIL', what, info === undefined ? '' : JSON.stringify(info)); };

// 1. upload a texture and add it to the library (floor only)
const up = await j('/api/upload', { method: 'POST', headers: { 'content-type': 'image/jpeg' }, body: readFileSync(new URL('../web/assets/tex/granite_tile.jpg', import.meta.url)) });
check(/^\/data\/tex\/[a-f0-9]{16}\.jpg$/.test(up.tex), 'upload stored', up);
const cat = await j('/api/catalog');
const items = cat.items.filter((i) => i.id !== 'test_blue_stone').concat([{ id: 'test_blue_stone', name: 'Test blue stone', kind: 'texture', color: '#7FA3C9', tex: up.tex, tileCm: [90, 90], gloss: .3, surfaces: ['floor'] }]);
await j('/api/catalog', { method: 'PUT', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ items }) });
// 2. a presentation with a few ticked options
const set = await j('/api/sets', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ client: 'Test family' }) });
await j('/api/sets/' + set.code, { method: 'PUT', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ client: 'Test family', surfaces: {
  walls: { items: ['sage', 'terracotta'], original: true, first: 'sage' }, feature: { items: ['stone'], original: true, first: 'original' },
  wood: { items: [], original: true, first: 'original' }, sofa: { items: ['v_navy', 'leather'], original: false, first: 'v_navy' },
  floor: { items: ['oakplanks', 'test_blue_stone'], original: true, first: 'original' } } }) });
console.log('presentation', set.code);
// 2b. furniture: hide one alternative; the relay stores it, serves it, and refuses picks of hidden pieces
const cur0 = await j('/api/sets/' + set.code);
await j('/api/sets/' + set.code, { method: 'PUT', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ client: 'Test family', surfaces: cur0.surfaces ? Object.fromEntries(Object.entries(cur0.surfaces).map(([k, v]) => [k, { items: v.items.map((i) => i.id), original: v.original, first: v.first }])) : {}, hide: ['master_bed.2', 'bad key!'] }) });
const hid = await j('/api/sets/' + set.code); check(JSON.stringify(hid.hide) === '["master_bed.2"]', 'relay keeps only valid hidden choices', hid.hide);
await j('/api/sets/' + set.code + '/picks', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ picks: { f_master_bed: 2, f_dining: 1 } }) });
const pk = (await j('/api/sets/' + set.code)).picks; check(pk.f_dining === 1 && !('f_master_bed' in pk), 'hidden furniture pick refused, allowed one kept', pk);

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
// 3. the admin board
const admin = await browser.newPage({ viewport: { width: 1400, height: 900 } });
admin.on('pageerror', (e) => console.log('[admin pageerror]', e.message));
await admin.goto(W + '/admin.html'); await admin.waitForSelector('.card', { timeout: 20000 });
check((await admin.$$('.card')).length === items.length, 'library shows every item', (await admin.$$('.card')).length);
await admin.screenshot({ path: out + 'admin_library.png' });
await admin.click('nav.tabs button[data-tab="pres"]'); await admin.waitForSelector('#presList button');
await admin.click(`#presList button:has-text("${set.code}")`); await admin.waitForSelector('.opt');
check((await admin.$$('.opt:not([data-furn])[aria-pressed="true"]')).length === 7, 'editor shows the 7 ticked options', (await admin.$$('.opt:not([data-furn])[aria-pressed="true"]')).length);
// 4. the tour with the code: only the ticked options
const tour = await browser.newPage({ viewport: { width: 1280, height: 720 } });
tour.on('pageerror', (e) => console.log('[tour pageerror]', e.message));
tour.on('console', (m) => { if (m.type() === 'error' && !/favicon|GPU/.test(m.text())) console.log('[tour error]', m.text().slice(0, 200)); });
await tour.goto(W + '/?q=low&design=' + set.code + '&spot=Living');
await tour.waitForFunction(() => document.body.classList.contains('ready') && document.body.classList.contains('style-on') && V.style.state.walls, null, { timeout: 180000 });
const opts = await tour.evaluate(() => Object.fromEntries(Object.entries(V.style.surfaces).map(([k, s]) => [k, s.options.map((o) => o.id)])));
check(JSON.stringify(opts.walls) === '["original","sage","terracotta"]' && JSON.stringify(opts.sofa) === '["v_navy","leather"]' && opts.wood.length === 1, 'tour offers only the ticked options', opts);
check(await tour.evaluate(() => V.style.state.walls === 'sage' && V.style.state.sofa === 'v_navy'), 'tour starts with the chosen first options');
await tour.evaluate(() => { V.style.apply('floor', 'test_blue_stone'); V.style.focus('floor'); });
await tour.waitForTimeout(2500);
check(await tour.evaluate(() => { const u = V.style.surfaces.floor.u.uSMap.value; return !!(u && u.image && u.image.width > 1); }), 'uploaded texture loaded into the tour');
check(await tour.evaluate(() => V.style.apply('walls', 'navy') === null && V.style.state.walls === 'sage'), 'an option that was not ticked cannot be chosen (walls stay sage)');
await tour.screenshot({ path: out + 'admin_tour.png' });
// 5. the admin board sees the client's picks
await admin.waitForTimeout(3000);
const liveText = await admin.textContent('#live');
check(/Test blue stone/.test(liveText), 'admin board shows the pick live', liveText.trim());
await admin.screenshot({ path: out + 'admin_presentation.png', fullPage: true });
// 6. the tour without a code: no styling offered
const plain = await browser.newPage();
await plain.goto(W + '/?q=low&spot=Living'); await plain.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 180000 }); await plain.waitForTimeout(1000);
check(await plain.evaluate(() => !document.body.classList.contains('style-on') && getComputedStyle(document.getElementById('styleBtn')).display === 'none'), 'no code: Style button hidden');
// 7. the phone (not this computer) cannot change the catalogue
const deny = await fetch(R + '/api/catalog', { headers: { 'x-forwarded-for': '192.168.1.50' } });
check(deny.status === 403, 'catalogue is admin-only from other devices', deny.status);
// 8. the designer's path: new presentation on the board -> untick one option -> Open tour -> the tour has the Style button with those options
await admin.click('nav.tabs button[data-tab="pres"]');
await admin.fill('#newClient', 'Open tour test'); await admin.click('#newPres');
await admin.waitForFunction(() => document.querySelectorAll('.opt[aria-pressed="true"]').length > 20, null, { timeout: 15000 }).catch(() => {});
const code2 = (await admin.textContent('.hint b')).trim();
check((await admin.$$('.opt[aria-pressed="true"]')).length > 20, 'a new presentation starts with the library ticked', (await admin.$$('.opt[aria-pressed="true"]')).length);
const first = await admin.$('.surf:first-of-type .opt[aria-pressed="true"]'); const firstId = await first.getAttribute('data-id'); await first.click();   // untick one, without saving
const [pop] = await Promise.all([admin.context().waitForEvent('page'), admin.click('#open')]);                                     // Open tour saves, then opens
await pop.waitForURL(/design=/, { timeout: 30000 });
await pop.waitForFunction(() => document.body && document.body.classList.contains('ready') && document.body.classList.contains('style-on'), null, { timeout: 180000 });
check(await pop.evaluate(() => getComputedStyle(document.getElementById('styleBtn')).display !== 'none'), 'Open tour: the Style button is there');
check(await pop.evaluate((id) => !V.style.surfaces.walls.options.some((o) => o.id === id), firstId), 'Open tour: the unticked option was saved before opening (not offered)', firstId);
// nothing ticked: Open tour refuses and says why
await admin.bringToFront();                                    // a page behind the 3D tour is throttled and its clicks time out
for (let i = 0; i < 400 && (await admin.$$('.opt:not([data-furn])[aria-pressed="true"]')).length; i++) { await (await admin.$('.opt:not([data-furn])[aria-pressed="true"]')).click(); }
await admin.click('#open'); await admin.waitForTimeout(400);
check(/Tick at least one/.test(await admin.textContent('#toast')), 'Open tour with nothing ticked says so', (await admin.textContent('#toast')).trim());
await j('/api/sets/' + code2, { method: 'DELETE' });
// clean up: the test presentation and the test library item
await j('/api/sets/' + set.code, { method: 'DELETE' });
await j('/api/catalog', { method: 'PUT', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ items: items.filter((i) => i.id !== 'test_blue_stone') }) });
console.log('admin checks bad', bad);
await browser.close();
