// Light-map triangles of the painted walls, ceilings and rugs, per zone -> build/seam_<zone>.f32 (u0 v0 u1 v1 u2 v2 ...), for tools/seams.py
// npx -y -p @gltf-transform/cli@4.1.1 node tools/seam_uv.mjs
import { createRequire } from 'module';
import { pathToFileURL } from 'url';
import { readdirSync, writeFileSync } from 'fs';
import path from 'path';
const [WEB = 'web/assets', OUT = 'build'] = process.argv.slice(2);
const PAINT = /^(ceiling|paint|paintWarm|render|taupePlaster|cinemaCeil|rug\w*|carpetDark|cinemaCarpet)$/;
const bin = process.env.PATH.split(path.delimiter).find((p) => /_npx.*node_modules[\\/]\.bin$/.test(p)), req = createRequire(path.join(bin, '..', '@gltf-transform', 'cli', 'package.json'));
const imp = (n) => import(pathToFileURL(req.resolve(n)));
const { NodeIO } = await imp('@gltf-transform/core'), { ALL_EXTENSIONS } = await imp('@gltf-transform/extensions'), d3 = await imp('draco3dgltf');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'draco3d.decoder': await (d3.default || d3).createDecoderModule() });
for (const f of readdirSync(WEB + '/zones').filter((n) => /^[a-z]+\.glb$/.test(n) && n !== 'doors.glb')) {
  const out = [], e = [0, 0];
  for (const m of (await io.read(WEB + '/zones/' + f)).getRoot().listMeshes()) for (const p of m.listPrimitives()) {
    const uv = p.getAttribute('TEXCOORD_1'); if (!uv || !PAINT.test(p.getMaterial().getName())) continue;
    for (const i of p.getIndices().getArray()) { uv.getElement(i, e); out.push(...e); }
  }
  writeFileSync(OUT + '/seam_' + f.replace('.glb', '.f32'), Buffer.from(Float32Array.from(out).buffer)); console.log(f, out.length / 6, 'triangles');
}
