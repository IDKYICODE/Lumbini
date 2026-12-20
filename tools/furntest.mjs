// Furniture choices in the browser: link in / link out, last pick wins, failed downloads, sofa colour, day/night.
// node tools/furntest.mjs [web dir]       (default: web; needs assets/furniture.json from blender/bake.py)
import { createRequire } from 'module'; import { spawn } from 'child_process'; import path from 'path';
const { chromium } = createRequire('C:/WORKPLACE/WORK/cocomock/package.json')('playwright-core');
const dir = path.resolve(process.argv[2] || 'web'), PORT = 8098, URL_ = `http://127.0.0.1:${PORT}/?q=high`;
const srv = spawn('python', ['-m', 'http.server', String(PORT), '--bind', '127.0.0.1'], { cwd: dir, stdio: 'ignore' });
const b = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
let fails = 0; const ok = (name, cond, info = '') => { console.log(cond ? 'PASS' : 'FAIL', name, info); if (!cond) fails++; };
const errs = [];
async function open(hash = '', block = null) {
  const p = await b.newPage({ viewport: { width: 1280, height: 720 }, serviceWorkers: 'block' });       // the offline cache would hide blocked downloads
  p.on('pageerror', (e) => errs.push(e.message));
  if (block) await p.route('**/' + block, (r) => r.abort());
  await p.goto(URL_ + hash); await p.waitForFunction(() => document.body.classList.contains('ready') && window.V && V.furn && V.furn.spots.length, null, { timeout: 180000 });
  return p;
}
const meshes = (p, key) => p.evaluate((k) => { const s = V.furn.spots.find((x) => x.key === k); let n = 0; s.node && s.node.traverse((o) => o.isMesh && n++); return { k: s.k, groups: V.root ? V.root.children.filter((c) => c.name === 'furniture ' + k).length : -1, n }; }, key);
try {
  await new Promise((r) => setTimeout(r, 800));
  // 1. a link with a furniture pick and a colour
  let p = await open('#style=f_master_bed.2');
  ok('link picks the master bed', (await p.evaluate(() => V.furn.current('master_bed'))) === 2);
  // 2. picking writes the link; a reload keeps it
  await p.evaluate(() => V.furn.pick('dining', 1));
  const h = await p.evaluate(() => location.hash); ok('pick goes into the link', /f_dining\.1/.test(h) && /f_master_bed\.2/.test(h), h);
  await p.reload(); await p.waitForFunction(() => document.body.classList.contains('ready') && V.furn && V.furn.spots.length && V.furn.current('dining') >= 0, null, { timeout: 180000 });
  ok('reload keeps the pick', (await p.evaluate(() => V.furn.current('dining'))) === 1);
  // RF2. fast taps: only the last pick stays, one piece in the spot
  await p.evaluate(() => { V.furn.pick('living_sofa', 1); return V.furn.pick('living_sofa', 2); }); await p.waitForTimeout(1500);
  const m = await meshes(p, 'living_sofa'); ok('fast taps: last pick wins, one piece', m.k === 2 && m.groups === 1, JSON.stringify(m));
  // RF4. sofa colour follows a swapped sofa
  const st = await p.evaluate(() => { const S = V.style && V.style.surfaces.sofa; if (!S) return 'no sofa surface'; S.u.uSOn.value = 1; S.u.uSColor.value.set('#123456');
    let hit = 0; V.furn.spots.find((x) => x.key === 'living_sofa').node.traverse((o) => { if (o.isMesh && o.material.userData.sty && o.material.userData.sty.u === S.u) hit++; }); return hit; });
  ok('sofa colour applies to the swapped sofa', typeof st === 'number' && st > 0, String(st));
  // RF5. night: shadow image and piece light switch
  const nt = await p.evaluate(async () => { const s = V.furn.spots.find((x) => x.key === 'master_bed'); await V.setMood('night', document.querySelector('a-scene')); V.furn.tick(); const url = s.shadow.material.map.userData.url || '';
    const pm = V.plantMeshes.find((q) => q.zone === 'furn'); const a = pm.mesh.geometry.getAttribute('color'); return { url: String(url), same: a.array[0] === pm.light.night[0] }; });
  ok('night shadow and night light', /_night\.png$/.test(nt.url) && nt.same, JSON.stringify(nt));
  await p.close();
  // RF1. broken link entries are ignored
  p = await open('#style=f_master_bed.9,f_sofa_x.1,f_dining.1');
  ok('bad link entries ignored', (await p.evaluate(() => [V.furn.current('master_bed'), V.furn.current('dining')].join())) === '0,1');
  await p.close();
  // RF3. a piece that cannot download: the old one stays
  p = await open('', 'choices/bed2_bed_1.glb');
  const r = await p.evaluate(async () => [await V.furn.pick('bed2_bed', 1), V.furn.current('bed2_bed')]);
  ok('failed download keeps the current piece', r[0] === false && r[1] === 0, JSON.stringify(r));
  await p.close();
  // VR. the catalogue window in the headset (A-Frame's vr-mode on a desktop camera, not a real headset): look + press
  p = await open('&spot=Living'); await p.waitForTimeout(1200);
  await p.evaluate(() => { const sc = document.querySelector('a-scene'); sc.addState('vr-mode'); document.body.classList.add('vr'); sc.emit('enter-vr', null, false); });
  const aim = (w) => p.evaluate((w) => {
    const T3 = AFRAME.THREE, n = V.nav, sc = document.querySelector('a-scene'), eye = sc.camera.getWorldPosition(new T3.Vector3()); let v;
    if (w.spot) { const s = V.furn.spots.find((q) => q.key === w.spot); const b = new T3.Box3().setFromObject(s.node); v = b.getCenter(new T3.Vector3()); v.y = b.min.y + .42; if (w.off) v.add(new T3.Vector3(...w.off)); }
    else { const h = n.modal.hits.find((m) => Object.entries(w).every(([k, x]) => m.userData[k] === x)); if (!h) return 'missing ' + JSON.stringify(w); v = h.getWorldPosition(new T3.Vector3()); }
    const dx = v.x - eye.x, dy = v.y - eye.y, dz = v.z - eye.z, lc = n.cam.components['look-controls'];
    n.el.object3D.rotation.y = Math.atan2(-dx, -dz); lc.yawObject.rotation.y = 0; lc.pitchObject.rotation.x = Math.atan2(dy, Math.hypot(dx, dz)); return '';
  }, w).then(async (e) => { if (e) throw new Error(e); await p.waitForTimeout(350); });
  const press = async () => { await p.keyboard.press('Enter'); await p.waitForTimeout(400); }, shown = () => p.evaluate(() => (V.nav.modal ? V.nav.modal.hits.filter((m) => m.userData.kind === 'option').map((m) => m.userData.key + '.' + m.userData.k).join() : ''));
  const onSpot = () => p.evaluate(() => { const t = V.nav.target; return t && t.t === 'act' ? V.nav.acts[t.i].label : ''; });
  let lab = ''; for (const off of [[0, 0, 0], [1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [1.4, 0, .6], [-1.4, 0, -.6], [1, 0, -1.2], [-1, 0, 1.2]]) { await aim({ spot: 'living_sofa', off }); lab = await onSpot(); if (/sofa/.test(lab)) break; }
  ok('headset: looking at the sofa offers the change', lab === 'Change · sofa', lab);
  await press(); ok('headset: press opens the catalogue, all three sofas', (await shown()) === 'living_sofa.0,living_sofa.1,living_sofa.2', await shown());
  ok('headset: opening it changes nothing', (await p.evaluate(() => V.furn.current('living_sofa'))) === 0);
  await aim({ kind: 'option', k: 1 }); await p.waitForTimeout(600); if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT + '_1.png' });
  await press(); await p.waitForFunction(() => V.furn.current('living_sofa') === 1, null, { timeout: 15000 }); await p.waitForTimeout(500);
  ok('headset: picking swaps the sofa, window stays', !!(await shown())); if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT + '_2.png' }); if (process.env.SHOT) { await aim({ spot: 'living_sofa' }); await p.screenshot({ path: process.env.SHOT + '_3.png' }); }
  await aim({ kind: 'tab', key: 'living_chairs' }); await press(); ok('headset: tab shows the other furniture of the room', /^living_chairs\.0/.test(await shown()), await shown());
  await aim({ kind: 'close' }); await press(); ok('headset: Close closes it', (await shown()) === '' && (await p.evaluate(() => V.nav.modal === null)));
  const dr = await p.evaluate(async () => { const d = V.doors.list.find((q) => q.name === 'Deck door'), i = V.nav.acts.findIndex((a) => a.kind === 'door' && a.run && a.lv === d.lv); const before = V.doors.list.map((q) => q.want ?? q.open).join(); if (i >= 0) V.nav.activate({ t: 'act', i }); await new Promise((r) => setTimeout(r, 400)); return [i >= 0, before !== V.doors.list.map((q) => q.want ?? q.open).join()]; });
  ok('headset: pressing a door moves it', dr.every(Boolean), JSON.stringify(dr));
  await p.evaluate(() => { V.furn.open(V.furn.spots.find((q) => q.key === 'living_sofa')); }); await p.waitForTimeout(200);
  await p.evaluate(() => { const sc = document.querySelector('a-scene'); sc.removeState('vr-mode'); document.body.classList.remove('vr'); sc.emit('exit-vr', null, false); }); await p.waitForTimeout(200);
  ok('headset: leaving VR closes it', (await shown()) === ''); await p.close();
  ok('no page errors', errs.length === 0, errs.slice(0, 3).join(' | '));
} catch (e) { console.log('FAIL', e.message.slice(0, 400)); fails++; }
await b.close(); srv.kill();
console.log(fails ? `furntest ${fails} failed` : 'furntest ok');
process.exit(fails ? 1 : 0);
