// Rift Breaker: the play field in 3D (three.js r187).
// The 2D simulation in index.html stays the source of truth. This module only reads the game
// state each frame and draws it: meteoroids, the skiff, cores, coins, the boss body, rock chunks and dust.
// Camera: orthographic, tilted back by TILT so tops and front faces show, mapped so that a point
// at logical (x, y) and height z lands on exactly the same screen pixel as the 2D drawing.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const TILT = 30 * Math.PI / 180, TAN = Math.tan(TILT), COS = Math.cos(TILT);
const M = 30;                                   // margin around the field, in logical units
const CAP = 160, SHARDS = 220, CORES = 14, COINS = 24;
const COIN_KEYS = ['bit', 'eth', 'sol', 'pup', 'usd', 'cat', 'rug'];
// pickup key -> cosmic object model (models/cosmic/<id>.glb, built by art-src/cosmic): the keys stay as in old saves
const PICK = { bit: 'neutron', eth: 'spectro', sol: 'flare', pup: 'moonlets', usd: 'magneto', cat: 'beacon', rug: 'slag' };

export function create(env) {
  const { FW, FH, canvas } = env;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
  if (!renderer.getContext()) throw new Error('no webgl');
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  let broken = false;                            // a shader that fails to compile turns the 3D layer off (2D takes over)
  renderer.debug.onShaderError = () => { broken = true };

  const scene = new THREE.Scene();
  const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.environmentIntensity = 0.32;
  pm.dispose();

  // ---------- camera: logical (x, y, z) -> world (x - FW/2, FH/2 - y - z*TAN, z) ----------
  const camera = new THREE.OrthographicCamera(-(FW / 2 + M), FW / 2 + M, (FH / 2 + M) * COS, -(FH / 2 + M) * COS, 1, 2000);
  camera.position.set(0, -900 * Math.sin(TILT), 900 * COS);
  camera.lookAt(0, 0, 0);
  const wx = x => x - FW / 2, wy = (y, z) => FH / 2 - y - z * TAN;

  // ---------- lights: sky/ground fill, warm key with the one shadow, teal rim ----------
  const hemi = new THREE.HemisphereLight(0xd6e4ff, 0x1a0f0a, 0.45); scene.add(hemi);
  const key = new THREE.DirectionalLight(0xffd6a8, 1.6);
  key.position.set(-160, -240, 420); key.target.position.set(0, 0, 0);
  key.castShadow = true; key.shadow.mapSize.set(1024, 1024);
  Object.assign(key.shadow.camera, { left: -260, right: 260, top: 340, bottom: -340, near: 50, far: 1100 });
  key.shadow.bias = -0.0008; key.shadow.normalBias = 0.6;
  scene.add(key, key.target);
  const rim = new THREE.DirectionalLight(0x4fd6c8, 1.5);
  rim.position.set(140, 420, 160); scene.add(rim);
  const floorShadow = new THREE.Mesh(new THREE.PlaneGeometry(FW + 8, FH + 8), new THREE.ShadowMaterial({ color: 0x05070a, opacity: 0.5 }));
  floorShadow.receiveShadow = true; scene.add(floorShadow);

  // core lights: fixed count so shaders never recompile; unused ones sit at zero
  const coreLights = [];
  for (let i = 0; i < 3; i++) { const l = new THREE.PointLight(0xffa24a, 0, 120, 1.5); scene.add(l); coreLights.push(l) }
  const hitLight = new THREE.PointLight(0xfff1d0, 0, 90, 1.5); scene.add(hitLight);
  const breakLight = new THREE.PointLight(0xffd08a, 0, 110, 1.5); breakLight.userData.t = 9; scene.add(breakLight);

  // ---------- meteoroids: seeded rock shapes, one InstancedMesh per shape, look per instance ----------
  // Every rock fits the same box as a brick: half extents 1.5 x 1 x 1 in its own units, scaled by the
  // brick height, long axis along x. It tumbles about that long axis so its outline on screen stays put.
  const BW = FW / 9 - 4, BH = 18;   // v5r12: solo fields have 9 columns              // standard brick size
  function hash3(seed) { let h = seed | 0; return () => { h = Math.imul(h ^ (h >>> 15), 2246822507); h = Math.imul(h ^ (h >>> 13), 3266489909); return ((h ^= h >>> 16) >>> 0) / 4294967296 } }
  function noise3(seed) {                        // small value noise, enough for lumps and craters
    const r = hash3(seed * 7919 + 13), P = new Float32Array(512); for (let i = 0; i < 512; i++) P[i] = r();
    const h = (x, y, z) => P[((x * 73856093) ^ (y * 19349663) ^ (z * 83492791)) & 511];
    const s = t => t * t * (3 - 2 * t), l = (a, b, t) => a + (b - a) * t;
    return (x, y, z) => {
      const X = Math.floor(x), Y = Math.floor(y), Z = Math.floor(z), fx = s(x - X), fy = s(y - Y), fz = s(z - Z);
      return l(l(l(h(X, Y, Z), h(X + 1, Y, Z), fx), l(h(X, Y + 1, Z), h(X + 1, Y + 1, Z), fx), fy), l(l(h(X, Y, Z + 1), h(X + 1, Y, Z + 1), fx), l(h(X, Y + 1, Z + 1), h(X + 1, Y + 1, Z + 1), fx), fy), fz);
    };
  }
  // fit a geometry into the box [-fx,fx] x [-fy,fy] x [-fz,fz]
  function fitBox(g, fx, fy, fz) { g.computeBoundingBox(); const b = g.boundingBox, c = new THREE.Vector3(), s = new THREE.Vector3(); b.getCenter(c); b.getSize(s); g.translate(-c.x, -c.y, -c.z); g.scale(2 * fx / s.x, 2 * fy / s.y, 2 * fz / s.z); g.computeVertexNormals(); g.computeBoundingSphere(); return g }
  function rockGeo(seed, o) {
    const g = (o.base || new THREE.IcosahedronGeometry(1, o.detail == null ? 2 : o.detail)), p = g.attributes.position, n = noise3(seed), r = hash3(seed);
    const cr = []; for (let i = 0; i < (o.craters || 0); i++) { const v = new THREE.Vector3(r() - .5, r() - .5, r() - .5).normalize(); cr.push([v, .82 + r() * .1, .1 + r() * .1]) }
    const v = new THREE.Vector3(), u = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i); u.copy(v).normalize(); const f = o.freq || 1.6;
      let d = 1 + (o.amp || .2) * (n(u.x * f + 7, u.y * f + 3, u.z * f) * 2 - 1) + (o.amp2 || 0) * (n(u.x * f * 3, u.y * f * 3 + 9, u.z * f * 3) * 2 - 1);
      for (const [c, cs, dep] of cr) { const t = u.dot(c); if (t > cs) { const k = (t - cs) / (1 - cs); d -= dep * Math.sin(Math.min(1, k * 1.25) * Math.PI) * .6 } }
      if (o.pinch) d *= 1 - o.pinch * Math.exp(-((u.x * 2.6) ** 2));
      v.multiplyScalar(d); p.setXYZ(i, v.x * (o.sx || 1), v.y * (o.sy || 1), v.z * (o.sz || 1));
    }
    return fitBox(g, ...(o.fit || [1.5, 1, 1]));
  }
  function debrisGeo() {                         // a dead satellite: a box body and two solar panels
    const parts = [new THREE.BoxGeometry(1, .9, .9), new THREE.BoxGeometry(1.15, .95, .06).translate(1.1, 0, 0), new THREE.BoxGeometry(1.15, .95, .06).translate(-1.1, 0, 0), new THREE.CylinderGeometry(.08, .08, .5).rotateX(Math.PI / 2).translate(0, 0, .6)];
    const pos = []; for (const q of parts) { const g = q.toNonIndexed(); pos.push(...g.attributes.position.array) }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); return fitBox(g, 1.5, .95, .7);
  }
  const SHAPES = ['round', 'jagged', 'rubble', 'slab', 'shard', 'prism', 'comet', 'debris', 'pebble', 'lump'];
  const shapeGeo = {
    round: rockGeo(11, { amp: .22, freq: 1.5, craters: 4, sx: 1.3 }),
    jagged: rockGeo(23, { detail: 1, amp: .34, freq: 2.1, craters: 1, sx: 1.4 }),
    rubble: rockGeo(37, { amp: .18, amp2: .16, freq: 2.4, sx: 1.25 }),
    slab: rockGeo(41, { detail: 1, amp: .1, freq: 1.2, sx: 1.4, sz: .6, fit: [1.5, 1, .8] }),
    shard: rockGeo(53, { detail: 1, amp: .22, freq: 1.8, sx: 2.2, sy: .7, sz: .7, fit: [1.55, .8, .8] }),
    prism: rockGeo(61, { base: new THREE.OctahedronGeometry(1, 1), amp: .1, freq: 2.2, sx: 1.8, fit: [1.5, .95, .95] }),
    comet: rockGeo(71, { amp: .16, freq: 1.7, pinch: .32, sx: 1.6, craters: 2 }),
    debris: debrisGeo(),
    pebble: rockGeo(83, { detail: 1, amp: .14, freq: 1.4, sx: 1.2, fit: [1.25, .85, .85] }),
    lump: rockGeo(97, { amp: .28, freq: 1.2, craters: 2, sx: 1.35 }),
  };
  // per-instance look: aPBR = metalness, roughness, flash glow, ice rim; aFX = veins, spots, pulse, seed; aVein = vein / spot colour
  // a soft edge light for the dark stages (Long Dark, Centauri, galaxies): fresnel on the silhouette, so rocks read against a black sky
  // v5r3: a stylised look until the new rock art lands (rock material kit, see setRockKit): toon bands on the light, a flatter
  // surface tinted towards each type's colour, an ink outline like the ships, and cracks that glow as a rock takes damage.
  const RIMU = { uRimC: { value: new THREE.Color(1, 1, 1) }, uRimK: { value: 0 }, uToon: { value: 1 }, uTint: { value: .45 }, uOl: { value: .13 } };
  const rockShader = s => {
    s.uniforms.uRimC = RIMU.uRimC; s.uniforms.uRimK = RIMU.uRimK; s.uniforms.uToon = RIMU.uToon; s.uniforms.uTint = RIMU.uTint;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aPBR; attribute vec4 aFX; attribute vec3 aVein; attribute vec3 aRim; attribute float aDmg;\nvarying vec4 vPBR; varying vec4 vFX; varying vec3 vVein; varying vec3 vObj; varying vec3 vRim; varying float vDmg;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPBR = aPBR; vFX = aFX; vVein = aVein; vObj = position; vRim = aRim; vDmg = aDmg;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec4 vPBR; varying vec4 vFX; varying vec3 vVein; varying vec3 vObj; varying vec3 vRim; varying float vDmg;
uniform vec3 uRimC; uniform float uRimK; uniform float uToon; uniform float uTint;
float rh(vec3 p){ p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float rn(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(rh(i), rh(i + vec3(1,0,0)), f.x), mix(rh(i + vec3(0,1,0)), rh(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(rh(i + vec3(0,0,1)), rh(i + vec3(1,0,1)), f.x), mix(rh(i + vec3(0,1,1)), rh(i + vec3(1,1,1)), f.x), f.y), f.z); }`)
      .replace('#include <color_fragment>', `#include <color_fragment>
 vec3 rq = vObj * 2.2 + vFX.w * 5.0;
 float grain = rn(rq * 3.1) * 0.6 + rn(rq * 7.3) * 0.4;
 diffuseColor.rgb *= mix(0.72 + 0.5 * grain, 0.9 + 0.18 * grain, uToon);
 diffuseColor.rgb = mix(diffuseColor.rgb, vRim * 0.8 + diffuseColor.rgb * 0.35, uTint * 0.5);
 float spot = smoothstep(0.74, 0.8, rn(rq * 2.6 + 11.0));
 diffuseColor.rgb = mix(diffuseColor.rgb, vVein, spot * vFX.y * 0.75);
 float crk = (1.0 - smoothstep(0.0, 0.05, abs(rn(rq * 1.5 + 5.0) - 0.5))) * smoothstep(0.02, 0.2, vDmg)
           + (1.0 - smoothstep(0.0, 0.045, abs(rn(rq * 2.3 + 17.0) - 0.5))) * smoothstep(0.4, 0.6, vDmg);
 crk = min(crk, 1.0);
 diffuseColor.rgb *= 1.0 - crk * 0.8;`)
      .replace('#include <opaque_fragment>', `float tl = dot(outgoingLight, vec3(0.299, 0.587, 0.114));
 float tb = tl < 0.08 ? 0.05 : tl < 0.3 ? 0.22 : tl < 0.62 ? 0.52 : 0.9;
 outgoingLight = mix(outgoingLight, outgoingLight / max(tl, 1e-3) * tb, uToon * 0.85);
 outgoingLight = max(mix(vec3(dot(outgoingLight, vec3(0.3333))), outgoingLight, 1.0 + 0.45 * uToon), 0.0);
 outgoingLight += vec3(1.0, 0.78, 0.45) * crk * 0.9;
 #include <opaque_fragment>`)
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n metalnessFactor = vPBR.x;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = mix(vPBR.y, 0.12, spot * vFX.y);')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
 float fres = pow(1.0 - saturate(abs(normal.z)), 2.0);
 float vein = 1.0 - smoothstep(0.0, 0.07, abs(rn(rq * 1.2 + 3.0) - 0.5));
 totalEmissiveRadiance = vVein * (vein * vFX.x * 1.4 + spot * vFX.y * 0.35 + vFX.z) + vec3(0.6, 0.85, 1.0) * fres * vPBR.w * 0.7 + diffuseColor.rgb * vPBR.z + vec3(max(vPBR.z - 1.0, 0.0))
   + uRimC * pow(1.0 - saturate(abs(normal.z)), 1.7) * uRimK
   + vRim * smoothstep(0.15, 0.7, 1.0 - abs(normal.z)) * 2.4;   // v5r2: every rock outlined in its type colour`);
  };
  const outlineMat = new THREE.MeshBasicMaterial({ color: 0x070b18, side: THREE.BackSide });
  outlineMat.onBeforeCompile = s => { s.uniforms.uOl = RIMU.uOl; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uOl;').replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed += normalize(normal) * uOl;') };
  const rockMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .85, metalness: 0, flatShading: true, envMapIntensity: .9 });
  rockMat.onBeforeCompile = rockShader;
  const rockMatS = rockMat.clone(); rockMatS.flatShading = false; rockMatS.vertexColors = true; rockMatS.onBeforeCompile = rockShader;   // model rocks: smooth normals
  // v5r3 toy rock set (models/meteors/toy/<id>[-cracked].glb): the model's own face colours (COLOR_0, instance colour white),
  // chunky flat facets, and the glowing seams/veins of its emissive materials (aGlow). Hit flash, stage rim and the type-coloured edge stay.
  const toyMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: .62, metalness: 0, flatShading: true, vertexColors: true, envMapIntensity: .8 });
  toyMat.onBeforeCompile = s => {
    s.uniforms.uRimC = RIMU.uRimC; s.uniforms.uRimK = RIMU.uRimK;
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aPBR; attribute vec3 aRim; attribute float aGlow; attribute vec4 aFX; attribute vec3 aVein; attribute float aDmg; attribute vec3 aMR;\nvarying vec3 vIC;\nvarying vec4 vPBR; varying vec3 vRim; varying float vGlow; varying vec4 vFX; varying vec3 vVein; varying float vDmg; varying vec3 vObj; varying vec3 vMR; varying vec3 vSN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvPBR = aPBR; vRim = aRim; vGlow = aGlow; vFX = aFX; vVein = aVein; vDmg = aDmg; vObj = position; vMR = aMR;\nvIC = vec3(1.0);\n#ifdef USE_INSTANCING_COLOR\nvIC = instanceColor.rgb;\n#endif\nvec3 sn0 = normalize(position);\n#ifdef USE_INSTANCING\nsn0 = mat3(instanceMatrix) * sn0;\n#endif\nvSN = normalize(normalMatrix * sn0);');
    // v5r8: damage as clean seams: up to three fixed planes through the rock, a thin anti-aliased line each, glowing in the
    // rock's accent colour; the silhouette and its outline stay whole. vFX.y = 1 swaps the lit parts to the accent colour.
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec4 vPBR; varying vec3 vRim; varying float vGlow; varying vec4 vFX; varying vec3 vVein; varying float vDmg; varying vec3 vObj; varying vec3 vMR; varying vec3 vSN; varying vec3 vIC;
uniform vec3 uRimC; uniform float uRimK;
float vBand = 0.0;
float seam(float d){ float w = fwidth(d) * 1.1 + 0.004; float ad = abs(d); return max(1.0 - smoothstep(0.035, 0.035 + w, ad), 0.22 * (1.0 - smoothstep(0.045, 0.11, ad))); }   // v5r9: a bright seam with a glow round it, readable at play size`)
      .replace('#include <color_fragment>', `#include <color_fragment>
 float sm = 0.0;
 // v5r12: the instance colour is the stage's stone tone: only stone and bevel faces take it; metal, gems and seams keep their own colour
 float kStone = step(vMR.z, 0.5) + step(4.5, vMR.z) * step(vMR.z, 5.5);
 diffuseColor.rgb = mix(diffuseColor.rgb / max(vIC, vec3(0.02)), diffuseColor.rgb, kStone);
 float kGem0 = step(2.5, vMR.z) * step(vMR.z, 3.5) + step(3.5, vMR.z) * step(vMR.z, 4.5);
 diffuseColor.rgb = mix(diffuseColor.rgb, vVein * 0.14, kGem0 * step(0.5, vFX.y));
 if (vFX.w > 0.5) {   // v5r8: tier 2's band, crisp at any facet: a strip round the rock's middle in its accent colour
   float bd = abs(vObj.y + 0.02 + 0.05 * sin(atan(vObj.z, vObj.x) * 3.0)), bw = fwidth(bd) + 0.004;
   float bb = 1.0 - smoothstep(0.075, 0.075 + bw, bd);
   diffuseColor.rgb = mix(diffuseColor.rgb, vVein, bb); vBand = bb;
 }
 if (vDmg > 0.01) {
   vec3 p = vObj;
   sm = seam(dot(p, vec3(0.82, 0.5, 0.28)) - 0.06 + 0.05 * sin(p.y * 7.0 + p.z * 4.0)) * step(0.01, vDmg)
      + seam(dot(p, vec3(-0.55, 0.7, -0.45)) + 0.1 + 0.05 * sin(p.x * 6.0)) * step(0.4, vDmg)
      + seam(dot(p, vec3(0.1, -0.35, 0.93)) - 0.08 + 0.04 * sin(p.x * 5.0 + p.y * 5.0)) * step(0.66, vDmg);
   sm = min(sm, 1.0);
   diffuseColor.rgb *= 1.0 - sm * 0.75;
 }`)
      .replace('#include <opaque_fragment>', `outgoingLight -= max(outgoingLight - totalEmissiveRadiance, 0.0) * min(1.0, fr * (0.65 + 0.4 * vMR.x));   // v5r11: a clean dark rim: reflected light fades at the silhouette, the cool rim glow stays
 #include <opaque_fragment>`)
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n metalnessFactor = vMR.x;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n roughnessFactor = vMR.y;')
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
 // v5r11: kind per face (vMR.z): 0 body, 1 metal band, 2 rivet, 3 gem, 4 crack seam, 5 bevel edge
 float kBnd = step(0.5, vMR.z) * step(vMR.z, 1.5), kRiv = step(1.5, vMR.z) * step(vMR.z, 2.5), kGem = step(2.5, vMR.z) * step(vMR.z, 3.5), kCrk = step(3.5, vMR.z) * step(vMR.z, 4.5);
 vec3 gc = mix(vColor.rgb / max(vIC, vec3(0.02)), vVein * 0.5, step(0.5, vFX.y));
 float fr = min(pow(1.0 - saturate(vSN.z), 2.6), pow(1.0 - saturate(abs(normal.z)), 1.5));   // the rock's round normal gates the facet's own: one clean rim, no per-facet flicker, no glow on spikes that face us
 totalEmissiveRadiance += gc * vGlow * (1.0 + vFX.z + kGem * 0.35 + kCrk * 0.25) + mix(gc, vec3(1.0, 0.9, 0.6), 0.25) * vGlow * kCrk * 0.35
   + vVein * vBand * 0.9 + vec3(1.0, 0.95, 0.85) * vPBR.z * 1.1
   + diffuseColor.rgb * 0.14 * (1.0 - vMR.x)   // ambient lift: faces turned from the key never go to black
   + vec3(0.85, 0.9, 1.0) * kRiv * 0.55
   + vec3(0.78, 0.86, 1.0) * kBnd * (0.08 + 0.42 * smoothstep(0.2, 0.9, normal.y))   // v5r12: the bands catch a lit top edge, so they read on dark stone
   + uRimC * fr * uRimK * 0.3
   + mix(vRim, vec3(0.62, 0.8, 1.0), 0.6) * pow(fr, 2.0) * 0.5
   + mix(vVein, vec3(1.0), 0.2) * sm * 1.8;`);   // v5r5: brighter type-coloured rim; v5r8: a stronger white hit flash
  };
  const TOYOL = { value: .2 };
  const toyOlMat = new THREE.MeshBasicMaterial({ color: 0x070b18, side: THREE.BackSide });
  toyOlMat.onBeforeCompile = s => { s.uniforms.uOl = TOYOL; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uOl;').replace('#include <begin_vertex>', '#include <begin_vertex>\ntransformed += normalize(normal) * uOl;') };
  function toyOutline(im, geo, olm) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', geo.attributes.position.clone());
    const w = mergeVertices(g, 1e-3); w.computeVertexNormals();
    const ol = new THREE.InstancedMesh(w, olm || toyOlMat, im.instanceMatrix.count); ol.instanceMatrix = im.instanceMatrix; ol.frustumCulled = false; ol.count = 0; ol.renderOrder = -1; scene.add(ol); im.userData.ol = ol;
  }
  const depthInstC = new THREE.MeshDepthMaterial(), depthInst = new THREE.MeshDepthMaterial();
  function rockMesh(geo, cap, mat, ink) {
    const a = (n, k) => { const at = new THREE.InstancedBufferAttribute(new Float32Array(cap * n), n); at.setUsage(THREE.DynamicDrawUsage); geo.setAttribute(k, at); return at };
    const im = new THREE.InstancedMesh(geo, mat || rockMat, cap);
    im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); im.castShadow = true; im.frustumCulled = false; im.count = 0;
    im.setColorAt(0, new THREE.Color()); im.instanceColor.setUsage(THREE.DynamicDrawUsage); im.customDepthMaterial = depthInstC;
    im.userData = { pbr: a(4, 'aPBR'), fx: a(4, 'aFX'), vein: a(3, 'aVein'), rim: a(3, 'aRim'), dmg: a(1, 'aDmg') }; scene.add(im);
    // ink outline: the same instances again, pushed out along the normals and drawn back faces only, in the UI's ink colour
    if (!ink) return im;
    const ol = new THREE.InstancedMesh(geo, outlineMat, cap); ol.instanceMatrix = im.instanceMatrix; ol.frustumCulled = false; ol.count = 0; ol.renderOrder = -1; scene.add(ol); im.userData.ol = ol;
    return im;
  }
  const rocks = {}; for (const k of SHAPES) rocks[k] = rockMesh(shapeGeo[k], CAP, null, 1);
  // a rock's look from the game's kind data: { s: shape, c: colour, v: vein colour, p: [metal, rough, veins, spots, ice, pulse] }
  let TONE = null; const TONEC = new Map(), toneC = h => { let c = TONEC.get(h); if (!c) { c = new THREE.Color(h); c.getHSL(hsl, THREE.SRGBColorSpace); c.setHSL(hsl.h, Math.min(.72, hsl.s * 1.15 + .06), .17 + hsl.l * .46, THREE.SRGBColorSpace); TONEC.set(h, c) } return c }; const toneMix = h => { const key = h + '~'; let c = TONEC.get(key); if (!c) { c = toneC(h).clone().multiplyScalar(.72); TONEC.set(key, c) } return c };   // rule rocks: the stage tone a step darker (same hue), their rule read from the rim   // v5r12: { b: stone tone, c: crystal colour } of the stage: one base tone per field, the tier carried by bands and crystals
  const JACKB = new THREE.Color('#c49a64'), JACKV = new THREE.Color('#ffc23a');   // v5r34: with a stage tone the jackpot rock keeps the stop's own stone and only its veins turn gold (one rule on every world)
  const ROCK0 = { s: 'round', c: '#8a8278', v: '#ffd08a', p: [0, .85, 0, 0, 0, 0] };
  function putRock(im, i, k, m, glow, pulse, dmg) {
    const d = im.userData, r = k.rk || ROCK0, p = r.p; d.dmg.setX(i, dmg || 0);
    // v5r5: colour per hit points left (1 plain, 2 amber, 3 coral, 4+ violet), so a row of the same kind still reads at a glance
    const hc = k.hp === Infinity || k.hp <= 1 ? null : C(k.hp >= 4 ? '#c9a8ff' : k.hp >= 3 ? '#ff9c86' : '#ffcf7a');
    if (d.fam) { const plain = /[123]/.test(k.k), tb = k.jack ? (TONE ? toneC(TONE.b) : JACKB) : TONE ? (/[123vpc]/.test(k.k) ? toneC(TONE.b) : toneMix(TONE.b)) : d.body || white, vc = k.jack ? JACKV : plain && TONE ? C(TONE.c) : C(r.v);   // v5r33: the jackpot rock is the gold.webp look in 3D too: matte tan stone, gold veins
      im.setMatrixAt(i, m); im.setColorAt(i, k.lock ? col.copy(tb).lerp(col2.set(0x3a4456), .4) : tb); d.pbr.setXYZW(i, 0, .6, glow, 0); d.fx.setXYZW(i, 0, (plain && TONE) || k.jack ? 1 : 0, pulse, 0); d.vein.setXYZ(i, vc.r, vc.g, vc.b); const rc = C(k.rimc || r.v); d.rim.setXYZ(i, rc.r, rc.g, rc.b);
      if (d.ol && d.ol.instanceColor) d.ol.setColorAt(i, k.max >= 3 && k.max !== Infinity && !k.lock ? col2.copy(vc).multiplyScalar(1.25) : INK); return }
    im.setMatrixAt(i, m); im.setColorAt(i, k.jack && !d.toy ? JACKB : d.toy ? (k.lock ? col.set(0xc8d0dc) : col.set(0xffffff)) : k.lock ? col.copy(C(r.c)).lerp(col2.set(0x3a4456), .4) : hc ? col.copy(C(r.c)).lerp(hc, .45) : C(r.c));
    d.pbr.setXYZW(i, k.jack ? 0 : p[0], k.jack ? .85 : p[1], glow, p[4]); d.fx.setXYZW(i, k.jack ? 1 : p[2], d.toy ? 0 : k.lock ? .9 : p[3], pulse, d.toy ? 0 : ((k.seed || 0) % 97) / 9.7);
    const vc = k.jack ? JACKV : C(k.lock ? '#e3b95c' : r.v); d.vein.setXYZ(i, vc.r, vc.g, vc.b);
    const rc = C(k.lock ? '#c9d6ea' : (k.rimc || r.v)); d.rim.setXYZ(i, rc.r, rc.g, rc.b);
  }
  function flushRock(im) { const d = im.userData; if (d.ol && d.ol.instanceColor) d.ol.instanceColor.needsUpdate = true; im.instanceMatrix.needsUpdate = true; im.instanceColor.needsUpdate = true; d.pbr.needsUpdate = d.fx.needsUpdate = d.vein.needsUpdate = d.rim.needsUpdate = d.dmg.needsUpdate = true; if (d.ol) { d.ol.count = im.count; d.ol.visible = im.visible !== false && RIMU.uOl.value > 0 } }

  // drift lanes: a faint track under each moving row, so the row reads as one lane
  const railGeo = new THREE.BoxGeometry(1, 1, 1); railGeo.translate(0, 0, .5);
  const railMat = new THREE.MeshBasicMaterial({ color: 0x4fd6c8, transparent: true, opacity: .16, blending: THREE.AdditiveBlending, depthWrite: false });   // v5r7: a soft glowing beam behind the row, not a wire
  const rails = new THREE.InstancedMesh(railGeo, railMat, 24); rails.instanceMatrix.setUsage(THREE.DynamicDrawUsage); rails.frustumCulled = false; rails.count = 0; rails.renderOrder = -2;
  scene.add(rails);
  const rowL = new Float32Array(24), rowR = new Float32Array(24), rowY = new Float32Array(24); let rowN = 0;

  // ---------- chunks: pooled rock pieces that tumble, bounce on the floor and shrink away ----------
  const chunkGeo = rockGeo(5, { detail: 0, amp: .3, freq: 2.5, fit: [1, .8, .7] });
  const shards = rockMesh(chunkGeo, SHARDS);
  const S = { n: 0, p: new Float32Array(SHARDS * 3), v: new Float32Array(SHARDS * 3), q: [], w: new Float32Array(SHARDS * 3), l: new Float32Array(SHARDS), l0: new Float32Array(SHARDS), s: new Float32Array(SHARDS * 3), c: [], k: [] };
  for (let i = 0; i < SHARDS; i++) { S.q.push(new THREE.Quaternion()); S.c.push(new THREE.Color()); S.k.push(null) }

  // ---------- dust: soft points that puff out of a break and fade ----------
  const DUST = 420, dustGeo = new THREE.BufferGeometry();
  const D = { n: 0, p: new Float32Array(DUST * 3), v: new Float32Array(DUST * 3), l: new Float32Array(DUST), l0: new Float32Array(DUST), c: new Float32Array(DUST * 4), sz: new Float32Array(DUST), s0: new Float32Array(DUST) };
  const dPos = new THREE.BufferAttribute(new Float32Array(DUST * 3), 3).setUsage(THREE.DynamicDrawUsage), dCol = new THREE.BufferAttribute(new Float32Array(DUST * 4), 4).setUsage(THREE.DynamicDrawUsage), dSz = new THREE.BufferAttribute(new Float32Array(DUST), 1).setUsage(THREE.DynamicDrawUsage);
  dustGeo.setAttribute('position', dPos); dustGeo.setAttribute('aCol', dCol); dustGeo.setAttribute('aSize', dSz); dustGeo.setDrawRange(0, 0);
  // v5r37: the break puff is added light (cream and gold), short and small, so it lifts the hit instead of leaving a brown smudge
  const dustMat = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, uniforms: { uScale: { value: 1 } },
    vertexShader: 'attribute vec4 aCol; attribute float aSize; uniform float uScale; varying vec4 vC; void main(){ vC = aCol; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); gl_PointSize = aSize * uScale; }',
    fragmentShader: 'varying vec4 vC; void main(){ float d = length(gl_PointCoord - 0.5) * 2.0; float a = smoothstep(1.0, 0.55, d) * (0.55 + 0.45 * smoothstep(0.0, 0.6, d)); gl_FragColor = vec4(vC.rgb, vC.a * a); }' });   // a flat toon puff with a slightly brighter rim
  const dust = new THREE.Points(dustGeo, dustMat); dust.frustumCulled = false; dust.renderOrder = 2; scene.add(dust);

  // ---------- skiff: a raised centre body with the canopy and two drooping wings with engine nacelles ----------
  // Only the wings change length with the paddle width; the body, nacelles and caps keep their size.
  const DROOP = 0.2, CW = 11;                    // wing droop (rad) and centre body half-width
  const ext = (shape, depth, bt, bs, segs) => new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: true, bevelThickness: bt, bevelSize: bs, bevelSegments: segs, curveSegments: 1 });
  const bodyGeo = (() => {
    const s = new THREE.Shape(); s.moveTo(-CW, 0); s.lineTo(CW, 0); s.lineTo(CW, -9); s.lineTo(CW - 4, -15); s.lineTo(0, -19); s.lineTo(-CW + 4, -15); s.lineTo(-CW, -9); s.closePath();
    const g = ext(s, 4.4, 1.8, 1.5, 2); g.translate(0, 0, 1.8); return g;   // z 0 .. 8
  })();
  const wingCache = new Map();
  function wingGeo(L) {                          // right wing, root at x = 0, tip at x = L
    const key = Math.max(6, Math.round(L)); let g = wingCache.get(key); if (g) return g;
    const s = new THREE.Shape(); s.moveTo(-2, 0); s.lineTo(key, 0); s.lineTo(key + 1.5, -4); s.lineTo(key - 2, -9.5); s.lineTo(-2, -12.5); s.closePath();
    g = ext(s, 2.2, 1.3, 1.2, 2); g.translate(0, 0, 1.3);                    // z 0 .. 4.8
    wingCache.set(key, g); if (wingCache.size > 40) { const [k0, v0] = wingCache.entries().next().value; if (k0 !== key) { v0.dispose(); wingCache.delete(k0) } }
    return g;
  }
  const glowTex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
    r.addColorStop(0, 'rgba(255,244,214,1)'); r.addColorStop(.25, 'rgba(255,178,74,.75)'); r.addColorStop(1, 'rgba(255,122,47,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  })();
  const podGeo = new THREE.CylinderGeometry(3.3, 4.1, 15, 14, 1);            // axis along y (the hull's length)
  const capGeo = new THREE.SphereGeometry(3.3, 14, 8, 0, Math.PI * 2, 0, Math.PI / 2);
  const nozGeo = new THREE.CircleGeometry(3, 14); nozGeo.rotateX(Math.PI / 2);
  const canopyGeo = new THREE.SphereGeometry(1, 20, 12, 0, Math.PI * 2, 0, Math.PI / 2); canopyGeo.rotateX(Math.PI / 2);
  const stripGeo = new THREE.BoxGeometry(1, 1.4, 1.2);
  const armGeo = new THREE.TorusGeometry(5, 0.8, 6, 14, Math.PI * 0.9);
  const darkMetal = new THREE.MeshStandardMaterial({ color: 0x2c3442, metalness: 0.7, roughness: 0.38 });
  const canopyMat = new THREE.MeshPhysicalMaterial({ color: 0x0b1a22, metalness: 0.2, roughness: 0.05, clearcoat: 1, clearcoatRoughness: 0.02, emissive: 0x4fd6c8, emissiveIntensity: 0.3 });
  const drillGeo = new THREE.ConeGeometry(3.6, 11, 10), bladeGeo = new THREE.ConeGeometry(12, 6, 3);
  const drillMat = new THREE.MeshStandardMaterial({ color: 0xffb24a, metalness: 0.75, roughness: 0.3, flatShading: true });
  const bladeMat = new THREE.MeshStandardMaterial({ color: 0x9fe0ff, emissive: 0x4fb8ff, emissiveIntensity: 0.9, metalness: 0.4, roughness: 0.3, flatShading: true });
  // hull length/height, pod size and wing droop per ship (the width comes from the paddle)
  const SHIPLOOK = { skiff: { by: 1, bz: 1, pod: 1, droop: DROOP }, hauler: { by: 1.2, bz: 1.3, pod: 1.4, droop: .12 }, interceptor: { by: 1.35, bz: .8, pod: .8, droop: .36 },
    miner: { by: 1.05, bz: 1.1, pod: 1.1, droop: DROOP }, cutter: { by: 1.1, bz: 1, pod: 1, droop: .26 }, long: { by: 1.3, bz: .9, pod: 1.25, droop: .3 } };
  function makeSkiff() {
    const root = new THREE.Group(), body = new THREE.Group(); root.add(body);
    const top = new THREE.MeshStandardMaterial({ color: 0x6c7684, metalness: 0.35, roughness: 0.42, flatShading: true });
    const side = new THREE.MeshStandardMaterial({ color: 0x2c3442, metalness: 0.45, roughness: 0.45, flatShading: true });
    const deckMat = new THREE.MeshStandardMaterial({ color: 0x8a94a2, metalness: 0.35, roughness: 0.36, flatShading: true });
    const stripMat = new THREE.MeshStandardMaterial({ color: 0x000000, emissive: 0xffb24a, emissiveIntensity: 2.2 });
    const nozMat = new THREE.MeshStandardMaterial({ color: 0x1a0f08, emissive: 0xff7a2f, emissiveIntensity: 1.5, side: THREE.DoubleSide });
    const armMat = new THREE.MeshStandardMaterial({ color: 0x1b2a33, emissive: 0x4fd6c8, emissiveIntensity: 1.2, metalness: 0.4, roughness: 0.4 });
    const hull = new THREE.Mesh(bodyGeo, [deckMat, side]); hull.castShadow = true; body.add(hull);
    const canopy = new THREE.Mesh(canopyGeo, canopyMat); canopy.scale.set(6.5, 6, 3.4); canopy.position.set(0, -8.5, 8); body.add(canopy);
    const strip = new THREE.Mesh(stripGeo, stripMat); strip.scale.x = CW * 2 - 2; strip.position.set(0, -0.5, 8.1); body.add(strip);
    const wings = [], wingMesh = [], wstrips = [], pods = [], nozz = [], flames = [], arms = [];
    for (const sx of [-1, 1]) {
      const wg = new THREE.Group(); wg.position.set(sx * (CW - 1), 0, 2.2); wg.rotation.y = sx * DROOP; body.add(wg); wings.push(wg);
      const inner = new THREE.Group(); inner.scale.x = sx; wg.add(inner);                    // the left wing is the right one mirrored
      const wm = new THREE.Mesh(undefined, [top, side]); wm.castShadow = true; inner.add(wm); wingMesh.push(wm);
      const st = new THREE.Mesh(stripGeo, stripMat); st.position.set(0, -0.5, 4.9); inner.add(st); wstrips.push(st);
      const pod = new THREE.Group(); inner.add(pod); pods.push(pod);
      const cyl = new THREE.Mesh(podGeo, darkMetal); cyl.castShadow = true; cyl.position.set(0, -7, 4.2); pod.add(cyl);
      const cap = new THREE.Mesh(capGeo, darkMetal); cap.rotation.x = -Math.PI / 2; cap.position.set(0, 0.5, 4.2); pod.add(cap);
      const n = new THREE.Mesh(nozGeo, nozMat); n.position.set(0, -14.55, 4.2); pod.add(n); nozz.push(n);
      const f = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, color: 0xffb24a }));
      f.position.set(0, -17, 4.2); pod.add(f); flames.push(f);
      const a = new THREE.Mesh(armGeo, armMat); a.rotation.set(Math.PI / 2, 0, -Math.PI * .05); a.visible = false; pod.add(a); arms.push(a);
    }
    // ship marks from the base hangar: the miner's drill and the ice cutter's heated blade at the nose (+y is forward)
    const drill = new THREE.Mesh(drillGeo, drillMat); drill.position.set(0, 5.5, 5.5); drill.castShadow = true; drill.visible = false; body.add(drill);
    const blade = new THREE.Mesh(bladeGeo, bladeMat); blade.scale.set(1, 1, .35); blade.position.set(0, 2.6, 5.2); blade.visible = false; body.add(blade);
    return { root, body, hull, canopy, top, side, deckMat, strip, stripMat, nozMat, wings, wingMesh, wstrips, pods, nozz, flames, arms, armMat, drill, blade, shp: '', px: null, vx: 0, hitT: 9, prevHit: 0, w: 0, skin: '' };
  }
  function fitSkiff(s, w) {                       // lay the wings out for a paddle of logical width w (2D draws w + 10)
    const half = (Math.round(w) + 10) / 2, L = Math.max(6, (half - CW + 1) / Math.cos(DROOP) - 1), g = wingGeo(L);
    for (let i = 0; i < 2; i++) { s.wingMesh[i].geometry = g; s.wstrips[i].scale.x = L - 1; s.wstrips[i].position.x = L / 2 - 1; s.pods[i].position.set(L - 3.5, -1, 0); s.arms[i].position.set(3, 0, 1) }
  }
  const skiffs = [makeSkiff(), makeSkiff()];
  for (const s of skiffs) { s.root.visible = false; scene.add(s.root) }

  // ---------- cores: core.glb clones (procedural fallback until it loads) ----------
  const coreFallbackGeo = new THREE.IcosahedronGeometry(1, 3), ringGeo = new THREE.TorusGeometry(1.25, 0.09, 6, 32);
  const cores = [];
  for (let i = 0; i < CORES; i++) {
    const g = new THREE.Group(), spin = new THREE.Group(); g.add(spin);
    const mat = new THREE.MeshStandardMaterial({ color: 0xffb24a, emissive: 0xff8a3a, emissiveIntensity: 1.6, roughness: 0.35, metalness: 0.1 });
    const ball = new THREE.Mesh(coreFallbackGeo, mat); ball.castShadow = true; spin.add(ball);
    const ring = new THREE.Mesh(ringGeo, darkMetal); ring.rotation.x = 1.1; spin.add(ring);
    const ring2 = new THREE.Mesh(ringGeo, darkMetal); ring2.rotation.y = 1.2; spin.add(ring2);
    // v5r10: a white-hot halo round the head, so the core reads brighter than its trail
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, color: 0xffe2b0, opacity: .7 })); halo.scale.setScalar(3.2); halo.renderOrder = 2; g.add(halo);
    // v5r13: a small white-hot heart over the head, so the core is the brightest thing on the field
    const hot = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false, transparent: true, color: 0xfff6e0, opacity: .95 })); hot.scale.setScalar(1.5); hot.renderOrder = 3; g.add(hot);
    g.visible = false; scene.add(g);
    cores.push({ g, spin, mat, halo, glb: null, baseEm: new THREE.Color(0xff8a3a), q: new THREE.Quaternion() });
  }

  // ---------- coins: one InstancedMesh per coin type, filled when its GLB arrives ----------
  const coins = {}, coinReady = {}, bodyObj = {}, bodyReady = {};
  const shipsG = {}, shipReq = {};
  let platURL = '';
  // the breaker platform (index.html PLATFORM.glb): the Blender body replaces the drawn hull and canopy; the wings and engine
  // pods stay procedural, so they still grow with the paddle width (hull upgrades, wide power-ups) around the same 22-unit body
  let platBody = null, platBodyReq = 0;
  function platformBody() {
    if (platBody || platBodyReq || !platURL) return platBody; platBodyReq = 1;
    loader.loadAsync(platURL).then(gl => { const m = gl.scene; m.traverse(o => { if (o.isMesh) o.castShadow = true });
      renderer.compileAsync(m, camera, scene).catch(() => { }).then(() => { platBody = m }) }).catch(() => { });
    return null;
  }
  function shipGLB(k) {
    if (shipsG[k]) return shipsG[k]; if (shipReq[k]) return null;
    shipReq[k] = loader.loadAsync(k === 'platform' ? platURL : base + 'ships/' + k + '.glb').then(gl => {
      const m = gl.scene, box = new THREE.Box3().setFromObject(m), sz = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
      m.position.sub(c); m.traverse(o => { if (o.isMesh) o.castShadow = true });
      // v5r29: the skiff's burn: additive glows at each nozzle exit (white core to cyan, fading), its solid flame cones are gone
      if (k === 'skiff') for (const z of [2.121, -2.121]) for (let i = 0; i < 4; i++) { const f = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: [0xe6f4ff, 0x9cc8ff, 0x5c98ff, 0x4a70ff][i], blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: 0 }));
        f.userData.fl = { x: -1.8, d: .5 * i, b: [.8, 1.05, 1, .85][i], o: [.9, .6, .4, .22][i], i }; f.position.set(-1.76, -.119, z); f.renderOrder = 2; m.add(f) }
      const inner = new THREE.Group(); inner.add(m); inner.rotation.set(Math.PI / 2, 0, 0);
      const g = new THREE.Group(); g.add(inner); g.rotation.z = Math.PI / 2; g.position.z = 4; g.userData.sz = sz;
      renderer.compileAsync(g, camera, scene).catch(() => { }).then(() => { shipsG[k] = g });
    }).catch(() => { });
    return null;
  }

  // ---------- bosses: a giant rock per world (comet fragment, metal world, contact binary, rogue nucleus, gate warden) ----------
  const bossMat = rockMat.clone(); bossMat.onBeforeCompile = rockShader; bossMat.transparent = true;
  const bossGeo = [rockGeo(101, { detail: 3, amp: .3, freq: 1.3, craters: 5, sx: 1.5 }), rockGeo(103, { detail: 3, amp: .14, amp2: .05, freq: 1.1, craters: 4, sx: 1.6 }),
    rockGeo(107, { detail: 3, amp: .12, freq: 1.4, pinch: .62, sx: 2.3 }), rockGeo(109, { detail: 3, amp: .25, freq: 1.6, sx: 1.9, craters: 3 }), rockGeo(113, { detail: 3, amp: .2, amp2: .06, freq: 1.8, craters: 2, sx: 1.4 }),
    // galaxy chapters: the horizon knot (Milky Way core), the Tarantula heart (LMC), the twin warden (Andromeda)
    rockGeo(127, { detail: 3, amp: .22, amp2: .08, freq: 2.1, craters: 1, sx: 1.5 }), rockGeo(131, { detail: 3, amp: .3, freq: 1.2, craters: 0, sx: 1.4 }), rockGeo(137, { detail: 3, amp: .1, freq: 1.5, pinch: .5, sx: 2.4 })];
  const bosses = bossGeo.map(g => { const m = rockMesh(g, 1, bossMat); m.visible = false; return m });
  const BOSSLOOK = [{ s: 'lump', c: '#5a524a', v: '#cfeeff', p: [0, .9, 0, .3, .35, 0] }, { s: 'slab', c: '#8a8e96', v: '#ffd08a', p: [.92, .3, .12, 0, 0, 0] },
    { s: 'comet', c: '#c4927a', v: '#fff4e8', p: [0, .75, 0, .45, .3, 0] }, { s: 'shard', c: '#3e3a44', v: '#9fe0ff', p: [.1, .6, .55, .4, .6, 0] }, { s: 'jagged', c: '#6a5a4e', v: '#ffd08a', p: [.6, .45, .9, 0, 0, .3] },
    { s: 'jagged', c: '#3a2a20', v: '#ffb45a', p: [.2, .55, .9, .2, 0, .5] }, { s: 'lump', c: '#8a4a72', v: '#ffd8f0', p: [0, .5, 0, .3, .7, .4] }, { s: 'comet', c: '#4a4270', v: '#c8bcff', p: [.4, .4, .6, .3, .3, .4] }];
  const bossGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  bossGlow.visible = false; scene.add(bossGlow);

  // ---------- loading ----------
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const base = env.base || 'models/';
  function firstMesh(root) { let m = null; root.updateMatrixWorld(true); root.traverse(o => { if (!m && o.isMesh) m = o }); return m }
  const loads = [];
  loads.push(loader.loadAsync(base + 'core.glb').then(gl => {
    const m = firstMesh(gl.scene); if (!m) return;
    const geo = m.geometry.clone().applyMatrix4(m.matrixWorld); geo.computeBoundingSphere(); const r = geo.boundingSphere.radius || 1; geo.scale(1 / r, 1 / r, 1 / r);
    for (const c of cores) {
      const mat = m.material.clone(); mat.emissiveIntensity = 3; mat.envMapIntensity = 1.2;   // v5r10: brighter head
      c.baseEm.copy(mat.emissive).lerp(new THREE.Color(0xffd08a), .5); mat.emissive.copy(c.baseEm); c.mat = mat;
      c.spin.clear(); const mesh = new THREE.Mesh(geo, mat); mesh.castShadow = true; c.spin.add(mesh); c.glb = mesh;
    }
  }).catch(() => { }));
  for (const k of COIN_KEYS) loads.push(loader.loadAsync(base + 'cosmic/' + PICK[k] + '.glb').then(gl => {
    const m = firstMesh(gl.scene); if (!m) return;
    const geo = m.geometry.clone().applyMatrix4(m.matrixWorld); geo.computeBoundingBox();
    const bb = geo.boundingBox, sz = new THREE.Vector3(); bb.getSize(sz); const ctr = new THREE.Vector3(); bb.getCenter(ctr); geo.translate(-ctr.x, -ctr.y, -ctr.z);
    if (sz.y < sz.z && sz.y < sz.x) geo.rotateX(Math.PI / 2);   // the thin axis becomes z (face toward +z)
    const r = Math.max(sz.x, sz.y, sz.z) / 2; geo.scale(1 / r, 1 / r, 1 / r);
    const mat = m.material.clone(); mat.envMapIntensity = 1.6; mat.emissive = new THREE.Color(0xffffff); mat.emissiveMap = mat.map; mat.emissiveIntensity = 0.35;
    const im = new THREE.InstancedMesh(geo, mat, COINS); im.instanceMatrix.setUsage(THREE.DynamicDrawUsage); im.castShadow = true; im.frustumCulled = false; im.count = 0; im.customDepthMaterial = depthInst;
    scene.add(im); coins[k] = im;
    renderer.compileAsync(im, camera, scene).catch(() => { }).then(() => { coinReady[k] = true });   // compile off the frame, then show
  }).catch(() => { }));
  // GLB hook: a rock kind id -> model url (null = procedural). Models load lazily: useModels() is called per level with
  // only the kinds on that field. A loaded model becomes its own InstancedMesh, fitted to the same 1.5 x 1 x 1 box; its
  // shader is compiled off the frame and only then does that kind switch over, so until then it stays procedural.
  const modelShape = {}, modelReq = {}, TOYFAM = { on: 0 };
  function useModels(map) {
    const out = [];
    for (const [id, url] of Object.entries(map || {})) {
      if (!url || modelReq[id]) { if (modelReq[id]) out.push(modelReq[id]); continue }
      if (!TOYFAM.on && ICEK[id.replace(/#c2?$/, '')]) { out.push(modelReq[id] = Promise.resolve().then(() => iceShards(id.replace('#c', '')))); continue }
      if (/\/toy\//.test(url)) { out.push(modelReq[id] = loader.loadAsync(url).then(gl => toyRock(id, gl)).catch(e => console.error("toyRock", id, e && e.stack))); continue }
      out.push(modelReq[id] = loader.loadAsync(url).then(gl => {
        const m = firstMesh(gl.scene); if (!m || broken) return;
        // positions come quantized (int16, normalized): copy them to floats first, or the node's dequantize scale clamps them to a cube
        // COLOR_0 carries baked ambient occlusion (grey); it darkens crevices under the per-instance colour
        const src = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry, P = src.attributes.position, A = src.attributes.color, f = new Float32Array(P.count * 3), ac = new Float32Array(P.count * 3).fill(1);
        for (let i = 0; i < P.count; i++) { f[i * 3] = P.getX(i); f[i * 3 + 1] = P.getY(i); f[i * 3 + 2] = P.getZ(i); if (A) { ac[i * 3] = A.getX(i); ac[i * 3 + 1] = A.getY(i); ac[i * 3 + 2] = A.getZ(i) } }
        const g0 = new THREE.BufferGeometry(); g0.setAttribute('position', new THREE.BufferAttribute(f, 3)); g0.setAttribute('color', new THREE.BufferAttribute(ac, 3));
        // smooth normals: the models carry their own lumps and craters, flat facets on top of them read as noise at brick size
        const geo = mergeVertices(fitBox(g0.applyMatrix4(m.matrixWorld), 1.5, 1, 1), 1e-4); geo.computeVertexNormals();
        // and lean them half way towards the outward direction of the rock's box, so small dents don't turn into dark pits
        { const P2 = geo.attributes.position, N = geo.attributes.normal, v = new THREE.Vector3(), n = new THREE.Vector3();
          for (let i = 0; i < N.count; i++) { v.set(P2.getX(i) / 2.25, P2.getY(i), P2.getZ(i)).normalize(); n.fromBufferAttribute(N, i).lerp(v, .5).normalize(); N.setXYZ(i, n.x, n.y, n.z) } }
        gl.scene.traverse(o => { if (o.isMesh) { o.geometry.dispose(); for (const mt of [].concat(o.material)) { for (const v of Object.values(mt)) if (v && v.isTexture) v.dispose(); mt.dispose() } } });
        const name = 'glb:' + id, im = rockMesh(geo, CAP, rockMatS, 1); rocks[name] = im; SHAPES.push(name);
        return renderer.compileAsync(im, camera, scene).catch(() => { }).then(() => { modelShape[id] = name; dirty = true });
      }).catch(() => { }));
    }
    return Promise.all(out);
  }
  // a toy rock: every primitive merged into one flat-shaded geometry with its face colours; emissive materials mark aGlow
  // v5r11: the rock family keeps its materials apart: body faces graded (more saturation, value contrast, never near black),
  // bevels a shade lighter than the body (not a pale halo), bands dark gunmetal and truly metallic, rivets bright, gems and
  // crack seams glowing. aMR = metalness, roughness, face kind (0 body, 1 band, 2 rivet, 3 gem, 4 seam, 5 bevel).
  const hsl = {}, gradeC = (c, ds, dl) => { c.getHSL(hsl, THREE.SRGBColorSpace); c.setHSL(hsl.h, Math.min(.9, hsl.s * 1.5 + .18), Math.min(.7, .2 + hsl.l * .42 + (dl || 0)), THREE.SRGBColorSpace); return c };
  const GUN = new THREE.Color('#566272'), RIVET = new THREE.Color('#f4f7fb');   // v5r12: brighter steel bands (gunmetal vanished on dark stone)
  function toyKind(name) { return /tr-frost|tr-acc/.test(name) ? 7 : /tr-metal/.test(name) ? 1 : /tr-gem/.test(name) ? 3 : /tr-crack/.test(name) ? 4 : /tr-edge/.test(name) ? 5 : /tr-body2/.test(name) ? 6 : 0 }
  function rivetMask(src) {                       // small separate metal parts (rivets) vs the bands: components by shared position
    const P = src.attributes.position, n = P.count, par = new Int32Array(n), key = new Map();
    for (let i = 0; i < n; i++) par[i] = i;
    const f = i => { while (par[i] !== i) { par[i] = par[par[i]]; i = par[i] } return i }, u = (a, b) => { a = f(a); b = f(b); if (a !== b) par[a] = b };
    for (let i = 0; i < n; i++) { const k = Math.round(P.getX(i) * 2e3) + ',' + Math.round(P.getY(i) * 2e3) + ',' + Math.round(P.getZ(i) * 2e3), j = key.get(k); if (j == null) key.set(k, i); else u(i, j) }
    const ix = src.index; if (ix) for (let t = 0; t < ix.count; t += 3) { u(ix.getX(t), ix.getX(t + 1)); u(ix.getX(t), ix.getX(t + 2)) } else for (let t = 0; t < n; t += 3) { u(t, t + 1); u(t, t + 2) }
    const bb = new Map(); for (let i = 0; i < n; i++) { const r = f(i); let b = bb.get(r); if (!b) bb.set(r, b = [1e9, 1e9, 1e9, -1e9, -1e9, -1e9]); const x = P.getX(i), y = P.getY(i), z = P.getZ(i); if (x < b[0]) b[0] = x; if (y < b[1]) b[1] = y; if (z < b[2]) b[2] = z; if (x > b[3]) b[3] = x; if (y > b[4]) b[4] = y; if (z > b[5]) b[5] = z }
    src.computeBoundingSphere(); const lim = (src.boundingSphere.radius || 1) * .3, small = new Set();
    for (const [r, b] of bb) if (Math.max(b[3] - b[0], b[4] - b[1], b[5] - b[2]) < lim) small.add(r);
    const m = new Uint8Array(n); for (let i = 0; i < n; i++) m[i] = small.has(f(i)) ? 1 : 0; return m;
  }
  function toyRock(id, gl) {
    if (broken) return; const parts = [], fam = 1; gl.scene.updateMatrixWorld(true);   // v5r11: every toy GLB is the family now (colour in the material); the probe could land after the first load
    let bodyC = null; if (fam) gl.scene.traverse(o => { const mt = o.isMesh && [].concat(o.material)[0]; if (mt && !bodyC && toyKind(mt.name || '') === 0 && mt.color) bodyC = gradeC(mt.color.clone()) });
    let gemC = null, ctr = new THREE.Vector3(), cn = 0;
    gl.scene.traverse(o => { if (!o.isMesh) return; const v = new THREE.Vector3(), P = o.geometry.attributes.position; for (let i = 0; i < P.count; i += 7) { ctr.add(v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld)); cn++ } });
    if (cn) ctr.multiplyScalar(1 / cn);
    gl.scene.traverse(o => { if (!o.isMesh) return; const mt = [].concat(o.material)[0], kd = fam ? toyKind((mt && mt.name) || '') : 0;
      const riv = kd === 1 ? rivetMask(o.geometry) : null, src0 = o.geometry, idx = src0.index;
      const src = idx ? src0.toNonIndexed() : src0, P = src.attributes.position, A = src.attributes.color, n = P.count;
      const em = mt && mt.emissive ? Math.max(mt.emissive.r, mt.emissive.g, mt.emissive.b) * (mt.emissiveIntensity || 1) : 0, base = mt && mt.color ? mt.color : white;
      const f = new Float32Array(n * 3), c = new Float32Array(n * 3), gw = new Float32Array(n).fill(em > .05 && !(fam && (kd === 5 || kd === 0 || kd === 6)) ? 1 : 0), mr = new Float32Array(n * 3), v = new THREE.Vector3(), cc = new THREE.Color();
      let tint = null; if (fam) { if (kd === 0 || kd === 6 || kd === 5) { tint = bodyC ? bodyC.clone() : gradeC(base.clone()); if (kd === 6) tint.multiplyScalar(.82); else if (kd === 5) tint.multiplyScalar(.74) } else if (kd === 3 || kd === 4) { tint = base.clone(); tint.getHSL(hsl, THREE.SRGBColorSpace); tint.setHSL(hsl.h, Math.min(1, hsl.s * 1.2 + .2), kd === 3 ? .56 : .5, THREE.SRGBColorSpace); if (kd === 3) { gemC = tint.clone(); gemC.getHSL(hsl); gemC.setHSL(hsl.h, 1, .42) } } }
      for (let i = 0; i < n; i++) { v.fromBufferAttribute(P, i).applyMatrix4(o.matrixWorld);
        const isRiv = riv && riv[idx ? idx.getX(i) : i];
        if (kd === 1) { v.sub(ctr).multiplyScalar(isRiv ? 1.07 : 1.035).add(ctr) }   // bands and rivets stand a little proud of the stone
        f[i * 3] = v.x; f[i * 3 + 1] = v.y; f[i * 3 + 2] = v.z;
        if (kd === 1) { cc.copy(isRiv ? RIVET : GUN); mr[i * 3] = isRiv ? 1 : .75; mr[i * 3 + 1] = isRiv ? .25 : .34; mr[i * 3 + 2] = isRiv ? 2 : 1 }
        else { const a = A ? .55 + .45 * Math.min(1, (A.getX(i) + A.getY(i) + A.getZ(i)) / 3 * 1.6) : 1; if (tint && (kd === 0 || kd === 6 || kd === 5)) cc.setScalar((kd === 6 ? .82 : kd === 5 ? .74 : 1) * a); else if (tint) cc.copy(tint).multiplyScalar(a); else if (A && fam) cc.setRGB(A.getX(i) * base.r, A.getY(i) * base.g, A.getZ(i) * base.b); else if (A) cc.setRGB(A.getX(i), A.getY(i), A.getZ(i)); else cc.copy(base);
          mr[i * 3] = kd === 3 ? .1 : 0; mr[i * 3 + 1] = kd === 3 ? .18 : kd === 5 ? .85 : .62; mr[i * 3 + 2] = kd === 6 ? 0 : kd }
        c[i * 3] = cc.r; c[i * 3 + 1] = cc.g; c[i * 3 + 2] = cc.b }
      parts.push([f, c, gw, mr]) });
    if (!parts.length) return;
    const N = parts.reduce((a, p) => a + p[2].length, 0), F = new Float32Array(N * 3), Cc = new Float32Array(N * 3), Gw = new Float32Array(N), MR = new Float32Array(N * 3); let o = 0;
    for (const [f, c, gw, mr] of parts) { F.set(f, o * 3); Cc.set(c, o * 3); Gw.set(gw, o); MR.set(mr, o * 3); o += gw.length }
    const g0 = new THREE.BufferGeometry(); g0.setAttribute('position', new THREE.BufferAttribute(F, 3)); g0.setAttribute('color', new THREE.BufferAttribute(Cc, 3)); g0.setAttribute('aGlow', new THREE.BufferAttribute(Gw, 1)); g0.setAttribute('aMR', new THREE.BufferAttribute(MR, 3));
    const geo = fitToy(g0);
    gl.scene.traverse(o => { if (o.isMesh) { o.geometry.dispose(); for (const mt of [].concat(o.material)) mt.dispose() } });
    return addToy(id, geo, 0, fam, gemC, bodyC);
  }
  // aMR per vertex (plain stone when missing); the shader takes the rock's smooth outward normal from its centred position
  // (a 16-attribute limit on many GPUs: instancing already takes five)
  function toyAttrs(geo) {
    const P = geo.attributes.position, n = P.count;
    if (!geo.attributes.aMR) { const a = new Float32Array(n * 3); for (let i = 0; i < n; i++) { a[i * 3 + 1] = .62 } geo.setAttribute('aMR', new THREE.BufferAttribute(a, 3)) }
    return geo;
  }
  function fitToy(g0) {
    g0.computeBoundingBox(); g0.computeBoundingSphere(); const b = g0.boundingBox, c = new THREE.Vector3(), z = new THREE.Vector3(); b.getCenter(c); b.getSize(z);
    const r0 = Math.min(1, Math.max(.7, g0.boundingSphere.radius / 1.12)), k = r0 / Math.max(z.x / 3, z.y / 2, z.z / 2);
    g0.translate(-c.x, -c.y, -c.z); g0.scale(k * Math.min(r0 < .85 ? 1.1 : 1.3, 3 / (z.x * k)), k, k); g0.computeVertexNormals(); g0.computeBoundingSphere(); return g0;
  }
  // v5r7: 1-hit ice as a burst of broken ice shards (the smooth pebble read as a pill or cotton)
  const ICEK = { 'm-water-ice': ['#cfeaf8', '#ffffff', '#5a8eb8'], 'g-lmc-1': ['#e8b4d4', '#fff0fa', '#9a4a7a'] };
  function iceShards(id) {
    const [b, h, d] = ICEK[id].map(x => new THREE.Color(x)), P = [], Cl = [];
    const sp = [[-1.25, .5, .11], [-.62, .66, .12], [.04, .8, .13], [.6, .62, .115], [1.22, .46, .1]];
    sp.forEach(([a, l, w], j) => {
      const g = new THREE.ConeGeometry(w * 5.5, l * 2.6, 5, 1).toNonIndexed(); g.translate(0, l * 1.3, 0);
      const pos = g.attributes.position; g.rotateY(j * 1.3); g.rotateX(((j % 2) - .5) * .5); g.rotateZ(-a * .75); g.translate(0, -.8, 0);
      for (let i = 0; i < pos.count; i++) { P.push(pos.getX(i), pos.getY(i), pos.getZ(i)); const f = ((i / 3) | 0) % 5, c = f % 2 ? b.clone().lerp(d, .35) : b.clone().lerp(h, .5); Cl.push(c.r, c.g, c.b) }
    });
    const g0 = new THREE.BufferGeometry(); g0.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g0.setAttribute('color', new THREE.Float32BufferAttribute(Cl, 3)); g0.setAttribute('aGlow', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3), 1));
    return addToy(id, fitToy(g0), 1);
  }
  function addToy(id, geo, noOl, fam, gemC, bodyC) {
    const name = 'toy:' + id, im = rockMesh(toyAttrs(geo), CAP, toyMat, 0); im.userData.toy = 1; im.userData.gem = gemC || null; im.userData.fam = fam ? 1 : 0; im.userData.body = bodyC || null; if (!noOl) toyOutline(im, geo, fam ? famOlMat : null); if (fam && im.userData.ol) { const ol = im.userData.ol; ol.setColorAt(0, INK); ol.instanceColor.setUsage(THREE.DynamicDrawUsage) } rocks[name] = im; SHAPES.push(name);
    return renderer.compileAsync(im, camera, scene).catch(() => { }).then(() => { modelShape[id] = name; dirty = true });
  }
  // v5r8: one rock style on every stage, read by the hits it takes. 1: a small round sand pebble; 2: a chunky grey stone
  // with a glowing teal band; 3: a large violet crystal cluster with a magenta core in a metal ring. Each tier ~20% larger.
  // Built here, coloured per face (flat facets); aGlow marks the lit parts. Damage draws clean glowing seams (toy shader).
  const TIERBOX = { 1: [.62, .6, .62], 2: [.8, .52, .7], 3: [.9, .94, .9] };
  const TIERK = { 1: 1.3, 2: 1.2, 3: 1.1 };   // v5r10: rocks read ~1.3x larger in play; the wider tiers stop at about a cell, so neighbours never merge   // v5r9: pebble 1x, slab ~1.25x wide and flat, crystal ~1.45x
  function tierGeo(t) {
    const P = [], Cl = [], Gw = [], cA = new THREE.Color(), cB = new THREE.Color(), n = noise3(t * 31 + 5), v = new THREE.Vector3();
    const add = (g0, fn) => { const g = g0.index ? g0.toNonIndexed() : g0, p = g.attributes.position;
      for (let i = 0; i < p.count; i += 3) {
        const cx = (p.getX(i) + p.getX(i + 1) + p.getX(i + 2)) / 3, cy = (p.getY(i) + p.getY(i + 1) + p.getY(i + 2)) / 3, cz = (p.getZ(i) + p.getZ(i + 1) + p.getZ(i + 2)) / 3;
        const [c, gl] = fn(cx, cy, cz, i / 3);
        for (let j = 0; j < 3; j++) { P.push(p.getX(i + j), p.getY(i + j), p.getZ(i + j)); Cl.push(c.r, c.g, c.b); Gw.push(gl) }
      } };
    const lump = (detail, amp, f, sx, sy, sz) => { const g = new THREE.IcosahedronGeometry(1, detail), p = g.attributes.position;
      for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).normalize(); const d = 1 + amp * (n(v.x * f + 3, v.y * f + 1, v.z * f) * 2 - 1); p.setXYZ(i, v.x * d * sx, v.y * d * sy, v.z * d * sz) } return g };
    if (t === 1) {
      const sA = new THREE.Color('#ffd97a'), sB = new THREE.Color('#d98f2e');   // v5r9: honey amber, clearly apart from the slate slab and the violet crystal
      add(lump(1, .08, 1.6, 1.04, .96, 1), (x, y, z) => { const fk = n(x * 5 + 9, y * 5, z * 5) > .7 && y > -.3; return [fk ? cA.set('#fff4d0') : cA.copy(sB).lerp(sA, Math.min(1, Math.max(0, .35 + y * .45 + (n(x * 4, y * 4, z * 4) - .5) * .5))), fk ? .45 : 0] });   // a few lit flecks (they take a special rock's colour)
    } else if (t === 2) {
      const gA = new THREE.Color('#8ea2c4'), gB = new THREE.Color('#3a4766'), band = new THREE.Color('#38d2e6');   // v5r9: blue slate
      add(lump(1, .1, 1.25, 1.35, .62, 1.05), (x, y, z) => { const b = false;   // v5r9: a flat banded slab   // the band is drawn per pixel in the toy shader (vFX.w), so its edges stay straight
        return b ? [cA.copy(band), .7] : [cA.copy(gB).lerp(gA, Math.min(1, Math.max(0, .45 + y * .4 + (n(x * 3, y * 3, z * 3) - .5) * .6))), 0] });
    } else {
      const vA = new THREE.Color('#8a3cf0'), vB = new THREE.Color('#c936b8'), vD = new THREE.Color('#3a1670');
      const up = new THREE.Vector3(0, 1, 0), qq = new THREE.Quaternion();
      const SP = [[0, 1, .05, 1.3, .36], [.62, .78, .12, 1.12, .3], [-.6, .8, -.1, 1.14, .3], [.95, .22, -.25, 1.0, .28], [-.95, .25, .2, 1.0, .28], [.18, .55, .82, .9, .28], [-.22, .5, -.84, .9, .28], [.42, -.62, .35, .8, .26], [-.4, -.65, -.3, .8, .26], [.05, -.9, .1, .7, .24]];
      SP.forEach(([dx, dy, dz, L, r], j) => {
        const g = new THREE.ConeGeometry(r, L, 6, 1).toNonIndexed(); g.translate(0, L / 2, 0); qq.setFromUnitVectors(up, v.set(dx, dy, dz).normalize()); g.applyQuaternion(qq); g.translate(v.x * .16, v.y * .16, v.z * .16);
        add(g, (x, y, z, f) => { const lit = (f % 2 ? .25 : .6) + y * .25; return [cA.copy(j % 2 ? vB : vA).lerp(f % 3 === 0 ? vD : cB.set('#f4e0ff'), f % 3 === 0 ? .55 : Math.max(0, lit) * .22), .16] });
      });
      add(new THREE.IcosahedronGeometry(.46, 0), () => [cA.set('#ff3fd0'), .95]);
      // v5r9: no ring (it read as a shield): the crystal is the spikes and its lit core
    }
    const g0 = new THREE.BufferGeometry(); g0.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g0.setAttribute('color', new THREE.Float32BufferAttribute(Cl, 3)); g0.setAttribute('aGlow', new THREE.Float32BufferAttribute(Gw, 1));
    g0.computeBoundingBox(); const b = g0.boundingBox, c = new THREE.Vector3(), z = new THREE.Vector3(); b.getCenter(c); b.getSize(z);
    const [hx, hy, hz] = TIERBOX[t], k = Math.min(2 * hx / z.x, 2 * hy / z.y, 2 * hz / z.z);
    g0.translate(-c.x, -c.y, -c.z); g0.scale(k, k, k); g0.computeVertexNormals(); g0.computeBoundingSphere(); return g0;
  }
  const TIEROL = { value: .045 };
  const tierOlMat = toyOlMat.clone(); tierOlMat.onBeforeCompile = s => { s.uniforms.uOl = TIEROL; s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uOl;').replace('#include <begin_vertex>', '#include <begin_vertex>\nfloat olK = 1.0;\n#ifdef USE_INSTANCING_COLOR\nolK = 1.0 + 1.0 * step(0.2, dot(instanceColor, vec3(0.333)));\n#endif\ntransformed += normalize(normal) * uOl * olK;') };
  // v5r12: family outlines carry a colour per rock: ink, or the crystal colour (thicker) round a 3-hit crystal rock
  const famOlMat = tierOlMat.clone(); famOlMat.color.set(0xffffff); famOlMat.onBeforeCompile = tierOlMat.onBeforeCompile; const INK = new THREE.Color(0x070b18);
  const tierMesh = {};
  for (const t of [1, 2, 3]) { const geo = toyAttrs(tierGeo(t)), im = rockMesh(geo, CAP, toyMat, 0); im.userData.toy = 1; im.userData.tier = t; toyOutline(im, geo, tierOlMat); rocks['tier' + t] = im; SHAPES.push('tier' + t); tierMesh[t] = im }
  // v5r11: tier-3 rocks carry glowing crystals: a soft additive halo behind each one (a bloom stand-in, no post pass)
  const haloMat = new THREE.MeshBasicMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, opacity: .5 });
  const halos = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), haloMat, CAP); halos.instanceMatrix.setUsage(THREE.DynamicDrawUsage); halos.frustumCulled = false; halos.count = 0; halos.renderOrder = -3;
  halos.setColorAt(0, new THREE.Color()); halos.instanceColor.setUsage(THREE.DynamicDrawUsage); scene.add(halos);
  // accent per tier (seams, glow parts), and per special rock: ore gold, power-up green, volatile red
  const TIERACC = { 1: '#fff0b0', 2: '#38d2e6', 3: '#ff7ae8' }, SPECACC = { v: '#ffc14a', p: '#5ae8b0', c: '#ff4a3a' };
  // which tier model a brick shows (0 = its own model: iron, beacons, the boss)
  const tierOfK = k => k.hp === Infinity || k.max === Infinity || k.k === 'k' || k.k === 'B' || k.k === 'x' ? 0 : Math.max(1, Math.min(3, k.max | 0));
  const TIERLOOK = { 1: { c: '#f2b54a', v: '#ffe08a', p: [0, .8, 0, 0, 0, 0] }, 2: { c: '#5d6f94', v: '#38d2e6', p: [0, .7, 0, 0, 0, 0] }, 3: { c: '#9a5cf0', v: '#ff7ae8', p: [.2, .4, 0, 0, 0, 0] },
    v: { c: '#8f8a84', v: '#ffc14a', p: [0, .7, 0, 0, 0, 0] }, p: { c: '#8f8a84', v: '#5ae8b0', p: [0, .7, 0, 0, 0, 0] }, c: { c: '#8f6a64', v: '#ff4a3a', p: [0, .7, 0, 0, 0, 1] } };
  const TINT = { m: '#bfe0ff', h: '#ffe0b0', s: '#c6ffd6', n: '#dfe2ff', l: '#c8ccd4' }, RULERIM = { m: '#9fe8ff', h: '#ffe2b0', s: '#9ff7ec', n: '#b8c4ff', l: '#c9d6ea' };
  function putTier(im, i, k, t, m, fl, dmg, time, RM) {
    const d = im.userData, sp = SPECACC[k.k], acc = C(sp || TIERACC[t]), tn = TINT[k.k];
    im.setMatrixAt(i, m); im.setColorAt(i, tn ? col.copy(white).lerp(C(tn), .55) : white);
    const pulse = k.k === 'c' ? (RM ? .6 : .6 + .6 * Math.sin(time * 8 + (k.seed || 0))) : k.k === 'p' ? (RM ? .3 : .3 + .3 * Math.sin(time * 5 + (k.seed || 0))) : 0;
    d.pbr.setXYZW(i, 0, .6, fl, 0); d.fx.setXYZW(i, 0, sp ? 1 : 0, pulse, t === 2 ? 1 : 0); d.vein.setXYZ(i, acc.r, acc.g, acc.b); d.dmg.setX(i, dmg);
    const rc = RULERIM[k.k] ? C(RULERIM[k.k]) : sp ? col2.copy(acc).multiplyScalar(.8) : col2.set(0x8a96aa).multiplyScalar(.4); d.rim.setXYZ(i, rc.r, rc.g, rc.b);
  }
  if (env.models) useModels(env.models);
  const ready = Promise.all(loads);
  // compile every material once up front, so the first hit, shatter or second skiff does not hitch
  {
    const hidden = [];
    scene.traverse(o => { if (!o.visible) { hidden.push(o); o.visible = true } });
    for (const s of SHAPES) rocks[s].count = 1; for (const b of bosses) b.count = 1; shards.count = rails.count = 1; dustGeo.setDrawRange(0, 1);
    try { renderer.compile(scene, camera) } catch (e) { broken = true }
    for (const s of SHAPES) rocks[s].count = 0; shards.count = rails.count = 0; dustGeo.setDrawRange(0, 0);
    for (const o of hidden) o.visible = false;
  }

  // ---------- sizing ----------
  let rect = { x: 0, y: 0, w: 1, h: 1 }, last = [0, 0, 1], quality = 0, ema = 16, slowN = 0;
  function resize(FX, FY, SC) {
    last = [FX, FY, SC];
    const phone = Math.min(innerWidth, innerHeight) < 600 || matchMedia('(pointer:coarse)').matches;
    const pr = Math.min(devicePixelRatio || 1, 2, quality ? 1 : 9);   // v5r11: full 2x on phones too (rock edges were upscaled from 1.5x)
    const x = FX - M * SC, y = FY - M * SC, w = (FW + 2 * M) * SC, h = (FH + 2 * M) * SC;
    rect = { x, y, w, h };
    Object.assign(canvas.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px' });
    renderer.setPixelRatio(pr); renderer.setSize(Math.round(w), Math.round(h), false); dustMat.uniforms.uScale.value = SC * pr; dirty = true;
  }

  // ---------- per-frame scratch (no allocations in the loop) ----------
  const m5 = new THREE.Matrix4(), hv = new THREE.Vector3(), hsc = new THREE.Vector3(), m4 = new THREE.Matrix4(), v3 = new THREE.Vector3(), sc3 = new THREE.Vector3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), e3 = new THREE.Euler();
  const col = new THREE.Color(), col2 = new THREE.Color(), white = new THREE.Color(0xffffff), CREAM = new THREE.Color(0xfff1c9), GOLD = new THREE.Color(0xffd27a);
  const colCache = new Map();                    // css colour string -> Color, so the frame never parses strings
  const C = str => { let c = colCache.get(str); if (!c) { c = new THREE.Color(str); colCache.set(str, c) } return c };
  // per-crystal colours, refreshed only when what they depend on changes (crys() builds a new array per call)
  const brickCol = (k, crys) => { const m = k.hp === Infinity; if (k._ck !== k.k || k._ct !== k.tier || k._cm !== m) { const c = crys(k); k._ck = k.k; k._ct = k.tier; k._cm = m; k._c0 = c[0]; k._c1 = c[1] } };
  const qFace = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), TILT);
  const upAxis = new THREE.Vector3(0, COS, Math.sin(TILT)), ax = new THREE.Vector3();
  let time = 0, visible = false, dirty = true, litBy = null, cutN = 0;

  const NOVAC = ['#ffe07a', '#ffb02e', '#ff5ac0'].map(h => new THREE.Color(h));
  function spawnShards(k, cx, cy, c0, c1, RM, big, chip) {
    const F = !chip && k._fx; if (F) { cx = F.x; cy = F.y }   // v5r36: the break's room (index.html fxRoom): 24 px inside the field, below a toast; thrown inward and down there
    const tt = tierOfK(k), r = tt ? TIERLOOK[k.k === 'v' || k.k === 'p' || k.k === 'c' ? k.k : tt] : k.rk || ROCK0, metal = k.hp === Infinity;
    if (!chip) { breakLight.position.set(wx(cx), wy(cy, 14), 14); breakLight.color.set(r.p[2] || r.p[5] ? r.v : c1); breakLight.userData.t = 0 }   // v5r14: only the break lights the field (a chip used to restart the light too)
    const n = chip ? (RM ? 1 : 2) : RM ? 4 : (big ? 16 : 11 + ((k.w | 0) % 3));   // v5r14: a crack stage chips quietly, the break throws more
    const own = k._spr && k._sc ? C(k._sc) : null;   // v5r14: sprite rocks throw shards in their own (the stop's) colour
    for (let j = 0; j < n; j++) {
      let i = S.n < SHARDS ? S.n++ : (Math.random() * SHARDS) | 0;
      const a = (j / n) * Math.PI * 2 + Math.random() * .6, sp = RM ? 30 : (45 + Math.random() * 85) * (big ? 1.4 : 1);
      S.p[i * 3] = cx + Math.cos(a) * k.w * .22; S.p[i * 3 + 1] = cy + Math.sin(a) * k.h * .2; S.p[i * 3 + 2] = 5 + Math.random() * 5;
      S.v[i * 3] = Math.cos(a) * sp * ((cx < 44 || F && F.wl) && Math.cos(a) < 0 || (cx > FW - 44 || F && F.wr) && Math.cos(a) > 0 ? -.6 : 1); S.v[i * 3 + 1] = (F && F.tt ? Math.abs(Math.sin(a)) * .8 + .25 : Math.sin(a)) * sp * .8 + (RM ? 0 : 16); S.v[i * 3 + 2] = (RM ? 20 : 70 + Math.random() * 110) * (F && F.tt ? .15 : 1);   // under a toast the shards stay low (height reads as up on screen); v5r37: and all of them fly downward, so none rises beside the toast
      S.w[i * 3] = (Math.random() - .5) * (RM ? 2 : 16); S.w[i * 3 + 1] = (Math.random() - .5) * (RM ? 2 : 16); S.w[i * 3 + 2] = (Math.random() - .5) * (RM ? 2 : 12);
      S.q[i].setFromEuler(e3.set(Math.random() * 6, Math.random() * 6, Math.random() * 6));
      const sz = (1 + Math.random() * .9) * Math.min(1.3, .55 + k.w / 50) * (big ? 2.2 : chip ? .45 : 1.15), sq = .7 + Math.random() * .5;
      S.s[i * 3] = 3.2 * sz; S.s[i * 3 + 1] = 3.2 * sz * sq; S.s[i * 3 + 2] = 3.2 * sz * (1.6 - sq);
      S.l[i] = S.l0[i] = RM ? .45 : .9 + Math.random() * .6;
      if (k._nv) S.c[i].copy(NOVAC[j % 3]); else { S.c[i].copy(own || C(r.c)); if (j % 3 === 0) S.c[i].lerp(own ? white : C(tt ? r.v : c0), own ? .25 : .35) } S.k[i] = r;   // v5r32: a supernova's rocks break into warm shards (white, gold, magenta), not grey stone
    }
    // dust: v5r37: a few small, quick puffs of added cream and gold light (a hint of the rock's own colour), gone within a quarter
    // second; none for a supernova's rocks (its front, core and shards carry that moment)
    const nd = k._nv ? 0 : chip ? (RM ? 1 : 2) : RM ? 3 : big ? 14 : 7, bright = r.p[4] > .5 || r.p[5] > 0;
    for (let j = 0; j < nd; j++) {
      const i = D.n < DUST ? D.n++ : (Math.random() * DUST) | 0, a = Math.random() * Math.PI * 2, sp = (RM ? 6 : 18 + Math.random() * 46) * (big ? 1.6 : 1);
      D.p[i * 3] = cx + (Math.random() - .5) * k.w * .5; D.p[i * 3 + 1] = cy + (Math.random() - .5) * k.h * .5; D.p[i * 3 + 2] = 6 + Math.random() * 6;
      D.v[i * 3] = Math.cos(a) * sp * (F && (F.wl && Math.cos(a) < 0 || F.wr && Math.cos(a) > 0) ? -.5 : 1); D.v[i * 3 + 1] = (F && F.tt ? Math.abs(Math.sin(a)) : Math.sin(a)) * sp; D.v[i * 3 + 2] = (4 + Math.random() * 18) * (F && F.tt ? .3 : 1);
      D.l[i] = D.l0[i] = RM ? .2 : .16 + Math.random() * .09; D.s0[i] = (big ? 8 : 4.5) + Math.random() * 4;
      const dc = col.copy(j % 2 ? CREAM : GOLD).lerp(own || C(r.c), .15); D.c[i * 4] = dc.r; D.c[i * 4 + 1] = dc.g; D.c[i * 4 + 2] = dc.b; D.c[i * 4 + 3] = bright ? .5 : .38;
    }
    if (metal) S.n = S.n;                         // iron never breaks; kept for unlocked locks
  }
  function stepShards(dt) {
    let w = 0;
    for (let i = 0; i < S.n; i++) {
      S.l[i] -= dt; if (S.l[i] <= 0) continue;
      if (w !== i) {
        for (let a = 0; a < 3; a++) { S.p[w * 3 + a] = S.p[i * 3 + a]; S.v[w * 3 + a] = S.v[i * 3 + a]; S.w[w * 3 + a] = S.w[i * 3 + a]; S.s[w * 3 + a] = S.s[i * 3 + a] }
        S.l[w] = S.l[i]; S.l0[w] = S.l0[i]; S.q[w].copy(S.q[i]); S.c[w].copy(S.c[i]); S.k[w] = S.k[i];
      }
      const o = w * 3;
      S.v[o + 2] -= 520 * dt;
      S.p[o] += S.v[o] * dt; S.p[o + 1] += S.v[o + 1] * dt; S.p[o + 2] += S.v[o + 2] * dt;
      const fl = S.s[o + 2] * .5;
      if (S.p[o + 2] < fl) { S.p[o + 2] = fl; if (S.v[o + 2] < 0) { S.v[o + 2] *= -0.3; S.v[o] *= .65; S.v[o + 1] *= .65; S.w[o] *= .5; S.w[o + 1] *= .5; S.w[o + 2] *= .5 } }
      const wl = Math.hypot(S.w[o], S.w[o + 1], S.w[o + 2]);
      if (wl > 1e-4) { v3.set(S.w[o] / wl, S.w[o + 1] / wl, S.w[o + 2] / wl); q.setFromAxisAngle(v3, wl * dt); S.q[w].premultiply(q) }
      const life = S.l[w] / S.l0[w], k = life < .35 ? life / .35 : 1, r = S.k[w] || ROCK0, p = r.p, d = shards.userData;
      v3.set(wx(S.p[o]), wy(S.p[o + 1], 0), S.p[o + 2]);
      sc3.set(S.s[o] * k, S.s[o + 1] * k, S.s[o + 2] * k);
      m4.compose(v3, S.q[w], sc3); shards.setMatrixAt(w, m4); shards.setColorAt(w, S.c[w]);
      const hot = Math.max(0, life - .6) * 1.2;
      d.pbr.setXYZW(w, p[0], p[1], hot, p[4]); d.fx.setXYZW(w, p[2], p[3], p[5] * .5, w % 7); const vc = C(r.v); d.vein.setXYZ(w, vc.r, vc.g, vc.b);
      w++;
    }
    S.n = w; shards.count = w; flushRock(shards);
    // dust
    let n = 0;
    for (let i = 0; i < D.n; i++) {
      D.l[i] -= dt; if (D.l[i] <= 0) continue;
      if (n !== i) { for (let a = 0; a < 3; a++) { D.p[n * 3 + a] = D.p[i * 3 + a]; D.v[n * 3 + a] = D.v[i * 3 + a] } for (let a = 0; a < 4; a++) D.c[n * 4 + a] = D.c[i * 4 + a]; D.l[n] = D.l[i]; D.l0[n] = D.l0[i]; D.s0[n] = D.s0[i] }
      const o = n * 3, drag = Math.exp(-dt * 2.2); D.v[o] *= drag; D.v[o + 1] *= drag; D.v[o + 2] *= drag;
      D.p[o] += D.v[o] * dt; D.p[o + 1] += D.v[o + 1] * dt; D.p[o + 2] += D.v[o + 2] * dt;
      const u = 1 - D.l[n] / D.l0[n];
      dPos.setXYZ(n, wx(D.p[o]), wy(D.p[o + 1], D.p[o + 2]), D.p[o + 2]);
      dCol.setXYZW(n, D.c[n * 4], D.c[n * 4 + 1], D.c[n * 4 + 2], D.c[n * 4 + 3] * (1 - u) * Math.min(1, u * 8));
      dSz.setX(n, D.s0[n] * (1 + u * 1.1)); n++;
    }
    D.n = n; dustGeo.setDrawRange(0, n); dPos.needsUpdate = dCol.needsUpdate = dSz.needsUpdate = true;
  }

  // ---------- the frame ----------
  function render(G, o) {
    // o: { dt, RM, crys, padW, skin, part, now }
    if (o.idle && !dirty && visible && S.n === 0) return;    // paused, over or a message up: the canvas keeps its last frame
    dirty = false; TONE = o.tone || null;
    const dt = Math.min(.05, o.dt || 0.016), RM = o.RM;
    // adaptive quality: if frames stay slow for ~2 s, drop to pixel ratio 1, then turn the shadow off
    ema += (dt * 1000 - ema) * .05;
    if (!o.hq && quality < 2 && ema > 24) { if (++slowN > 120) { slowN = 0; ema = 16; quality++; if (quality === 1) resize(...last); else { key.castShadow = false; floorShadow.visible = false } } } else slowN = 0;
    time += dt;
    // each stage lights the field its own way: [key colour, key intensity, rim colour, rim intensity]
    RIMU.uRimK.value = o.rimK || 0; if (o.rimC && o.rimC !== RIMU.c0) { RIMU.c0 = o.rimC; RIMU.uRimC.value.copy(C(o.rimC)) }
    if (o.light && o.light !== litBy) { litBy = o.light; key.color.copy(C(o.light[0])); key.intensity = o.light[1]; rim.color.copy(C(o.light[2])); rim.intensity = o.light[3]; hemi.color.copy(C(o.light[0])).lerp(white, .4) }
    if (!visible) { canvas.style.visibility = 'visible'; visible = true }

    // meteoroids
    for (const s of SHAPES) rocks[s].count = 0; halos.count = 0;
    const B = G.boss;
    for (let i = 0; i < G.bricks.length; i++) {
      const k = G.bricks[i];
      if (k.k === 'B') continue;
      if (k.hp <= 0) {
        if (!k._dead) { k._dead = 1; brickCol(k, o.crys); spawnShards(k, k.x + k.w / 2, k.y + k.h / 2, k._c0, k._c1, RM) }
        continue;
      }
      k._dead = 0;
      if (k.flash !== k._pf) { if (k.flash > (k._pf || 0) + 1e-4) { k._ht = time; if (k.hp !== Infinity && k._php != null && k.hp < k._php) { brickCol(k, o.crys); spawnShards(k, k.x + k.w / 2, k.y + k.h / 2, k._c0, k._c1, RM, 0, 1) } } k._pf = k.flash }
      k._php = k.hp;
      if (k._spr) continue;   // v5r13: drawn as a pre-rendered sprite on the 2D layer (index.html sprRock); the shards above still fly
      const dmg = k.max !== Infinity && k.max > 1 ? 1 - k.hp / k.max : 0;
      // toy set: the first hit on a multi-hit rock swaps in its cracked model (same centre and scale)
      let tt = tierOfK(k); const ht = time - (k._ht == null ? -9 : k._ht), r = k.rk || ROCK0;
      // v5r10: the armoured rock family, once it is in (o.toyTier): a tier rock shows its kind's model at its crack stage
      let fam = null; if (tt && o.toyTier && r.id) { const st = k.max - k.hp >= 2 && k.max >= 3 ? 2 : k.max - k.hp >= 1 ? 1 : 0; fam = rocks[modelShape[r.id]] || (st === 2 && rocks[modelShape[r.id + '#c2']]) || (st >= 1 && rocks[modelShape[r.id + '#c']]) || null; /* v5r12: the intact shape at every stage, damage drawn as glowing seams (the cracked meshes read as slices) */ if (fam) tt = 0 }
      const im = fam || (tt ? tierMesh[tt] : (r.id && ((dmg > 0 && rocks[modelShape[r.id + '#c']]) || rocks[modelShape[r.id]])) || rocks[r.s] || rocks.round);
      if (im.count >= CAP) continue;
      const sd0 = k.seed || i * 37 + 1;   // v5r5: every rock its own silhouette: a stretch and a turn from its seed
      const ft = fam ? (k.max >= 3 ? 1.13 : k.max >= 2 ? .99 : .84) : 0;   // v5r11: the family's silhouette grows per tier: small pebble, chunky, crystal-spiked
      let s = (k.h / 2) * 1.2 * (tt ? TIERK[tt] * (1 - dmg * .06) : fam ? ft * (1 - dmg * .04) : (k.max >= 3 && k.max !== Infinity ? 1.1 : 1) * (1 - dmg * .14)), sx = (tt ? s * Math.min(1.12, k.w / (k.h * 1.05)) : (k.w / BW) * s) * (.94 + (sd0 % 5) * .03), sy = s * (.94 + ((sd0 >> 3) % 5) * .03), sz = s;   // v5r8: tier rocks keep their size ladder; a hit only chips a little off
      if (!RM && ht < .3) { const u = ht / .3, d = Math.exp(-u * 4) * Math.sin(u * 18); sx *= 1 + .1 * d; sy *= 1 + .1 * d; sz *= 1 - .18 * d }
      const zc = sz * (r.s === 'slab' || r.s === 'debris' ? .85 : 1);
      v3.set(wx(k.x + k.w / 2), wy(k.y + k.h / 2, zc), zc);
      const seed = k.seed || 0, spd = RM ? 0 : (.25 + (seed % 7) * .06) * (seed % 2 ? 1 : -1);
      if (im.userData.toy) e3.set(.3 + (RM ? 0 : Math.sin(time * .6 + seed) * .12), ((seed % 11) - 5) * .1 + time * spd * .7, ((seed % 9) - 4) * .03); else e3.set((seed % 13) * .48 + time * spd, ((seed % 11) - 5) * .06, ((seed % 9) - 4) * .03 + (RM ? 0 : Math.sin(time * .5 + seed) * .03));   // v5r7: toy rocks face the camera like their sprites and turn on their own vertical axis
      q.setFromEuler(e3); sc3.set(sx, sy, sz); m4.compose(v3, q, sc3);
      const fl = (k.flash > 0 ? (k._nv ? .5 : 1.4) * Math.min(1, k.flash / .12) : 0) + (k.wf > 0 ? 1.8 * Math.pow(Math.min(1, k.wf / .14), 2) : 0),   /* v5r37: k.wf = the Supernova front crossing it: white, no tint; v5r38: fading (squared) over .14 s, so the flash runs outward with the front, and a wave rock's own hit flash is light */
        pulse = r.p[5] ? r.p[5] * (RM ? .5 : .35 + .35 * Math.sin(time * (k.k === 'k' ? 3 : 5) + seed)) : 0;
      if (fam && k.max >= 3 && halos.count < CAP) {   // the crystal glow sits on the floor behind the rock, so it rims the silhouette
        hv.set(wx(k.x + k.w / 2), wy(k.y + k.h / 2, 1), 1); const hs = s * (3.0 + (RM ? 0 : .25 * Math.sin(time * 2.2 + seed))); hsc.set(hs * 1.15, hs, 1); m5.compose(hv, qFace, hsc);
        halos.setMatrixAt(halos.count, m5); halos.setColorAt(halos.count++, TONE && /[123]/.test(k.k) ? C(TONE.c) : im.userData.gem || C('#ffb24a'));
      }
      if (tt) putTier(im, im.count++, k, tt, m4, fl, dmg, time, RM); else putRock(im, im.count++, k, m4, fl + (k.hp === Infinity ? 0 : .02), pulse, im.userData.toy && !im.userData.fam ? 0 : dmg);
    }
    for (const s of SHAPES) flushRock(rocks[s]); halos.instanceMatrix.needsUpdate = true; if (halos.instanceColor) halos.instanceColor.needsUpdate = true;
    rowN = 0;
    if (o.move === 'belt') {
      for (let i = 0; i < G.bricks.length; i++) {
        const k = G.bricks[i]; if (k.k === 'B' || k.bx == null || k.hp <= 0) continue;
        let r = 0; while (r < rowN && rowY[r] !== k.by) r++;
        if (r === rowN) { if (rowN >= 24) continue; rowN++; rowY[r] = k.by; rowL[r] = 1e9; rowR[r] = -1e9 }
        if (k.x < rowL[r]) rowL[r] = k.x; if (k.x + k.w > rowR[r]) rowR[r] = k.x + k.w;
      }
      for (let r = 0; r < rowN; r++) {
        v3.set(wx((rowL[r] + rowR[r]) / 2), wy(rowY[r] + BH / 2, .6), 0);
        q.identity(); v3.z = -2; sc3.set(rowR[r] - rowL[r] + 10, 12, .5); m4.compose(v3, q, sc3); rails.setMatrixAt(r, m4);
      }
    }
    rails.count = 0; rails.instanceMatrix.needsUpdate = true;   // v5r7: no lane lines (they read as wires); the row's motion shows the lane
    if (B && B.hp <= 0 && !B._dead) { B._dead = 1; const bk = { rk: BOSSLOOK[o.bossW || 0], w: B.w, h: B.h }; spawnShards(bk, B.x + B.w / 2, B.y + B.h / 2, '#fff1d0', '#ff7a2f', RM, 1); spawnShards(bk, B.x + B.w / 2 - 20, B.y + B.h / 2, '#fff1d0', '#ff7a2f', RM, 1) }
    if (G.cut && G.cut.n !== cutN) { cutN = G.cut.n; for (let i = 0; i < S.n; i++) if (S.p[i * 3 + 1] - S.p[i * 3 + 2] * .6 < G.cut.y) S.l[i] = Math.min(S.l[i], .1); for (let i = 0; i < D.n; i++) if (D.p[i * 3 + 1] - D.p[i * 3 + 2] * .6 < G.cut.y) D.l[i] = Math.min(D.l[i], .08) }   // v5r37: a new toast clears the debris in its band (index.html toastClear)
    if (G.cutL) { const y = G.cutL; for (let i = 0; i < S.n; i++) if (S.l[i] > .1 && S.p[i * 3 + 1] - S.p[i * 3 + 2] * .6 < y) S.l[i] = .1; for (let i = 0; i < D.n; i++) if (D.l[i] > .08 && D.p[i * 3 + 1] - D.p[i * 3 + 2] * .6 < y) D.l[i] = .08 }   // v5r38: and while it is up, so nothing flies up beside it
    stepShards(dt);

    // boss: one giant body per world
    const bw = o.bossW || 0;
    for (let i = 0; i < bosses.length; i++) bosses[i].visible = false; bossGlow.visible = false;
    if (B && B.hp > 0) {
      const im = bosses[bw] || bosses[0], r = BOSSLOOK[bw] || BOSSLOOK[0];
      if (B.flash !== B._pf) { if (B.flash > (B._pf || 0) + 1e-4) B._ht = time; B._pf = B.flash }
      const ht = time - (B._ht == null ? -9 : B._ht), sh = !RM && ht < .25 ? Math.exp(-ht * 14) * 2.2 : 0;
      const s = B.h * .8, zc = s + 4;
      v3.set(wx(B.x + B.w / 2) + sh * Math.sin(time * 90), wy(B.y + B.h / 2, zc), zc);
      e3.set(RM ? .4 : time * .22, RM ? 0 : Math.sin(time * .3) * .25, bw === 2 ? (RM ? 0 : Math.sin(time * .4) * .2) : 0);
      q.setFromEuler(e3); sc3.set(s * B.w / 92 * 1.05, s, s); m4.compose(v3, q, sc3);
      im.count = 1; im.visible = true;
      putRock(im, 0, { rk: r, lock: B.lock, seed: 3 }, m4, B.flash > 0 ? 1.2 * Math.min(1, B.flash / .12) : 0, r.p[5] ? r.p[5] * (RM ? .5 : .5 + .4 * Math.sin(time * 2.2)) : 0);
      flushRock(im); bossMat.opacity = B.fade > 0 ? .2 : 1;
      bossGlow.visible = true; bossGlow.material.color.copy(C(o.glowCol || '#ff7a2f')); bossGlow.position.set(v3.x, v3.y + 4, 1); bossGlow.scale.set(B.w * 1.8, B.w * 1.3, 1); bossGlow.material.opacity = B.fade > 0 ? .15 : .45;
    }

    // skiffs
    for (let i = 0; i < 2; i++) {
      const s = skiffs[i], p = G.pads[i];
      if (!p) { s.root.visible = false; if (s.trail) for (const t of s.trail) t.visible = false; continue }
      s.root.visible = true;
      const w = o.padW(p);
      if (Math.round(w) !== s.w) {
        s.w = Math.round(w); fitSkiff(s, w);
      }
      if (o.plat) platURL = o.plat;
      // the default skiff becomes the new platform model (index.html PLATFORM.glb) as soon as that file exists
      // v5r3: the skiff is a GLB of the toy ship set too (models/ships/skiff.glb, nose +x like the rest); the platform only as a fallback name
      const shp = i === 0 ? (o.ship || 'skiff') : 'skiff';
      if (s.shp !== shp) {
        s.shp = shp; const B = SHIPLOOK[shp] || SHIPLOOK.skiff; s.hull.scale.set(1, B.by, B.bz);
        for (const pd of s.pods) pd.scale.setScalar(B.pod); s.wings.forEach((wg, j) => { wg.rotation.y = (j ? 1 : -1) * B.droop });
        s.drill.visible = shp === 'miner'; s.blade.visible = shp === 'cutter';
        if (s.glb) { s.root.remove(s.glb); s.glb = null }
      }
      // hangar ships have their own GLB (models/ships/<id>.glb, nose along +x, y up): it replaces the drawn skiff once loaded
      if (shp === 'platform') { if (!s.pb) { const B = platformBody(); if (B) { s.pb = B.clone(); s.body.add(s.pb) } } }
      else if (s.pb) { s.body.remove(s.pb); s.pb = null }
      s.hull.visible = s.canopy.visible = s.strip.visible = !s.pb;
      if (shp !== 'platform' && !s.glb) { const G0 = shipGLB(shp); if (G0) { s.glb = G0.clone(); s.glb.userData.sz = G0.userData.sz; s.root.add(s.glb); s.gw = 0 } }
      s.body.visible = !s.glb;
      if (s.glb && s.gw !== s.w) { s.gw = s.w; s.glb.scale.setScalar((s.w + 10) / s.glb.userData.sz.z) }
      if (s.drill.visible && !RM) s.drill.rotation.y += dt * 9;
      const sk = i ? o.skin2 : o.skin, skey = sk.id + (p.stun > 0 ? 's' : '');
      if (s.skin !== skey) {
        s.skin = skey; s.top.color.set(sk.body[0]); s.side.color.set(sk.body[1]); s.deckMat.color.set(sk.body[0]).lerp(white, .3);
        s.stripMat.emissive.copy(C(p.stun > 0 ? '#9aa1ad' : sk.top));
      }
      // velocity from the logical position (the physics owns x)
      if (s.px == null) s.px = p.x;
      const v = (p.x - s.px) / Math.max(dt, 1e-3); s.px = p.x;
      s.vx += (v - s.vx) * Math.min(1, dt * 14);
      if ((p.hit || 0) > s.prevHit + 1e-4) {
        s.hitT = 0;
        let bx = p.x, by = p.y, bd = 1e9;
        for (const b of G.balls) { const d = (b.x - p.x) ** 2 + (b.y - p.y) ** 2; if (d < bd) { bd = d; bx = b.x; by = b.y } }
        hitLight.position.set(wx(bx), wy(by, 10), 10); hitLight.userData.t = 0;
      }
      s.prevHit = p.hit || 0; s.hitT += dt;
      const dir = p.dir || 1, hov = 3 + (RM ? 0 : Math.sin(time * 2.4 + i * 2) * .8);
      let sqz = 1, sqx = 1;
      if (s.hitT < .22) { const u = s.hitT / .22; const e = RM ? 0 : Math.exp(-u * 3.5) * Math.cos(u * 9); sqz = 1 - .28 * e; sqx = 1 + .06 * e }
      const topZ = hov + 6.6 * sqz;
      s.root.position.set(wx(p.x), wy(p.y, topZ), hov);
      const bank = RM ? 0 : Math.max(-.42, Math.min(.42, s.vx / 900));
      s.root.rotation.set(0, bank * dir, (dir < 0 ? Math.PI : 0) - (RM ? 0 : Math.max(-.08, Math.min(.08, s.vx / 5000))));
      s.body.scale.set(sqx, 1, sqz);
      // thrusters brighten with speed; hit flashes the strip
      const spd = Math.min(1, Math.abs(s.vx) / 500), thr = i === 0 ? (o.part.thr | 0) : 0;
      const fl = (RM ? 9 : 8 + Math.sin(time * 30 + i) * .8) * (1 + thr * .18) * (.75 + spd * .9);
      for (const f of s.flames) { f.scale.set(fl, fl * 1.5, 1); f.material.opacity = .55 + spd * .45 }
      if (s.glb) { if (s.gfl !== s.glb) { s.gfl = s.glb; s.gf = []; s.glb.traverse(o => { if (o.userData.fl) s.gf.push(o) }) }
        const k = Math.min(1.3, (.7 + spd * .5) * (1 + thr * .08));
        for (const f of s.gf) { const u = f.userData.fl, w = RM ? 1 : 1 + .1 * Math.sin(time * 41 + u.i * 1.9 + i) + .05 * Math.sin(time * 23 + u.i); f.material.opacity = Math.min(1, u.o * k); f.position.x = u.x - u.d * (.6 + .4 * k) * w; f.scale.setScalar(u.b * (.6 + .4 * k) * w) } }
      // v5r8: an engine trail: soft glows that hang back from each nozzle (they lag when the ship slides), never with reduced motion
      if (!s.trail) { s.trail = []; s.hist = [[], []]; for (let j = 0; j < 12; j++) { const t = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true, color: 0x6a9cff })); t.renderOrder = 1; scene.add(t); s.trail.push(t) } }
      for (let e = 0; e < 2; e++) {
        const h = s.hist[e]; s.flames[e].getWorldPosition(v3); h.unshift(v3.x, v3.y, v3.z); if (h.length > 60) h.length = 60;
        for (let j = 0; j < 6; j++) { const t = s.trail[e * 6 + j], k3 = (j + 1) * 6; if (RM || h.length < k3 + 3) { t.visible = false; continue }
          t.visible = true; t.position.set(h[k3], h[k3 + 1] - (j + 1) * 2.2, h[k3 + 2] - 1); const sc = fl * (1.1 - j * .14); t.scale.set(sc, sc * 1.4, 1); t.material.opacity = (.75 - j * .11) * (.75 + spd * .5) }
      }
      s.nozMat.emissiveIntensity = 1.2 + spd * 2.5;
      const hk = s.hitT < .14 ? 1 - s.hitT / .14 : 0;
      s.stripMat.emissiveIntensity = 2.2 + hk * 6;
      if (hk > 0) s.stripMat.emissive.copy(white); else s.stripMat.emissive.copy(C(p.stun > 0 ? '#9aa1ad' : sk.top));
      const cra = i === 0 ? (o.part.cra | 0) : 0;
      s.arms[0].visible = s.arms[1].visible = cra > 0; if (cra) { const sc = .8 + cra * .2; s.arms[0].scale.setScalar(sc); s.arms[1].scale.setScalar(sc) }
      const surge = i === 0 && G.surge > 0;
      s.top.emissive.set(surge ? 0x4fd6c8 : 0x000000); s.top.emissiveIntensity = surge ? .35 + (RM ? 0 : .15 * Math.sin(time * 8)) : 0;
    }
    breakLight.userData.t += dt; { const u = breakLight.userData.t / .26; breakLight.intensity = u < 1 ? (1 - u) * (1 - u) * (RM ? 140 : 520) : 0 }
    if (hitLight.userData.t != null) { hitLight.userData.t += dt; const u = hitLight.userData.t / .18; hitLight.intensity = u < 1 ? (1 - u) * (RM ? 120 : 420) : 0 }

    // cores
    let li = 0;
    for (let i = 0; i < CORES; i++) {
      const c = cores[i], b = G.balls[i];
      if (!b) { c.g.visible = false; continue }
      c.g.visible = true;
      const out = b.y > FH ? (b.y - FH) / 20 : b.y < 0 ? -b.y / 20 : 0;   // leaving the field: shrink to nothing by the cut-off
      if (out >= 1) { c.g.visible = false; continue }
      const R = b.r * 3.1 * (1 - out), z = b.r + 4;   // v5r19: about 1.3x larger again   // v5r13: 1.5x the v5r10 head (the hitbox is unchanged)
      c.g.position.set(wx(b.x), wy(b.y, z), z); c.g.scale.setScalar(R);
      const sp = Math.hypot(b.vx || 0, b.vy || 0);
      if (sp > 1 && !RM) { ax.set(b.vy / sp, b.vx / sp, 0); q.setFromAxisAngle(ax, sp / R * dt * .5); c.q.premultiply(q) }
      else if (!RM) { q.setFromAxisAngle(upAxis, dt * 1.2); c.q.premultiply(q) }
      c.spin.quaternion.copy(c.q);
      const tint = b.moon != null && !b.split ? 0xe8c06a : G.fx.pow > 0 ? 0xf2a33a : (G.fx.fire > 0 || G.fx.lane > 0) ? 0xff3d1f : G.od > 0 ? 0x2fd8cc : o.coreTint ? parseInt(o.coreTint.slice(1), 16) : null;
      if (tint != null) c.mat.emissive.set(tint); else c.mat.emissive.copy(c.baseEm);
      c.halo.material.color.set(tint != null ? tint : 0xffe2b0).lerp(white, .45);
      if (li < 3 && (b.main || li === 0)) {
        const L = coreLights[li++]; L.position.set(wx(b.x), wy(b.y, z + 10), z + 10);
        L.color.set(tint != null ? tint : 0xffa24a); L.intensity = (b.moon != null ? 90 : 220) * (1 - out);
      }
    }
    for (; li < 3; li++) coreLights[li].intensity = 0;

    // coins
    for (const k in coins) coins[k].count = 0;
    for (let i = 0; i < G.drops.length && !o.flatDrops; i++) {   // v5r31: falling charges are flat 2D badges (index.html); a spinning coin read edge-on as a pin
      const d = G.drops[i], im = coins[d.k]; if (!im || im.count >= COINS) continue;
      const z = 12;
      v3.set(wx(d.x), wy(d.y, z), z);
      if (RM || d.k === 'rug') q.copy(qFace); else { q2.setFromAxisAngle(upAxis, d.spin || 0); q.copy(q2).multiply(qFace) }
      sc3.setScalar(10.5); m4.compose(v3, q, sc3); im.setMatrixAt(im.count++, m4);
    }
    for (const k in coins) coins[k].instanceMatrix.needsUpdate = true;

    // gravity bodies (black hole, stars, pulsar): the cosmic GLB turning slowly, with a thin ring at the edge of its field
    for (const k in bodyObj) bodyObj[k].visible = false;
    if (G.bodies && o.body3d) for (let i = 0; i < G.bodies.length; i++) {   // v5r9: off by default; the body is a dark, blurred 2D layer far behind the rocks
      const b = G.bodies[i], key = b.id + ':' + i; let ob = bodyObj[key];
      if (!ob) {
        ob = bodyObj[key] = new THREE.Group(); scene.add(ob);
        const ring = new THREE.Mesh(new THREE.TorusGeometry(1, .01, 6, 120), new THREE.MeshBasicMaterial({ color: new THREE.Color(b.col), transparent: true, opacity: .22, depthWrite: false }));
        ob.add(ring); ob.userData.ring = ring;
        loader.loadAsync(base + 'cosmic/' + b.id + '.glb').then(gl => {
          const m = gl.scene, box = new THREE.Box3().setFromObject(m), sz = box.getSize(new THREE.Vector3()), c = box.getCenter(new THREE.Vector3());
          m.position.sub(c); m.traverse(o => { if (o.isMesh) for (const mt of [].concat(o.material)) { if (mt.color) mt.color.multiplyScalar(.6); if (mt.emissiveIntensity != null) mt.emissiveIntensity *= .5 } });   // v5r5: the body sits back, the rocks lead
          const piv = new THREE.Group(); piv.add(m); piv.userData.k = 2 / (Math.max(sz.x, sz.y, sz.z) || 1); ob.add(piv); ob.userData.m = piv;
          renderer.compileAsync(piv, camera, scene).catch(() => { }).then(() => { bodyReady[b.id] = true });
        }).catch(() => { });
      }
      ob.visible = true; const z = b.r * .6; ob.position.set(wx(b.x), wy(b.y, z), z);
      ob.userData.ring.scale.setScalar(b.R); ob.userData.ring.position.set(0, (z - 1) * TAN, -z + 1);
      const m = ob.userData.m; if (m) { m.visible = !!bodyReady[b.id]; m.scale.setScalar(m.userData.k * b.r * 1.7); if (!RM) m.rotation.y += dt * (b.k === 'pulsar' ? 2.2 : .35) }
    }

    renderer.render(scene, camera);
    if (broken) throw new Error('shader compile failed');
  }
  function hide() { if (visible) { dirty = true; canvas.style.visibility = 'hidden'; visible = false; S.n = 0; shards.count = 0; D.n = 0; dustGeo.setDrawRange(0, 0); for (const s of skiffs) { s.px = null; s.w = 0 } } }
  // rock material kit hook (art/rocks/kit.json, optional): when the stylised rock art lands it can tune or turn off the in-code look
  // { toon: 0..1, tint: 0..1, outline: 0..0.2, models: { <rock id>: 'models/rocks/<id>.glb' } }. Missing keys keep the defaults.
  function setRockKit(kit) {
    if (!kit) return; if (kit.toon != null) RIMU.uToon.value = +kit.toon; if (kit.tint != null) RIMU.uTint.value = +kit.tint;
    if (kit.outline != null) RIMU.uOl.value = +kit.outline;
    if (kit.models) useModels(kit.models); dirty = true;
  }
  return { renderer, scene, camera, render, resize, hide, ready, coinReady, bodyReady, useModels, modelShape, setRockKit, setToyFam: v => { TOYFAM.on = v ? 1 : 0 }, get rect() { return rect }, _dbg: () => Object.keys(rocks).filter(k => rocks[k].count).map(k => [k, rocks[k].userData.fam, rocks[k].count, TONE && TONE.b]) };
}
