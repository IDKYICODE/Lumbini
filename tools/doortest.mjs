// Door logic without a browser: node tools/doortest.mjs   (needs build/layout.json)
// Shut doors stop a walker from both sides, open ones let you through, a closing door waits for whoever stands in it.
import { readFileSync } from 'fs';
import assert from 'assert';
class O { constructor() { this.position = { copy() {}, set() {} }; this.rotation = {}; this.userData = {}; this.visible = true; } add() {} }
global.window = { V: { B: (x, y, z) => ({ x, y: z, z: -y }), layout: JSON.parse(readFileSync(new URL('../build/layout.json', import.meta.url))) } };
global.AFRAME = { THREE: { Group: O } };
await import('../web/js/doors.js');
const V = window.V, D = V.doors, D2R = Math.PI / 180;
D.attach({ getObjectByName: () => new O() }, new O());
assert(D.list.length >= 20, 'doors in the plan');
const nav = { px: -99, py: -99, z: 0, levelOf: () => lv }; let lv = 1; V.nav = nav;
const settle = () => { for (let i = 0; i < 60; i++) D.tick(nav, .05); };
const walk = (d, side) => {                       // straight through the middle of the doorway; returns how far past it we got
  const a = d.a * D2R, off = d.slide ? -d.slide * 0 : 0, cx = d.x + Math.cos(a) * (d.w / 2 + off), cy = d.y + Math.sin(a) * (d.w / 2 + off), nx = -Math.sin(a) * side, ny = Math.cos(a) * side;
  let t = -1; while (t < 1) { const u = t + .02; if (D.blocks(cx + nx * t, cy + ny * t, cx + nx * u, cy + ny * u, d.lv)) break; t = u; } return t;
};
for (const d of D.list) {
  lv = d.lv; nav.px = nav.py = -99;
  D.list.forEach((q) => D.set(q, true)); settle();
  if (d.w > .6 || d.slide) for (const s of [1, -1]) assert(walk(d, s) >= .99, `${d.name}: open but blocked`);
  D.set(d, false); settle(); assert(d.k === 0, `${d.name}: did not shut`);
  for (const s of [1, -1]) assert(walk(d, s) < -.1, `${d.name}: walked through it shut`);
  D.set(d, true); settle(); const p = D.pose(d, .5); nav.px = (p[0] + p[2]) / 2; nav.py = (p[1] + p[3]) / 2;
  D.set(d, false); settle(); assert(d.k > 0, `${d.name}: shut on a person`); nav.px = nav.py = -99; settle(); assert(d.k === 0);
}
console.log('doors', D.list.length, 'ok');
