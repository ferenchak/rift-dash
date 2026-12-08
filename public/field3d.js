// Rift Breaker: the play field in 3D (three.js r187).
// The 2D simulation in index.html stays the source of truth. This module only reads the game
// state each frame and draws it: crystals, the skiff, cores, coins, the boss standee and shards.
// Camera: orthographic, tilted back by TILT so tops and front faces show, mapped so that a point
// at logical (x, y) and height z lands on exactly the same screen pixel as the 2D drawing.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const TILT = 30 * Math.PI / 180, TAN = Math.tan(TILT), COS = Math.cos(TILT);
const M = 30;                                   // margin around the field, in logical units
const CAP = 320, SHARDS = 200, CORES = 14, COINS = 24;
const COIN_KEYS = ['bit', 'eth', 'sol', 'pup', 'usd', 'cat', 'rug'];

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
  scene.add(new THREE.HemisphereLight(0xd6e4ff, 0x1a0f0a, 0.45));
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

  // ---------- crystals: faceted hex prisms, one InstancedMesh, colour + inner glow per instance ----------
  const BW = FW / 11 - 4, BH = 18, GH = 7;      // standard crystal size and height
  // a cut gem: hex outline walls up to a girdle, then six crown facets up to a small table.
  // Vertex colour darkens toward the base so every crystal keeps the 2D light-to-dark read.
  function gemGeo(w, h, H, c) {
    const a = w / 2, b = h / 2, g = H * 0.42, ta = a - Math.min(7, a * .5), tb = b * 0.38, tc = c * .7;
    const P = [[-a, 0], [-a + c, b], [a - c, b], [a, 0], [a - c, -b], [-a + c, -b]];
    const T = [[-ta, 0], [-ta + tc, tb], [ta - tc, tb], [ta, 0], [ta - tc, -tb], [-ta + tc, -tb]];
    const pos = [], colr = [], O = new THREE.Vector3(0, 0, H * .3), A = new THREE.Vector3(), B2 = new THREE.Vector3(), C = new THREE.Vector3(), n = new THREE.Vector3(), d = new THREE.Vector3();
    const tri = (p1, s1, p2, s2, p3, s3) => {
      A.set(...p1); B2.set(...p2); C.set(...p3); n.subVectors(B2, A).cross(d.subVectors(C, A)); d.copy(A).add(B2).add(C).multiplyScalar(1 / 3).sub(O);
      if (n.dot(d) < 0) { pos.push(...p1, ...p3, ...p2); colr.push(s1, s1, s1, s3, s3, s3, s2, s2, s2) } else { pos.push(...p1, ...p2, ...p3); colr.push(s1, s1, s1, s2, s2, s2, s3, s3, s3) }
    };
    for (let i = 0; i < 6; i++) {
      const j = (i + 1) % 6, b0 = [...P[i], 0], b1 = [...P[j], 0], g0 = [...P[i], g], g1 = [...P[j], g], t0 = [...T[i], H], t1 = [...T[j], H];
      tri(b0, .5, b1, .5, g1, .78); tri(b0, .5, g1, .78, g0, .78);
      tri(g0, .8, g1, .8, t1, 1); tri(g0, .8, t1, 1, t0, 1);
      tri([0, 0, H], 1.08, t0, 1, t1, 1);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); geo.setAttribute('color', new THREE.Float32BufferAttribute(colr, 3));
    geo.computeVertexNormals(); return geo;
  }
  const crystalGeo = gemGeo(BW, BH, GH, 5.5);
  const glowAttr = new THREE.InstancedBufferAttribute(new Float32Array(CAP), 1);
  crystalGeo.setAttribute('aGlow', glowAttr);
  const crystalMat = new THREE.MeshPhysicalMaterial({ color: 0xffffff, vertexColors: true, roughness: 0.34, metalness: 0.0, clearcoat: 0.5, clearcoatRoughness: 0.12, flatShading: true, emissive: 0xffffff, envMapIntensity: 0.55 });
  const glowShader = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute float aGlow;\nvarying float vGlow;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGlow = aGlow;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vGlow;')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n float fres = pow(1.0 - saturate(abs(normal.z)), 2.0);\n totalEmissiveRadiance = vColor.rgb * (vGlow + 0.55 * fres) + vec3(max(vGlow - 1.0, 0.0));');
  };
  crystalMat.onBeforeCompile = glowShader;
  const crystals = new THREE.InstancedMesh(crystalGeo, crystalMat, CAP);
  crystals.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  crystals.castShadow = true; crystals.frustumCulled = false; crystals.count = 0;
  crystals.setColorAt(0, new THREE.Color()); crystals.instanceColor.setUsage(THREE.DynamicDrawUsage);
  scene.add(crystals);
  // The shadow pass shares one depth material between all casters; switching between instanced (with and
  // without instance colour) and plain meshes makes three rebuild its program state every draw. One depth
  // material per variant keeps each program stable.
  const depthInstC = new THREE.MeshDepthMaterial(), depthInst = new THREE.MeshDepthMaterial();
  crystals.customDepthMaterial = depthInstC;

  // belt rails: a dark track under each moving row, so the row reads as one carriage
  const railGeo = new THREE.BoxGeometry(1, 1, 1); railGeo.translate(0, 0, .5);
  const railMat = new THREE.MeshStandardMaterial({ color: 0x232a35, metalness: 0.8, roughness: 0.35, emissive: 0x4fd6c8, emissiveIntensity: 0.06 });
  const rails = new THREE.InstancedMesh(railGeo, railMat, 24); rails.instanceMatrix.setUsage(THREE.DynamicDrawUsage); rails.frustumCulled = false; rails.count = 0; rails.receiveShadow = true;
  scene.add(rails);
  const rowL = new Float32Array(24), rowR = new Float32Array(24), rowY = new Float32Array(24); let rowN = 0;
  // indestructible crystals read as dark forged metal
  const metalGeo = gemGeo(BW, BH, GH + 1, 3);
  const metalMat = new THREE.MeshStandardMaterial({ color: 0x5a6472, vertexColors: true, metalness: 0.9, roughness: 0.32, flatShading: true, envMapIntensity: 1.2 });
  const metals = new THREE.InstancedMesh(metalGeo, metalMat, 160);
  metals.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  metals.castShadow = true; metals.frustumCulled = false; metals.count = 0; metals.customDepthMaterial = depthInst;
  scene.add(metals);

  // ---------- shards: pooled rigid pieces that tumble, bounce on the floor and shrink away ----------
  const shardGeo = new THREE.OctahedronGeometry(1, 0); shardGeo.scale(1, 0.62, 1.35);
  const shardMat = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.12, metalness: 0.05, clearcoat: 1, flatShading: true, emissive: 0xffffff, emissiveIntensity: 0.5 });
  const shardGlow = new THREE.InstancedBufferAttribute(new Float32Array(SHARDS), 1);
  shardGeo.setAttribute('aGlow', shardGlow);
  shardMat.onBeforeCompile = glowShader;
  const shards = new THREE.InstancedMesh(shardGeo, shardMat, SHARDS);
  shards.instanceMatrix.setUsage(THREE.DynamicDrawUsage); shards.castShadow = true; shards.frustumCulled = false; shards.count = 0;
  shards.setColorAt(0, new THREE.Color()); shards.instanceColor.setUsage(THREE.DynamicDrawUsage); shards.customDepthMaterial = depthInstC;
  scene.add(shards);
  const S = { n: 0, p: new Float32Array(SHARDS * 3), v: new Float32Array(SHARDS * 3), q: [], w: new Float32Array(SHARDS * 3), l: new Float32Array(SHARDS), l0: new Float32Array(SHARDS), s: new Float32Array(SHARDS * 3), c: [] };
  for (let i = 0; i < SHARDS; i++) { S.q.push(new THREE.Quaternion()); S.c.push(new THREE.Color()) }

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
    return { root, body, hull, top, side, deckMat, strip, stripMat, nozMat, wings, wingMesh, wstrips, pods, nozz, flames, arms, armMat, px: null, vx: 0, hitT: 9, prevHit: 0, w: 0, skin: '' };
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
    g.visible = false; scene.add(g);
    cores.push({ g, spin, mat, glb: null, baseEm: new THREE.Color(0xff8a3a), q: new THREE.Quaternion() });
  }

  // ---------- coins: one InstancedMesh per coin type, filled when its GLB arrives ----------
  const coins = {}, coinReady = {};

  // ---------- boss standee: the 2D boss render on an upright card that casts a shadow ----------
  const bossMat = new THREE.MeshStandardMaterial({ transparent: true, alphaTest: 0.08, roughness: 0.6, metalness: 0, emissive: 0xffffff, emissiveIntensity: 0.55, side: THREE.DoubleSide });
  const boss = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), bossMat);
  boss.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, alphaTest: 0.3 });
  boss.castShadow = true; boss.visible = false; boss.rotation.x = TILT; scene.add(boss);
  const bossGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true }));
  bossGlow.visible = false; scene.add(bossGlow);
  let bossImg = null;

  // ---------- loading ----------
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const base = env.base || 'models/';
  function firstMesh(root) { let m = null; root.updateMatrixWorld(true); root.traverse(o => { if (!m && o.isMesh) m = o }); return m }
  const loads = [];
  loads.push(loader.loadAsync(base + 'core.glb').then(gl => {
    const m = firstMesh(gl.scene); if (!m) return;
    const geo = m.geometry.clone().applyMatrix4(m.matrixWorld); geo.computeBoundingSphere(); const r = geo.boundingSphere.radius || 1; geo.scale(1 / r, 1 / r, 1 / r);
    for (const c of cores) {
      const mat = m.material.clone(); mat.emissiveIntensity = 1.4; mat.envMapIntensity = 1;
      c.baseEm.copy(mat.emissive); c.mat = mat;
      c.spin.clear(); const mesh = new THREE.Mesh(geo, mat); mesh.castShadow = true; c.spin.add(mesh); c.glb = mesh;
    }
  }).catch(() => { }));
  for (const k of COIN_KEYS) loads.push(loader.loadAsync(base + 'coin-' + k + '.glb').then(gl => {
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
  const ready = Promise.all(loads);
  // compile every material once up front, so the first hit, shatter or second skiff does not hitch
  {
    const hidden = [];
    scene.traverse(o => { if (!o.visible) { hidden.push(o); o.visible = true } });
    crystals.count = metals.count = shards.count = rails.count = 1;
    try { renderer.compile(scene, camera) } catch (e) { broken = true }
    crystals.count = metals.count = shards.count = rails.count = 0;
    for (const o of hidden) o.visible = false;
  }

  // ---------- sizing ----------
  let rect = { x: 0, y: 0, w: 1, h: 1 }, last = [0, 0, 1], quality = 0, ema = 16, slowN = 0;
  function resize(FX, FY, SC) {
    last = [FX, FY, SC];
    const phone = Math.min(innerWidth, innerHeight) < 600 || matchMedia('(pointer:coarse)').matches;
    const pr = Math.min(devicePixelRatio || 1, phone ? 1.5 : 2, quality ? 1 : 9);
    const x = FX - M * SC, y = FY - M * SC, w = (FW + 2 * M) * SC, h = (FH + 2 * M) * SC;
    rect = { x, y, w, h };
    Object.assign(canvas.style, { left: x + 'px', top: y + 'px', width: w + 'px', height: h + 'px' });
    renderer.setPixelRatio(pr); renderer.setSize(Math.round(w), Math.round(h), false); dirty = true;
  }

  // ---------- per-frame scratch (no allocations in the loop) ----------
  const m4 = new THREE.Matrix4(), v3 = new THREE.Vector3(), sc3 = new THREE.Vector3(), q = new THREE.Quaternion(), q2 = new THREE.Quaternion(), e3 = new THREE.Euler();
  const col = new THREE.Color(), col2 = new THREE.Color(), white = new THREE.Color(0xffffff);
  const colCache = new Map();                    // css colour string -> Color, so the frame never parses strings
  const C = str => { let c = colCache.get(str); if (!c) { c = new THREE.Color(str); colCache.set(str, c) } return c };
  // per-crystal colours, refreshed only when what they depend on changes (crys() builds a new array per call)
  const brickCol = (k, crys) => { const m = k.hp === Infinity; if (k._ck !== k.k || k._ct !== k.tier || k._cm !== m) { const c = crys(k); k._ck = k.k; k._ct = k.tier; k._cm = m; k._c0 = c[0]; k._c1 = c[1] } };
  const qFace = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), TILT);
  const upAxis = new THREE.Vector3(0, COS, Math.sin(TILT)), ax = new THREE.Vector3();
  let time = 0, visible = false, dirty = true;

  function spawnShards(k, cx, cy, c0, c1, RM) {
    breakLight.position.set(wx(cx), wy(cy, 14), 14); breakLight.color.set(c1); breakLight.userData.t = 0;
    const n = RM ? 3 : 8 + ((k.w | 0) % 3);
    for (let j = 0; j < n; j++) {
      let i = S.n < SHARDS ? S.n++ : (Math.random() * SHARDS) | 0;
      const a = (j / n) * Math.PI * 2 + Math.random() * .6, sp = RM ? 30 : 55 + Math.random() * 95;
      S.p[i * 3] = cx + Math.cos(a) * k.w * .25; S.p[i * 3 + 1] = cy + Math.sin(a) * k.h * .2; S.p[i * 3 + 2] = 4 + Math.random() * 4;
      S.v[i * 3] = Math.cos(a) * sp; S.v[i * 3 + 1] = Math.sin(a) * sp * .8 + (RM ? 0 : 20); S.v[i * 3 + 2] = RM ? 20 : 90 + Math.random() * 120;
      S.w[i * 3] = (Math.random() - .5) * (RM ? 2 : 22); S.w[i * 3 + 1] = (Math.random() - .5) * (RM ? 2 : 22); S.w[i * 3 + 2] = (Math.random() - .5) * (RM ? 2 : 16);
      S.q[i].setFromEuler(e3.set(Math.random() * 6, Math.random() * 6, Math.random() * 6));
      const big = (1 + Math.random() * .9) * Math.min(1.3, .55 + k.w / 50); S.s[i * 3] = 3.4 * big; S.s[i * 3 + 1] = 3.4 * big; S.s[i * 3 + 2] = 3.4 * big;
      S.l[i] = S.l0[i] = RM ? .45 : .9 + Math.random() * .5;
      S.c[i].copy(C(j % 3 === 0 ? c0 : c1));
    }
  }
  function stepShards(dt) {
    let w = 0;
    for (let i = 0; i < S.n; i++) {
      S.l[i] -= dt; if (S.l[i] <= 0) continue;
      // compact live shards to the front of the pool
      if (w !== i) {
        for (let a = 0; a < 3; a++) { S.p[w * 3 + a] = S.p[i * 3 + a]; S.v[w * 3 + a] = S.v[i * 3 + a]; S.w[w * 3 + a] = S.w[i * 3 + a]; S.s[w * 3 + a] = S.s[i * 3 + a] }
        S.l[w] = S.l[i]; S.l0[w] = S.l0[i]; S.q[w].copy(S.q[i]); S.c[w].copy(S.c[i]);
      }
      const o = w * 3;
      S.v[o + 2] -= 560 * dt;
      S.p[o] += S.v[o] * dt; S.p[o + 1] += S.v[o + 1] * dt; S.p[o + 2] += S.v[o + 2] * dt;
      const fl = S.s[o + 2] * .6;
      if (S.p[o + 2] < fl) { S.p[o + 2] = fl; if (S.v[o + 2] < 0) { S.v[o + 2] *= -0.38; S.v[o] *= .72; S.v[o + 1] *= .72; S.w[o] *= .6; S.w[o + 1] *= .6; S.w[o + 2] *= .6 } }
      const wl = Math.hypot(S.w[o], S.w[o + 1], S.w[o + 2]);
      if (wl > 1e-4) { v3.set(S.w[o] / wl, S.w[o + 1] / wl, S.w[o + 2] / wl); q.setFromAxisAngle(v3, wl * dt); S.q[w].premultiply(q) }
      const life = S.l[w] / S.l0[w], k = life < .35 ? life / .35 : 1;
      v3.set(wx(S.p[o]), wy(S.p[o + 1], 0), S.p[o + 2]);
      sc3.set(S.s[o] * k, S.s[o + 1] * k, S.s[o + 2] * k);
      m4.compose(v3, S.q[w], sc3); shards.setMatrixAt(w, m4); shards.setColorAt(w, S.c[w]); shardGlow.array[w] = .6 + .6 * k;
      w++;
    }
    S.n = w; shards.count = w;
    shards.instanceMatrix.needsUpdate = true; if (shards.instanceColor) shards.instanceColor.needsUpdate = true; shardGlow.needsUpdate = true;
  }

  // ---------- the frame ----------
  function render(G, o) {
    // o: { dt, RM, crys, padW, skin, part, now }
    if (o.idle && !dirty && visible && S.n === 0) return;    // paused, over or a message up: the canvas keeps its last frame
    dirty = false;
    const dt = Math.min(.05, o.dt || 0.016), RM = o.RM;
    // adaptive quality: if frames stay slow for ~2 s, drop to pixel ratio 1, then turn the shadow off
    ema += (dt * 1000 - ema) * .05;
    if (!o.hq && quality < 2 && ema > 24) { if (++slowN > 120) { slowN = 0; ema = 16; quality++; if (quality === 1) resize(...last); else { key.castShadow = false; floorShadow.visible = false } } } else slowN = 0;
    time += dt;
    if (!visible) { canvas.style.visibility = 'visible'; visible = true }

    // crystals
    let n = 0, nm = 0;
    const B = G.boss;
    for (let i = 0; i < G.bricks.length; i++) {
      const k = G.bricks[i];
      if (k.k === 'B') continue;
      const alive = k.hp > 0;
      if (!alive) {
        if (!k._dead) { k._dead = 1; brickCol(k, o.crys); spawnShards(k, k.x + k.w / 2, k.y + k.h / 2, k._c0, k._c1, RM) }
        continue;
      }
      k._dead = 0;
      if (k.flash !== k._pf) { if (k.flash > (k._pf || 0) + 1e-4) k._ht = time; k._pf = k.flash }
      const ht = time - (k._ht == null ? -9 : k._ht);
      const metal = k.hp === Infinity;
      const tier = metal ? 1 : Math.max(1, Math.min(3, k.tier || 1));
      const hz = metal ? 1 : 0.86 + tier * 0.17;
      let sx = k.w / BW, sy = 1, sz = hz;
      if (!RM && ht < .32) { const u = ht / .32, d = Math.exp(-u * 4) * Math.sin(u * 18); sx *= 1 + .1 * d; sy *= 1 + .08 * d; sz *= 1 - .22 * d }
      const top = (metal ? GH + 1 : GH) * sz;
      v3.set(wx(k.x + k.w / 2), wy(k.y + k.h / 2, top), 0);
      if (!RM && ht < .2) v3.z -= 1.2 * (1 - ht / .2);
      q.identity(); sc3.set(sx, sy, sz); m4.compose(v3, q, sc3);
      if (metal) { metals.setMatrixAt(nm++, m4); continue }
      crystals.setMatrixAt(n, m4);
      brickCol(k, o.crys); col.copy(C(k._c1));
      const dmg = k.max !== Infinity && k.max > 1 ? 1 - k.hp / k.max : 0;
      if (k.lock) col.lerp(col2.set(0x3a4456), .5);
      crystals.setColorAt(n, col);
      const shimmer = RM ? 0 : .07 * Math.sin(time * 1.6 + k.x * .05 + k.y * .09);
      glowAttr.array[n] = .24 + tier * .06 + shimmer - dmg * .1 + (k.flash > 0 ? 1.6 * Math.min(1, k.flash / .12) : 0);
      n++;
      if (n >= CAP) break;
    }
    crystals.count = n; metals.count = nm;
    rowN = 0;
    if (o.move === 'belt') {
      for (let i = 0; i < G.bricks.length; i++) {
        const k = G.bricks[i]; if (k.k === 'B' || k.bx == null || k.hp <= 0) continue;
        let r = 0; while (r < rowN && rowY[r] !== k.by) r++;
        if (r === rowN) { if (rowN >= 24) continue; rowN++; rowY[r] = k.by; rowL[r] = 1e9; rowR[r] = -1e9 }
        if (k.x < rowL[r]) rowL[r] = k.x; if (k.x + k.w > rowR[r]) rowR[r] = k.x + k.w;
      }
      for (let r = 0; r < rowN; r++) {
        v3.set(wx((rowL[r] + rowR[r]) / 2), wy(rowY[r] + BH / 2, 2.2), 0);
        q.identity(); sc3.set(rowR[r] - rowL[r] + 10, 6, 2.2); m4.compose(v3, q, sc3); rails.setMatrixAt(r, m4);
      }
    }
    rails.count = rowN; rails.instanceMatrix.needsUpdate = true;
    crystals.instanceMatrix.needsUpdate = true; crystals.instanceColor.needsUpdate = true; glowAttr.needsUpdate = true;
    metals.instanceMatrix.needsUpdate = true;
    if (B && B.hp <= 0 && !B._dead) { B._dead = 1; spawnShards(B, B.x + B.w / 2, B.y + B.h / 2, '#fff1d0', '#ff7a2f', RM); spawnShards(B, B.x + B.w / 2, B.y + B.h / 2, '#ffb24a', '#4a1a08', RM) }
    stepShards(dt);

    // boss standee
    const bim = o.bossImg;
    if (B && B.hp > 0 && bim) {
      if (bossImg !== bim) { bossImg = bim; if (bossMat.map) bossMat.map.dispose(); const t = new THREE.Texture(bim); t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; bossMat.map = t; bossMat.emissiveMap = t; boss.customDepthMaterial.map = t; bossMat.needsUpdate = true; boss.customDepthMaterial.needsUpdate = true }
      const s = Math.min(B.w * 1.15 / bim.width, B.h * 1.9 / bim.height), dw = bim.width * s, dh = bim.height * s;
      const pu = RM ? 0 : Math.sin(G.t * 4) * .03;
      boss.scale.set(dw * (1 + pu), dh * COS * (1 + pu), 1);
      const zc = dh * COS / 2 * Math.sin(TILT) + 16;
      boss.position.set(wx(B.x + B.w / 2), wy(B.y + B.h / 2, zc), zc);
      bossMat.opacity = B.fade > 0 ? .2 : 1; bossMat.transparent = true;
      bossMat.emissiveIntensity = .55 + (B.flash > 0 ? 1.4 * Math.min(1, B.flash / .12) : 0);
      boss.visible = true;
      bossGlow.visible = true; bossGlow.material.color.copy(C(o.glowCol || '#ff7a2f')); bossGlow.position.set(boss.position.x, boss.position.y + 4, 2); bossGlow.scale.set(B.w * 1.7 * (1 + pu * 2), B.w * 1.4 * (1 + pu * 2), 1); bossGlow.material.opacity = .55;
    } else boss.visible = bossGlow.visible = false;

    // skiffs
    for (let i = 0; i < 2; i++) {
      const s = skiffs[i], p = G.pads[i];
      if (!p) { s.root.visible = false; continue }
      s.root.visible = true;
      const w = o.padW(p);
      if (Math.round(w) !== s.w) {
        s.w = Math.round(w); fitSkiff(s, w);
      }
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
      const R = b.r * 1.3 * (1 - out), z = b.r + 4;
      c.g.position.set(wx(b.x), wy(b.y, z), z); c.g.scale.setScalar(R);
      const sp = Math.hypot(b.vx || 0, b.vy || 0);
      if (sp > 1 && !RM) { ax.set(b.vy / sp, b.vx / sp, 0); q.setFromAxisAngle(ax, sp / R * dt * .5); c.q.premultiply(q) }
      else if (!RM) { q.setFromAxisAngle(upAxis, dt * 1.2); c.q.premultiply(q) }
      c.spin.quaternion.copy(c.q);
      const tint = b.moon != null ? 0xe8c06a : G.fx.pow > 0 ? 0xf2a33a : (G.fx.fire > 0 || G.fx.lane > 0) ? 0xff3d1f : null;
      if (tint != null) c.mat.emissive.set(tint); else c.mat.emissive.copy(c.baseEm);
      if (li < 3 && (b.main || li === 0)) {
        const L = coreLights[li++]; L.position.set(wx(b.x), wy(b.y, z + 10), z + 10);
        L.color.set(tint != null ? tint : 0xffa24a); L.intensity = (b.moon != null ? 90 : 220) * (1 - out);
      }
    }
    for (; li < 3; li++) coreLights[li].intensity = 0;

    // coins
    for (const k in coins) coins[k].count = 0;
    for (let i = 0; i < G.drops.length; i++) {
      const d = G.drops[i], im = coins[d.k]; if (!im || im.count >= COINS) continue;
      const z = 12;
      v3.set(wx(d.x), wy(d.y, z), z);
      if (RM || d.k === 'rug') q.copy(qFace); else { q2.setFromAxisAngle(upAxis, d.spin || 0); q.copy(q2).multiply(qFace) }
      sc3.setScalar(10.5); m4.compose(v3, q, sc3); im.setMatrixAt(im.count++, m4);
    }
    for (const k in coins) coins[k].instanceMatrix.needsUpdate = true;

    renderer.render(scene, camera);
    if (broken) throw new Error('shader compile failed');
  }
  function hide() { if (visible) { dirty = true; canvas.style.visibility = 'hidden'; visible = false; S.n = 0; shards.count = 0; for (const s of skiffs) { s.px = null; s.w = 0 } } }
  return { renderer, scene, camera, render, resize, hide, ready, coinReady, get rect() { return rect } };
}
