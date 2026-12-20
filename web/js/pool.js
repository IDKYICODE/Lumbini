/* The plunge pool. The mesh is a flat sheet that only carries the baked light (sun and shade on the water). The shader
   follows each view ray through the rippled surface to the tiled walls and floor of a box below it, so the pool has
   real depth without extra geometry, textures or transparent layers. */
(function () {
  const T = AFRAME.THREE, V = (window.V = window.V || {}), DEPTH = 1.05, SUN = new T.Vector3(.41, .574, .709);      // SUN: towards the sun, as lit in blender/villa.py (azimuth 30, height 35)
  const U = V.poolU = { uPMin: { value: new T.Vector3() }, uPMax: { value: new T.Vector3() }, uNight: { value: 0 }, uPEnv: { value: null }, uPEnvOn: { value: 0 }, uEMin: { value: new T.Vector3() }, uEMax: { value: new T.Vector3() }, uEPos: { value: new T.Vector3() }, uSun: { value: SUN.clone().normalize() } };
  const HEAD = `
varying vec3 vPW; uniform float uTime, uNight, uPEnvOn; uniform vec3 uPMin, uPMax, uEMin, uEMax, uEPos, uSun; uniform samplerCube uPEnv;
float ph(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
vec3 nd(vec2 p) {                                               // smooth noise with its slope
  vec2 i = floor(p), f = fract(p), u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0), du = 30.0 * f * f * (f * (f - 2.0) + 1.0);
  float a = ph(i), b = ph(i + vec2(1, 0)), c = ph(i + vec2(0, 1)), d = ph(i + vec2(1, 1));
  return vec3(a + (b - a) * u.x + (c - a) * u.y + (a - b - c + d) * u.x * u.y, du * (vec2(b - a, c - a) + (a - b - c + d) * u.yx));
}
vec2 ripple(vec2 p, float t, float far) {                       // slope of the surface: slow swell, small wind ripples in patches, fine grain close by
  p += .12 * vec2(sin(p.y * 1.7 + t * .4), cos(p.x * 1.5 - t * .35));
  vec2 s = nd(p * 1.6 + vec2(t * .22, t * .13)).yz * .30 + nd(p * 3.7 - vec2(t * .31, -t * .24)).yz * .34;
  float gust = .35 + .9 * nd(p * .55 + t * .06).x;
  mat2 m = mat2(.8, -.6, .6, .8); vec2 q = m * p;
  s += gust * (nd(q * 8.5 + vec2(t * .85, t * .3)).yz * m * .24 + nd(p * 17.0 - vec2(t * .9, t * 1.2)).yz * .13 * far);
  return s;
}
float caustic(vec2 p, float t) {                                // bright web of focused sunlight
  vec2 q = mod(p * 4.2, 6.28318) - 250.0, i = q; float c = 1.0;
  for (int n = 0; n < 4; n++) { float a = t * (1.0 - 3.5 / float(n + 1)); i = q + vec2(cos(a - i.x) + sin(a + i.y), sin(a - i.y) + cos(a + i.x)); c += 1.0 / length(vec2(q.x / (sin(i.x + a) / .005), q.y / (cos(i.y + a) / .005))); }
  c = 1.17 - pow(c / 4.0, 1.4); return min(pow(abs(c), 8.0), 2.5);
}
vec3 mosaic(vec2 uv, float px) {                                // 2.5 cm pale glass mosaic, melting into its average colour with distance
  vec2 g = uv / .025, f = abs(fract(g) - .5); float w = px / .025, far = smoothstep(.2, .8, w), big = nd(uv * 1.3).x;
  vec3 c = vec3(.50, .60, .60) * (.91 + .18 * ph(floor(g)));
  c = mix(c * .70, c, 1.0 - smoothstep(.43 - w * .5, .47 + w * .5, max(f.x, f.y)));
  return mix(c, vec3(.485, .585, .585), far) * (.94 + .12 * big);
}`;
  const BODY = `
  {
    vec3 Vw = normalize(vPW - cameraPosition); float dist = length(vPW - cameraPosition);
    vec2 sl = ripple(vPW.xz, uTime, 1.0 - smoothstep(3.0, 9.0, dist)) * .15; sl *= 1.0 / (1.0 + dist * .10); vec3 N = normalize(vec3(-sl.x, 1.0, -sl.y));
    vec3 R = refract(Vw, N, .75), tt = (mix(uPMin, uPMax, step(0.0, R)) - vPW) / (R + vec3(equal(R, vec3(0.0))) * 1e-5); tt.y = (uPMin.y - vPW.y) / min(R.y, -1e-3);
    float t = max(min(min(tt.x, tt.z), tt.y), 0.0); vec3 H = vPW + R * t;
    float floorHit = step(tt.y, min(tt.x, tt.z)); bool sideX = tt.x < tt.z;
    vec2 uv = floorHit > .5 ? H.xz : sideX ? H.zy : H.xy;
    float px = (dist + t) * length(fwidth(Vw)) / max(floorHit > .5 ? -R.y : .5, .2);
    vec3 tile = mosaic(uv, px);
    vec3 light = vColor.rgb; float lum = dot(light, vec3(.21, .72, .07)), sunny = smoothstep(.45, 1.0, lum) * (1.0 - uNight);
    vec3 sr = refract(-uSun, vec3(0.0, 1.0, 0.0), .75); vec2 cp = H.xz - sr.xz * ((H.y - uPMax.y) / sr.y);
    float c = caustic(cp, uTime * .55); light *= mix(1.0, .62 + c * 1.25, sunny * mix(.45, 1.0, floorHit));
    float e = floorHit > .5 ? min(min(H.x - uPMin.x, uPMax.x - H.x), min(H.z - uPMin.z, uPMax.z - H.z)) : H.y - uPMin.y;      // corners gather less light
    light *= mix(.72, 1.0, smoothstep(0.0, .35, e)) * mix(.8, 1.0, floorHit);
    vec3 lamp = vec3(0.0);                                        // underwater wall lights, evening
    if (uNight > .5) for (int k = 0; k < 4; k++) {
      vec3 P = vec3(uPMin.x, uPMax.y - .42, mix(uPMin.z, uPMax.z, (float(k) + .5) / 4.0)); vec3 D = H - P; float d2 = dot(D, D);
      lamp += vec3(.72, .95, 1.0) * (.12 / (.07 + d2)) * (.6 + c * .6);
      if (floorHit < .5 && sideX && R.x < 0.0) lamp += vec3(1.0, 1.08, 1.05) * 12.0 * (1.0 - smoothstep(.05, .075, sqrt(d2)));
    }
    vec3 under = tile * (light + lamp);
    float path = t + (uPMax.y - H.y) * 1.1; vec3 ab = exp(-path * vec3(.42, .07, .05));
    under = under * ab + vec3(.02, .11, .145) * (vColor.rgb + lamp * .5) * (1.0 - exp(-path * .16));
    vec3 Q = reflect(Vw, N); Q.y = max(Q.y, .03); Q = normalize(Q); vec3 env = mix(vec3(.35, .5, .75), vec3(.04, .05, .09), uNight);
    if (uPEnvOn > .5) { vec3 ta = max((uEMax - vPW) / Q, (uEMin - vPW) / Q); vec3 dp = vPW + Q * min(min(ta.x, ta.y), ta.z) - uEPos; env = textureLod(uPEnv, vec3(-dp.x, dp.yz), .8).rgb; }
    float fr = .02 + .98 * pow(1.0 - clamp(dot(-Vw, N), 0.0, 1.0), 5.0);
    outgoingLight = mix(under, env, fr) + vec3(1.0, .93, .8) * pow(max(dot(Q, uSun), 0.0), 3500.0) * 26.0 * sunny;
  }
#include <opaque_fragment>`;
  V.poolMaterial = function () {
    const m = new T.MeshBasicMaterial({ vertexColors: true });
    m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, U, { uTime: V.U.time });
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vPW;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvPW = (modelMatrix * vec4(position, 1.0)).xyz;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>' + HEAD).replace('#include <opaque_fragment>', BODY);
    };
    m.customProgramCacheKey = () => 'pool'; return m;
  };
  // the sheet's own outline is the pool's outline
  V.poolMesh = function (o) { o.userData.noProbe = true;      // never in its own reflection
    o.updateWorldMatrix(true, false); const b = new T.Box3().setFromObject(o); U.uPMin.value.set(b.min.x, b.max.y - DEPTH, b.min.z); U.uPMax.value.copy(b.max); };
  V.poolProbe = function (p) { if (!p) return; U.uPEnv.value = p.tex; U.uPEnvOn.value = 1; U.uEMin.value.copy(p.box3.min); U.uEMax.value.copy(p.box3.max); U.uEPos.value.copy(p.pos); };
})();
