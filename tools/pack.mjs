// Shrink GLBs that carry per-vertex baked light (plants, props, doors, furniture choices):
//   light    float RGBA -> 8-bit, L = (v / 255) ^ 2.4 * lmax (lmax in the mesh's extras; web/js/villa.js takePlants undoes it)
//            (sampling grain on cloth and leather is smoothed out first; leaves are left alone)
//   UVs      rounded to 1/4096 of a tile, so the unused float bits compress away
//   meshopt  compression with octahedral normals
// npx -y -p @gltf-transform/cli@4.1.1 node tools/pack.mjs a.glb b.glb ...      (files already packed are skipped)
import { createRequire } from 'module';
import { pathToFileURL } from 'url';
import { statSync } from 'fs';
import path from 'path';
const bin = process.env.PATH.split(path.delimiter).find((p) => /_npx.*node_modules[\\/]\.bin$/.test(p));
const req = createRequire(path.join(bin, '..', '@gltf-transform', 'cli', 'package.json'));
const load = async (n) => { const m = await import(pathToFileURL(req.resolve(n))); return m.default && !m.NodeIO && !m.prune && !m.ALL_EXTENSIONS && !m.MeshoptEncoder ? m.default : m; };
const { NodeIO, Accessor } = await load('@gltf-transform/core'), { ALL_EXTENSIONS, EXTMeshoptCompression } = await load('@gltf-transform/extensions');
const { weld, reorder, quantize, prune, dedup } = await load('@gltf-transform/functions'), { MeshoptEncoder, MeshoptDecoder } = await load('meshoptimizer');
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const GAMMA = 2.4, STEPS = 3;
// edge-aware smoothing over the surface: a vertex shares light with neighbours that face the same way and are not far brighter or darker
function smooth(p, at) {
  const L = p.getAttribute(at), P = p.getAttribute('POSITION'), N = p.getAttribute('NORMAL'), I = p.getIndices(); if (!I || !N) return;
  const n = L.getCount(), id = new Int32Array(n), key = new Map(), v = [0, 0, 0], m = [0, 0, 0], e = [0, 0, 0, 0]; let w = 0;
  for (let i = 0; i < n; i++) { P.getElement(i, v); N.getElement(i, m); const k = v.map((x) => Math.round(x * 2e4)).join() + '|' + m.map((x) => Math.round(x * 2)).join(); if (!key.has(k)) key.set(k, w++); id[i] = key.get(k); }
  let c = new Float64Array(w * 3); const q = new Float64Array(w), nn = new Float64Array(w * 3), adj = Array.from({ length: w }, () => new Set());
  for (let i = 0; i < n; i++) { L.getElement(i, e); N.getElement(i, m); const j = id[i]; q[j]++; for (let k = 0; k < 3; k++) { c[j * 3 + k] += Math.max(0, e[k]); nn[j * 3 + k] += m[k]; } }
  for (let j = 0; j < w; j++) { const l = Math.hypot(nn[j * 3], nn[j * 3 + 1], nn[j * 3 + 2]) || 1; for (let k = 0; k < 3; k++) { c[j * 3 + k] /= q[j]; nn[j * 3 + k] /= l; } }
  for (let t = 0; t < I.getCount(); t += 3) { const a = [0, 1, 2].map((k) => id[I.getScalar(t + k)]); for (const [x, y] of [[0, 1], [1, 2], [2, 0]]) if (a[x] !== a[y]) { adj[a[x]].add(a[y]); adj[a[y]].add(a[x]); } }
  const lum = (j) => Math.log(1e-4 + c[j * 3] * .21 + c[j * 3 + 1] * .72 + c[j * 3 + 2] * .07);
  for (let s = 0; s < STEPS; s++) {
    const o = new Float64Array(c.length), ll = Float64Array.from({ length: w }, (_, j) => lum(j));
    for (let j = 0; j < w; j++) {
      let sw = 1; const a = [c[j * 3], c[j * 3 + 1], c[j * 3 + 2]];
      for (const g of adj[j]) { const d = nn[j * 3] * nn[g * 3] + nn[j * 3 + 1] * nn[g * 3 + 1] + nn[j * 3 + 2] * nn[g * 3 + 2]; if (d < .5) continue; const z = d * d * Math.exp(-(((ll[g] - ll[j]) / .9) ** 2)); sw += z; for (let k = 0; k < 3; k++) a[k] += z * c[g * 3 + k]; }
      for (let k = 0; k < 3; k++) o[j * 3 + k] = a[k] / sw;
    }
    c = o;
  }
  const out = new Float32Array(n * 4); for (let i = 0; i < n; i++) { for (let k = 0; k < 3; k++) out[i * 4 + k] = c[id[i] * 3 + k]; out[i * 4 + 3] = 1; }
  p.setAttribute(at, L.clone().setNormalized(false).setArray(out));
}
let before = 0, after = 0;
for (const f of process.argv.slice(2)) {
  const a = statSync(f).size, doc = await io.read(f); before += a;
  if (doc.getRoot().listMeshes().some((m) => m.getExtras().lmax)) { after += a; continue; }
  const solid = !/^(ext|site)_plants|^doors/.test(path.basename(f));
  const buf = doc.getRoot().listBuffers()[0], el = [0, 0, 0, 0];
  for (const mesh of doc.getRoot().listMeshes()) {
    const lmax = {};
    for (const at of ['_LDAY', '_LNIGHT']) {
      if (solid) for (const p of mesh.listPrimitives()) if (p.getAttribute(at) && (p.getMaterial()?.getExtras().k || 'std') === 'std') smooth(p, at);
      const acc = mesh.listPrimitives().map((p) => p.getAttribute(at)).filter(Boolean); if (!acc.length) continue;
      const vals = []; for (const c of acc) for (let i = 0; i < c.getCount(); i++) { c.getElement(i, el); vals.push(Math.max(el[0], el[1], el[2])); }
      vals.sort((x, y) => x - y); const m = lmax[at] = Math.max(1e-3, vals[Math.floor((vals.length - 1) * .9995)]);
      for (const p of mesh.listPrimitives()) {
        const c = p.getAttribute(at); if (!c) continue;
        const out = new Uint8Array(c.getCount() * 4);
        for (let i = 0; i < c.getCount(); i++) { c.getElement(i, el); for (let k = 0; k < 3; k++) out[i * 4 + k] = Math.round(255 * Math.min(1, Math.max(0, el[k]) / m) ** (1 / GAMMA)); out[i * 4 + 3] = 255; }
        p.setAttribute(at, doc.createAccessor().setType('VEC4').setArray(out).setNormalized(true).setBuffer(buf));
      }
    }
    for (const p of mesh.listPrimitives()) for (const s of p.listSemantics()) if (s.startsWith('TEXCOORD')) {
      const c = p.getAttribute(s); if (c.getComponentType() !== Accessor.ComponentType.FLOAT) continue;
      p.setAttribute(s, doc.createAccessor().setType('VEC2').setArray(Float32Array.from(c.getArray(), (v) => Math.round(v * 4096) / 4096)).setBuffer(buf));
    }
    if (lmax._LDAY) mesh.setExtras({ ...mesh.getExtras(), lmax: [lmax._LDAY, lmax._LNIGHT || lmax._LDAY] });
  }
  await doc.transform(dedup(), weld(), reorder({ encoder: MeshoptEncoder, target: 'size' }), quantize({ pattern: /^(POSITION|NORMAL)$/, quantizePosition: 14, quantizeNormal: 10 }), prune({ keepAttributes: true, keepLeaves: true, keepExtras: true }));
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  await io.write(f, doc); const b = statSync(f).size; after += b;
  console.log(path.basename(f).padEnd(24), (a / 1024 | 0) + ' -> ' + (b / 1024 | 0) + ' KB');
}
console.log('total', (before / 1048576).toFixed(1) + ' -> ' + (after / 1048576).toFixed(1) + ' MB');
