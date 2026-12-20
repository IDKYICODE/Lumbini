// Edge test: walk into every doorway off-centre and at an angle, with the real walking code, and count where the visitor gets stuck.
// node tools/edgetest.mjs [base url]   (dev server running; PW=<dir with playwright-core>)
import { createRequire } from 'module';
const { chromium } = createRequire((process.env.PW || '.') + '/package.json')('playwright-core');
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--use-angle=d3d11', '--ignore-gpu-blocklist'] });
const page = await browser.newPage({ viewport: { width: 640, height: 360 } });
await page.goto((process.argv[2] || 'http://127.0.0.1:8090/') + '?spot=Arrival');
await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 170000 });
const res = await page.evaluate(() => {
  const n = V.nav, D = V.doors, out = {}, dt = 1 / 60; n.ready = false;                 // the test drives the steps itself
  D.list.forEach((d) => { D.set(d, true); }); for (let i = 0; i < 90; i++) D.tick(n, .05);
  const put = (x, y, z) => { n.px = undefined; const h = n.standable(x, y, z); if (h === null) return false; n.px = x; n.py = y; n.z = h; return true; };
  for (const d of D.list) {
    const a = d.a * Math.PI / 180, ux = Math.cos(a), uy = Math.sin(a), r = { tries: 0, stuck: 0, at: [] }; out[d.id + ' ' + d.name] = r;
    for (const s of [1, -1]) for (let t = .02; t < 1; t += .08) for (const deg of [-35, -20, 0, 20, 35]) {
      const nx = -uy * s, ny = ux * s, q = deg * Math.PI / 180, fx = nx * Math.cos(q) - ny * Math.sin(q), fy = nx * Math.sin(q) + ny * Math.cos(q);   // aim for the doorway from .6 m away
      const mx = d.x + ux * d.w * t, my = d.y + uy * d.w * t; if (!put(mx - fx * .6, my - fy * .6, n.LZ[d.lv])) continue;
      if ((n.px - d.x) * nx + (n.py - d.y) * ny > -.2) continue;
      r.tries++; let through = false;
      for (let i = 0; i < 60 * 4 && !through; i++) { n.vel.set(fx * 1.35, fy * 1.35); n.walk(dt); through = (n.px - d.x) * nx + (n.py - d.y) * ny > .3; }
      if (!through) { r.stuck++; if (r.at.length < 3) r.at.push([+t.toFixed(2), deg, s, +n.px.toFixed(2), +n.py.toFixed(2)]); }
    }
  }
  return out;
});
let tries = 0, stuck = 0;
for (const [k, r] of Object.entries(res)) { tries += r.tries; stuck += r.stuck; if (r.stuck || !r.tries) console.log(r.tries ? 'STUCK' : 'CLOSED OFF', k, `${r.stuck}/${r.tries}`, JSON.stringify(r.at)); }
console.log(`edge test: ${tries} walks, ${stuck} stuck`);
await browser.close(); process.exit(stuck / tries > .02 || Object.values(res).some((r) => !r.tries) ? 1 : 0);
