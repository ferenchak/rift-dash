// Rift Breaker: the launch and return sequences, rendered live with three.js r187 (lazy-loaded like field3d.js).
// The textured Meshy ark and platform (models/ark/ark-meshy.glb, models/platform/platform-meshy.glb, meshopt) sit in
// front of the current route backdrop (art/route/route-<k>.webp, drawn by the page as CSS layers behind a clear canvas).
// launch (3 s): ark full size at a 3/4 hero angle, warm key + cool rim; the hangar door lights, the platform slides out,
//               the engines flare, a flash, and the camera pushes toward the field.
// return (3 s): the platform docks under a light sweep, the engines spool, warp streaks, the next planet fades in.
// The page owns skipping, reduced motion and the poster fallback; this module only draws and reports.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const DUR = 3.0, DUR_L = 3.5;   // v5r10: the launch runs half a second longer for the platform's own departure beat
let R = null;          // one renderer for the session, created on the first sequence
const cache = {};      // url -> Promise<gltf scene>

const ease = t => t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t);
const outC = t => t <= 0 ? 0 : t >= 1 ? 1 : 1 - Math.pow(1 - t, 3);
const seg = (t, a, b) => Math.max(0, Math.min(1, (t - a) / (b - a)));

function glowConeMat(hot, tail, pw) {
  return new THREE.ShaderMaterial({ uniforms: { op: { value: 0 }, hot: { value: new THREE.Color(...hot) }, tail: { value: new THREE.Color(...tail) } },
    vertexShader: 'varying vec2 vUv;varying vec3 vN;varying vec3 vV;void main(){vUv=uv;vec4 mv=modelViewMatrix*vec4(position,1.);vN=normalize(normalMatrix*normal);vV=normalize(-mv.xyz);gl_Position=projectionMatrix*mv;}',
    fragmentShader: 'uniform float op;uniform vec3 hot;uniform vec3 tail;varying vec2 vUv;varying vec3 vN;varying vec3 vV;void main(){float f=abs(dot(normalize(vN),normalize(vV)));float v=clamp(vUv.y,0.,1.);float a=pow(f,' + pw.toFixed(1) + ')*pow(v,1.4)*op;vec3 c=mix(tail,hot,smoothstep(.45,1.,v)*(.4+.6*f));gl_FragColor=vec4(c*a,0.);}',
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
}
function glowTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 128; const g = c.getContext('2d');
  const gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(.25, 'rgba(255,240,215,.75)'); gr.addColorStop(.6, 'rgba(255,190,120,.18)'); gr.addColorStop(1, 'rgba(255,160,90,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 128, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function flameTexture() {   // vertical gradient for the engine cones: white-hot at the nozzle, orange, then nothing
  const c = document.createElement('canvas'); c.width = 16; c.height = 128; const g = c.getContext('2d');
  const gr = g.createLinearGradient(0, 0, 0, 128);
  gr.addColorStop(0, 'rgba(255,250,235,1)'); gr.addColorStop(.18, 'rgba(255,214,150,.9)'); gr.addColorStop(.5, 'rgba(255,130,60,.45)'); gr.addColorStop(1, 'rgba(255,90,40,0)');
  g.fillStyle = gr; g.fillRect(0, 0, 16, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

// v5r29: the skiff's burn at each nozzle: a chain of additive glows (white-hot core, cyan, fading to nothing), flickering;
// the model's solid flame cones are gone (tools/art/skiff_pbr.py). Nozzle exits in the GLB's scene frame (both pods).
const SK_NOZ = [[-1.71, -.119, 2.121], [-1.71, -.119, -2.121]];
function skiffFlames(root, tex) {
  const out = [];
  for (const p of SK_NOZ) for (let i = 0; i < 5; i++) {
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: [0xd8fbff, 0x9eeeff, 0x62d4ff, 0x40aaff, 0x3a80ff][i], transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
    s.userData.fl = { x: p[0] - .06, d: .3 * i, b: [.3, .46, .54, .52, .44][i], o: [.7, .42, .3, .19, .1][i], i }; s.position.set(p[0], p[1], p[2]); s.renderOrder = 9; s.visible = false; root.add(s); out.push(s);
  }
  return out;
}
function flameSet(F, k, t) {
  if (!F) return;
  for (const s of F) { const u = s.userData.fl, f = 1 + .1 * Math.sin(t * 57 + u.i * 1.9) + .05 * Math.sin(t * 31 + u.i); s.visible = k > .01; if (!s.visible) continue;
    s.material.opacity = Math.min(1, k * u.o * 1.1); s.position.x = u.x - u.d * (.55 + .6 * k) * f; s.scale.setScalar(u.b * (.5 + .5 * k) * f) }
}

function init() {
  const canvas = document.createElement('canvas');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, stencil: true, powerPreference: 'high-performance' });   // v5r25: stencil for the docking bay's recess
  if (!renderer.getContext()) throw new Error('no webgl');
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  const pm = new THREE.PMREMGenerator(renderer);
  const env = pm.fromScene(new RoomEnvironment(), 0.04).texture; pm.dispose();
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  return { canvas, renderer, env, loader, glow: glowTexture(), flame: flameTexture() };
}

// v5r38: the ark's hull texture is one flat light tone (models/ark/ark-toon.webp, 16 px): the toon light gives the two greys and
// the panel lines are ink paint in the model (tools/art/ark_simplify.py); v5r36's panel blocks (ark_toon_tex.py) read as a mosaic
const TEXC = {};
function loadTex(url) {
  if (!TEXC[url]) TEXC[url] = new THREE.TextureLoader().loadAsync(url).then(t => { t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t }).catch(() => { delete TEXC[url]; return null });
  return TEXC[url];
}
function load(url) {
  if (!cache[url]) cache[url] = R.loader.loadAsync(url).then(g => g.scene).catch(e => { delete cache[url]; throw e });
  return cache[url];
}

// Fit a model: centre it, turn its long axis to +x, scale its length to `len`. Returns the wrapper group.
function fit(src, len, flip) {
  const root = src.clone(true);
  root.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(root), sz = new THREE.Vector3(), c = new THREE.Vector3();
  box.getSize(sz); box.getCenter(c); root.position.sub(c);
  const inner = new THREE.Group(); inner.add(root);
  if (sz.z > sz.x && sz.z >= sz.y) inner.rotation.y = Math.PI / 2;      // long axis along z -> x
  else if (sz.y > sz.x && sz.y > sz.z) inner.rotation.z = Math.PI / 2;  // long axis along y -> x
  if (flip) inner.rotation.y += Math.PI;                                 // the Meshy ark has its nose at -x: turn it to +x
  const s = len / Math.max(sz.x, sz.y, sz.z); inner.scale.setScalar(s);
  root.traverse(o => { if (o.isMesh) { o.frustumCulled = false; const ms = Array.isArray(o.material) ? o.material : [o.material]; for (const m of ms) if (m && 'envMapIntensity' in m) m.envMapIntensity = .7 } });
  const g = new THREE.Group(); g.add(inner); return g;
}

// v5r34: a toon pass for the ark (and the skiff beside it), so the cinematics sit in the painted world: MeshToonMaterial on a
// 3-step gradient (shadow, mid, lit), the hull texture read a mip softer (the fine panel lines blur out, the colour blocks stay), a
// small lift on the emissive lights, and an ink outline from an inverted hull (the mesh pushed out along its normals, back faces
// only, in the outline colour); its width is set in world units, so the ark and the skiff carry the same line.
let GRAD = null; const TOON_K = .42, TOON_M = .55;
// v5r35: the close return views use two tones (shadow, lit) and read the hull texture half from a far mip (its average colour),
// so the panel lines flatten into colour blocks; the launch keeps three tones
let GRAD2 = null;
function toonGrad2() { if (GRAD2) return GRAD2; const d = new Uint8Array([92, 92, 255, 255, 255, 255]); GRAD2 = new THREE.DataTexture(d, 6, 1, THREE.RedFormat); GRAD2.minFilter = GRAD2.magFilter = THREE.NearestFilter; GRAD2.generateMipmaps = false; GRAD2.needsUpdate = true; return GRAD2 }
function toonGrad() { if (GRAD) return GRAD; const d = new Uint8Array([46, 46, 128, 128, 255, 255]); GRAD = new THREE.DataTexture(d, 6, 1, THREE.RedFormat); GRAD.minFilter = GRAD.magFilter = THREE.NearestFilter; GRAD.generateMipmaps = false; GRAD.needsUpdate = true; return GRAD }
// v5r36: the ark's vertex paint snapped to a few flat colours (the containers' corrugation and grime shades in the Meshy paint
// varied light to dark inside one container): greys to two steps (dark metal, light hull), then orange, rust, teal and blue each to one colour
const PAINT = [[.04, .9, .42, .02, .1, .55], [.04, .6, .2, .02, .1, 0], [.5, .78, .17, .44, .56, .5], [.61, .72, .2, .56, .7, .5]];   // h s l (linear), hue range, min sat
function hsl2lin(h, s, l, o) { const f = n => { const k = (n + h * 12) % 12, a = s * Math.min(l, 1 - l); return l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)) }; o[0] = f(0); o[1] = f(8); o[2] = f(4); return o }
function flatPaint(root) {
  const o3 = [0, 0, 0];
  root.traverse(o => { const g = o.isMesh && !o.userData.ol && o.geometry, ca = g && g.attributes.color; if (!ca || g.userData.flatPaint) return; g.userData.flatPaint = 1;
    for (let i = 0; i < ca.count; i++) { const r = ca.getX(i), gg = ca.getY(i), b = ca.getZ(i), mx = Math.max(r, gg, b), mn = Math.min(r, gg, b), l = (mx + mn) / 2, sat = mx === mn ? 0 : (mx - mn) / (1 - Math.abs(2 * l - 1) + 1e-6);
      let h = 0; if (mx !== mn) { h = mx === r ? ((gg - b) / (mx - mn) + 6) % 6 : mx === gg ? (b - r) / (mx - mn) + 2 : (r - gg) / (mx - mn) + 4; h /= 6 }
      let P = null; if (sat >= .3) for (const q of PAINT) { const inH = q[3] <= q[4] ? h >= q[3] - .06 && h <= q[4] + .06 : h >= q[3] || h <= q[4]; if (inH && (q[5] ? sat >= q[5] : sat < .55)) { P = q; break } }
      if (P) hsl2lin(P[0], P[1], P[2], o3); else if (mx < .03) o3[0] = o3[1] = o3[2] = .008; else hsl2lin(.6, .08, l < .16 ? .13 : .4, o3);   // v5r38: ink paint (the nose's panel lines, the spine core) stays ink
      ca.setXYZ(i, o3[0], o3[1], o3[2]) }
    ca.needsUpdate = true });
  return root;
}
function toonify(root, olW, ink, bias, keep, flat = 0, tex = null) {   // tex: a flat replacement for the hull texture (two tones, read as is)   // keep: outline only, the materials stay (the skiff keeps its game-sprite look)
  root.updateMatrixWorld(true); const ws = new THREE.Vector3(), meshes = []; root.traverse(o => { if (o.isMesh && !o.userData.ol) meshes.push(o) });
  for (const o of meshes) {
    const ms = [].concat(o.material), nm = ms.map(m => { if (!m || keep || m.isMeshToonMaterial || m.isShaderMaterial) return m;
      const t = new THREE.MeshToonMaterial({ color: m.color ? m.color.clone() : 0xffffff, map: m.map ? (tex || m.map) : null, gradientMap: flat || tex ? toonGrad2() : toonGrad(), emissive: m.emissive ? m.emissive.clone() : 0x000000, emissiveMap: m.emissiveMap || null, emissiveIntensity: (m.emissiveIntensity || 1) * 1.15,
        transparent: m.transparent, opacity: m.opacity, alphaTest: m.alphaTest || 0, side: m.side, depthWrite: m.depthWrite, vertexColors: !!m.vertexColors });   // the containers' paint is in the vertex colours
      const mr = tex ? null : m.metalnessMap || m.roughnessMap || null, mt = m.metalness != null ? m.metalness : 0;   // v5r38: on the flat hull the metal map's panel pattern is not drawn (it showed as a grey mosaic)
      t.color.multiplyScalar(TOON_K);
      t.onBeforeCompile = sh => { sh.uniforms.mrMap = { value: mr }; let f = sh.fragmentShader;
        if (t.map && !tex) f = f.replace('#include <map_fragment>', THREE.ShaderChunk.map_fragment.replace('texture2D( map, vMapUv )', flat ? 'mix( texture2D( map, vMapUv, ' + bias.toFixed(2) + ' ), texture2D( map, vMapUv, ' + (bias + 4).toFixed(2) + ' ), ' + flat.toFixed(2) + ' )' : 'texture2D( map, vMapUv, ' + bias.toFixed(2) + ' )'));
        // metal reads darker than its base colour (PBR shows it by reflection, which a toon shader has not got), and a thin ink rim
        // where the surface turns away from the camera carries the outline on curved hull parts
        f = f.replace('#include <map_fragment>', '#include <map_fragment>\n' + (mr && t.map ? '  diffuseColor.rgb *= mix( 1.0, ' + TOON_M.toFixed(2) + ', texture2D( mrMap, vMapUv ).b * ' + mt.toFixed(2) + ' );\n' : ''));
        f = f.replace('#include <opaque_fragment>', '  { float fr = 1.0 - abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) ); outgoingLight = mix( outgoingLight, vec3( 0.03, 0.04, 0.08 ), smoothstep( ' + (tex ? '.9, .97' : '.78, .9') + ', fr ) * .85 ); }\n#include <opaque_fragment>');   // v5r36: on the flat-textured ark only near-silhouettes get the rim (the containers\' ridges drew dark stripes)
        sh.fragmentShader = (mr && t.map ? 'uniform sampler2D mrMap;\n' : '') + f };
      t.customProgramCacheKey = () => 'toon' + bias + '_' + flat + (tex ? 'T' : ''); return t });
    o.material = Array.isArray(o.material) ? nm : nm[0];
    if (!olW || !o.geometry.attributes.normal) continue;
    o.getWorldScale(ws); const k = olW / Math.max(1e-6, (Math.abs(ws.x) + Math.abs(ws.y) + Math.abs(ws.z)) / 3);
    const om = new THREE.MeshBasicMaterial({ color: ink, side: THREE.BackSide });
    om.onBeforeCompile = sh => { sh.vertexShader = sh.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n  transformed += normalize( normal ) * ' + k.toFixed(6) + ';') };
    om.customProgramCacheKey = () => 'ol' + k.toFixed(6);
    const h = new THREE.Mesh(o.geometry, om); h.userData.ol = 1; h.frustumCulled = false; h.renderOrder = o.renderOrder; o.add(h);
  }
  return root;
}

export function preload() {
  try { if (!R) R = init() } catch (e) { return Promise.reject(e) }
  return Promise.all([load('models/ark/ark-meshy.glb'), load('models/ships/skiff.glb'), loadTex('models/ark/ark-toon.webp')]);
}

// opts: { kind:'launch'|'return', host: element to put the canvas in, onPhase(name), ark: {flip}, test }
// returns { done: Promise, stop() }
// v5r19: one camera per return stop: the ark's angle (pitch, yaw, roll), the camera's height (elev, radians) and its swing round
// the ark (side), how close (zoom: .66 is about 1.5x the v5r18 size), how low in the frame (low) and a sideways shift (dx)
// v5r20: three camera setups across the stops, not one diagonal: 'track' (the 3/4 side view, the ark on the diagonal), 'bow'
// (low and ahead: the nose comes at the camera, the ark level across the frame) and 'over' (high above, looking down the ark's
// back onto the planet). rz is the ark's climb on tall screens (the old fixed .62).
// v5r21: three camera setups that read apart (the review saw the same small side-on ark in the lower third at every stop):
// 'pass' a low 3/4 pass from below, the ark across the middle; 'flyby' close on the bow, the ark filling the frame and running
// off its edge; 'wide' far and high, the ark small in the upper half over the planet. elev/side in radians, zoom x the fit
// distance, vo the vertical framing (+ lower, - higher), wd/wf the warp's pull-back and fov swing, bow how far the target leans
// to the nose. Each stop picks one and its own ark angle; de/ds nudge the height and swing.
const CAMS = {
  pass:  { elev: -.24, side: .55, zoom: .8,  vo: .03,  wd: .22, wf: 20, bow: 0 },
  flyby: { elev: .1,   side: 1.0, zoom: .44, vo: 0,    wd: .03, wf: 9,  bow: .62 },
  wide:  { elev: .46,  side: -.3, zoom: 1.6, vo: -.17, wd: .1,  wf: 12, bow: 0 },
};
const RET_SHOT = {
  earth:   { cam: 'pass',  pitch: .06, yaw: -.6,  roll: 0,    rz: .45, de: 0,    ds: 0 },
  moon:    { cam: 'flyby', pitch: .04, yaw: .35,  roll: .05,  rz: .1,  de: 0,    ds: .1 },
  mars:    { cam: 'wide',  pitch: -.1, yaw: -.35, roll: -.1,  rz: .3,  de: .05,  ds: 0, zm: 1.2 },   // v5r25: back out a little: the nose and the ring stay in frame on phones   // v5r24: zm < 1 brings the camera in (the ark filled under 25% of the frame)
  belt:    { cam: 'pass',  pitch: .14, yaw: -.45, roll: .16,  rz: .5,  de: -.04, ds: .15, zm: .72 },
  jupiter: { cam: 'flyby', pitch: .02, yaw: .5,   roll: -.06, rz: .08, de: .04,  ds: -.1, zm: 2.1, bw: .15, vo: -.1 },   // v5r33: vo lifts the ark ~85 px off the planet's rim into open sky (it read as parked on it)   // v5r23: zm pulls the camera back (the ark was cropped at both edges)
  saturn:  { cam: 'wide',  pitch: -.12, yaw: -.45, roll: .1,  rz: .25, de: -.08, ds: .2, zm: .62 },   // v5r25: the whole ark in frame (nose and tail were cut on phones)
  neptune: { cam: 'pass',  pitch: -.04, yaw: -.8,  roll: -.12, rz: .5, de: .04,  ds: -.2 },
  kuiper:  { cam: 'flyby', pitch: .1,  yaw: .3,   roll: .15,  rz: .12, de: -.04, ds: .2 },
};

// v5r27: Moon and Kuiper refitted to their new paintings
// v5r23: the planet's disc in the return backdrops (route-<k>-ret[-wide].webp): centre x, y and radius as fractions of the image width/height/width
// v5r24: the painted Gemini backdrops (tools/art/gemini/route_bg.py): every stop with a body; Saturn's from its -ret cuts
// v5r29: Saturn, Jupiter, Neptune and the belt (Ceres) are new toon paintings; Saturn's wide cuts are its 16:9 painting, the others' wide cuts are cover crops
const RET_DISC = { belt: { p: [0.526, 0.823, 0.698], w: [0.521, 1.417, 0.572] }, earth: { p: [0.52,  0.98,  1.106], w: [0.517,  1.972,  0.906] }, moon: { p: [0.5,  0.881,  0.898], w: [0.5,  0.875,  0.245] }, mars: { p: [0.5,  0.881,  0.898], w: [0.5,  0.871,  0.254] }, jupiter: { p: [0.521, 0.833, 0.719], w: [0.518, 1.449, 0.59] }, saturn: { p: [0.498, 0.724, 0.423], w: [0.498, 0.635, 0.132] }, neptune: { p: [0.52, 0.834, 0.721], w: [0.517, 1.45, 0.591] }, kuiper: { p: [0.5,  0.881,  0.898], w: [0.5,  0.871,  0.253] }, blackhole: { p: [0.506,  0.711,  0.373], w: [0.502,  0.562,  0.147] }, colony: { p: [0.525, 0.753, 0.68], w: [0.52, 1.391, 0.558] } };

// v5r26: the return's light rig per stop: key, rim and second rim colours and strengths, the hemisphere sky/ground, the environment's
// strength, and the bounce colour the planet throws up onto the skiff's belly
const RET_LIGHT = {
  earth:   { key: 0xffd8b0, ki: 1.7, rim: 0x9fd0ff, ri: 2.0, r2c: 0x6fd6c8, r2: 1.0, hs: 0xb8ccff, hg: 0x141010, hi: .35, env: .24, bounce: 0xbfe0ff },
  moon:    { key: 0xfff2e2, ki: 1.9, rim: 0xf0e6d8, ri: 1.6, r2c: 0xc8c4d4, r2: .7, hs: 0xeee8e4, hg: 0x1c1a22, hi: .45, env: .3, bounce: 0xece4d8 },
  mars:    { key: 0xffcaa0, ki: 1.9, rim: 0xffb08a, ri: 1.5, r2c: 0xd8906a, r2: .7, hs: 0xffd2b8, hg: 0x2a120a, hi: .4, env: .28, bounce: 0xffc0a0 },
  belt:    { key: 0xffdcb8, ki: 1.8, rim: 0xd8d4cc, ri: 1.6, r2c: 0xb0a898, r2: .7, hs: 0xe0dcd4, hg: 0x1c1812, hi: .4, env: .28, bounce: 0xe0d4c0 },
  jupiter: { key: 0xfff2e4, ki: 2.5, rim: 0xffe6cc, ri: 1.6, r2c: 0xd8c8b0, r2: .8, hs: 0xf4f0ff, hg: 0x3a3028, hi: .75, env: .34, bounce: 0xffe8cc },   // v5r38: whiter and stronger (the containers went navy and the hull brown under the warm light)
  saturn:  { key: 0xffe2b8, ki: 1.9, rim: 0xffe0b0, ri: 1.4, r2c: 0xd8c098, r2: .7, hs: 0xfff0d0, hg: 0x241c10, hi: .4, env: .28, bounce: 0xffe8c4 },
  kuiper:  { key: 0xffc49c, ki: 2.0, rim: 0xffa882, ri: 1.5, r2c: 0xe0a080, r2: .8, hs: 0xffd4bc, hg: 0x2a140e, hi: .45, env: .3, bounce: 0xffd0b8 },
};
export function play(opts) {
  if (!R) R = init();
  const { renderer, canvas } = R;
  const host = opts.host; host.prepend(canvas); canvas.className = 'cine3d';
  const kind = opts.kind === 'return' ? 'return' : 'launch';
  const RS = RET_SHOT[opts.stop] || RET_SHOT.earth, CS = CAMS[RS.cam] || CAMS.pass;
  let stopped = false, raf = 0, resolveDone;
  const done = new Promise(r => { resolveDone = r });
  const ready = Promise.all([load('models/ark/ark-meshy.glb'), load('models/ships/skiff.glb'), loadTex('models/ark/ark-toon.webp')]);

  const scene = new THREE.Scene(); if (/test/.test(location.hash)) window.__cineScene = scene; scene.environment = R.env; scene.environmentIntensity = .22;
  const camera = new THREE.PerspectiveCamera(34, 1, .05, 200);
  // light rig: warm key from the front left and above, cool rim from behind right, a dim blue fill from below
  scene.add(new THREE.HemisphereLight(0x9fb8ff, 0x140c08, .3));
  const key = new THREE.DirectionalLight(0xffcf9a, 1.7); key.position.set(-4, 5, 6); scene.add(key);
  const rim = new THREE.DirectionalLight(0x7cc8ff, 2.6); rim.position.set(5, 2, -6); scene.add(rim);
  const rim2 = new THREE.DirectionalLight(0x4fd6c8, 1.2); rim2.position.set(-6, -1, -5); scene.add(rim2);
  // v5r26: the return's light takes the stop's colour (the cool blue rim made the hull cold chrome over warm Pluto and the grey Moon)
  const RL = kind === 'return' && RET_LIGHT[opts.stop];
  if (RL) { key.color.setHex(RL.key); key.intensity = RL.ki; rim.color.setHex(RL.rim); rim.intensity = RL.ri; rim2.color.setHex(RL.r2c); rim2.intensity = RL.r2; scene.children[0].color.setHex(RL.hs); scene.children[0].groundColor.setHex(RL.hg); scene.children[0].intensity = RL.hi; scene.environmentIntensity = RL.env }
  // v5r26: the skiff's underside in the docking beat: a soft fill from below and in front (the planet's bounce) and a thin rim from
  // behind, held while the skiff is in shot (to 1.4 s), so its belly is not a black shape against the bright planet
  const sFill = new THREE.DirectionalLight(RL ? RL.bounce : 0xcfe0ff, 0), sRim = new THREE.DirectionalLight(0xffe2b8, 0);
  sFill.position.set(1, -6, 4); sRim.position.set(-3, -1, -6); scene.add(sFill, sRim);
  const sTmp = new THREE.Vector3(), sTmp2 = new THREE.Vector3(), sDown = new THREE.Vector3(0, -5, 0), sUp = new THREE.Vector3(0, 1.5, 0); scene.add(sFill.target, sRim.target);

  const ARK_LEN = 6;
  const world = new THREE.Group(); scene.add(world);
  const fx = new THREE.Group(); scene.add(fx);
  // hangar door light: a warm slab on the ark's flank that opens (scales up) and a glow sprite on it
  // v5r38: the open door shows the warm ribbed interior (as the return's bay), drawn over the hull, not added light (it blew out to a white slab)
  const doorTex = (() => { const c = document.createElement('canvas'); c.width = 128; c.height = 80; const g = c.getContext('2d');
    const gr = g.createRadialGradient(64, 52, 4, 64, 46, 70); gr.addColorStop(0, '#f0b070'); gr.addColorStop(.55, '#c07038'); gr.addColorStop(1, '#5a2c16'); g.fillStyle = gr; g.fillRect(0, 0, 128, 80);
    g.fillStyle = 'rgba(60,26,10,.75)'; for (const x of [18, 41, 64, 87, 110]) g.fillRect(x - 2, 10, 4, 70);
    g.fillStyle = '#ffd9a0'; g.fillRect(8, 5, 112, 4); g.fillStyle = '#2a140a'; g.fillRect(0, 0, 128, 3); g.fillRect(0, 77, 128, 3);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t })();
  const doorMat = new THREE.MeshBasicMaterial({ map: doorTex, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide });
  const door = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), doorMat);
  const doorGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: 0xffc890, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
  const doorLight = new THREE.PointLight(0xffc890, 0, 6, 1.6);
  // engines: additive cones (flame) + a core sprite each, behind the ark's tail
  const engines = [];
  // v5r19: the flame is a glowing cone, not a flat wedge: a shader fades it by the angle to the view (soft at the silhouette,
  // bright down its axis) and along its length (white-hot at the nozzle, orange, gone at the tip); an inner hot core and a
  // wider, longer outer plume; pure light added to what is behind (the canvas alpha is left alone, as for the streaks)
  const flameMat = glowConeMat([1, .97, .9], [1, .5, .18], 1.6);
  const plumeMat = glowConeMat([1, .8, .55], [1, .38, .12], 2.4);
  const mkCone = (r, l, m) => { const c = new THREE.Mesh(new THREE.ConeGeometry(r, l, 32, 8, true), m);
    c.geometry.translate(0, l / 2, 0); c.geometry.rotateZ(Math.PI / 2);   // wide at the nozzle (origin), tip along -x
    { const P = c.geometry.attributes.position, uv = c.geometry.attributes.uv; for (let j = 0; j < uv.count; j++) uv.setY(j, 1 - Math.min(1, Math.max(0, -P.getX(j) / l))) }
    c.renderOrder = 6; return c };
  for (let i = 0; i < 2; i++) {
    const cone = mkCone(.16, 1.5, flameMat), plume = mkCone(.3, 2.3, plumeMat);
    const core = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: 0xffe2b0, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
    const g = new THREE.Group(); g.add(plume, cone, core); engines.push({ g, cone, plume, core }); fx.add(g);
  }
  const engLight = new THREE.PointLight(0xff9a4a, 0, 8, 1.4); fx.add(engLight);
  // flash: a big sprite in front of the camera
  const flash = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: 0xfff4e0, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, depthTest: false }));
  flash.renderOrder = 10; scene.add(flash);
  // v5r7: separation: a short white-gold flare at the platform the moment it clears the bay, and its own small engine burn
  const sepFlare = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: 0xffe6b8, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
  sepFlare.renderOrder = 9; scene.add(sepFlare);
  const sepBurn = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: 0x9fe8ff, transparent: true, opacity: 0, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }));   // v5r28: pure light (plain additive raised the canvas alpha and darkened the backdrop when the burn filled the lens)
  sepBurn.renderOrder = 9; scene.add(sepBurn);
  // v5r13: docking clamps: two arms reach from the hangar mouth and grip the skiff while it waits, their lamps turn
  // from amber to green, the jaws spring open at the flash and the arms pull back into the bay
  const clampMat = new THREE.MeshStandardMaterial({ color: 0x48505e, metalness: .85, roughness: .38 });
  const clamps = [];
  for (let i = 0; i < 2; i++) {
    const g = new THREE.Group(), arm = new THREE.Mesh(new THREE.BoxGeometry(1, .07, .1), clampMat);
    arm.geometry.translate(.5, 0, 0);   // pivot at the hangar end, length along +x
    const jaw = new THREE.Mesh(new THREE.BoxGeometry(.09, .2, .14), clampMat);
    const lamp = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: 0xffa640, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
    g.add(arm, jaw, lamp); g.visible = false; clamps.push({ g, arm, jaw, lamp });   // v5r15: not added: seen end-on they were two flat grey slabs behind the skiff
  }
  // v5r13: the skiff's own thruster: a flame cone like the ark's, lit at the release and held as it leaves
  const pfMat = new THREE.MeshBasicMaterial({ map: R.flame, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
  const pFlame = new THREE.Mesh(new THREE.ConeGeometry(.13, 1.1, 20, 1, true), pfMat);
  pFlame.geometry.translate(0, .55, 0); pFlame.geometry.rotateZ(Math.PI / 2);
  { const P = pFlame.geometry.attributes.position, uv = pFlame.geometry.attributes.uv; for (let j = 0; j < uv.count; j++) uv.setY(j, 1 - Math.min(1, Math.max(0, -P.getX(j) / 1.1))) }
  pFlame.renderOrder = 9; pFlame.visible = false;   // v5r15: the cone read as a flat orange triangle side-on; it is no longer added
  // v5r15: the skiff's burn is soft light: a chain of additive glows behind the nozzle, white-hot to orange, no hard edge
  const pGlow = []; for (let i = 0; i < 5; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: [0xffc890, 0xffb070, 0xff9a58, 0xff8048, 0xff6a38][i], transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false })); s.renderOrder = 9; s.visible = false; world.add(s); pGlow.push(s) }
  let pBack = null, pQ = null, pFl = null;
  // v5r8: the platform's engine trail: glows laid back along its own path (computed from the timeline, so seeking works)
  const trail = []; for (let i = 0; i < 16; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: i < 2 ? 0xdff8ff : 0x7fdcff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false })); s.renderOrder = 8; scene.add(s); trail.push(s) }
  const tv = new THREE.Vector3();
  // light sweep (return): a thin bright bar that crosses the hangar mouth
  const sweep = new THREE.Mesh(new THREE.PlaneGeometry(.06, 1), new THREE.MeshBasicMaterial({ color: 0xbff4ff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
  // warp streaks (return): v5r17: one radial set from one vanishing point (the view's centre, where the ark sits), each a thin
  // wedge with its own width, length and tint (gold, white, a few cyan), bright at the head and gone at the tail
  const NS = 150, sp = new Float32Array(NS * 12), sv = [], scol = new Float32Array(NS * 12), sidx = [], suv = new Float32Array(NS * 8);
  const TINT = [[1, .8, .5], [1, .92, .78], [.7, .9, 1], [1, .72, .42]];
  for (let i = 0; i < NS; i++) { const a = Math.random() * Math.PI * 2, r = .7 + Math.pow(Math.random(), .7) * 4.6, k = .35 + Math.random() * 1.3, c = TINT[Math.random() < .14 ? 2 : Math.random() < .5 ? 0 : Math.random() < .5 ? 1 : 3];
    const e = Math.min(1, Math.max(0, (r - .8) / 2.2)), b = (.25 + .75 * e * e) * (.5 + Math.random() * .5);
    sv.push({ a, r, k, z: Math.random() * 44 - 22, s: 18 + Math.random() * 26, wd: .003 + Math.pow(Math.random(), 2.4) * .018 });
    scol.set([c[0] * b, c[1] * b, c[2] * b, c[0] * b, c[1] * b, c[2] * b, c[0] * b, c[1] * b, c[2] * b, c[0] * b, c[1] * b, c[2] * b], i * 12); suv.set([0, -1, 0, 1, 1, -1, 1, 1], i * 8); const o = i * 4; sidx.push(o, o + 1, o + 2, o + 1, o + 3, o + 2) }
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3)); sg.setAttribute('color', new THREE.BufferAttribute(scol, 3)); sg.setAttribute('uv', new THREE.BufferAttribute(suv, 2)); sg.setIndex(sidx);
  // pure light: add to what is behind and leave the canvas alpha alone (plain additive darkens the CSS backdrop on a transparent canvas)
  // v5r21: each streak is soft: a gaussian falloff across its width and a long fade from the head to the tail (no hard wedge)
  // v5r23: the streaks pass behind the planet: a screen-space disc (the planet's body in the backdrop, mapped through its cover fit)
  // where they fade out, so no streak is drawn across Saturn's face
  const streakMat = new THREE.ShaderMaterial({ uniforms: { op: { value: 0 }, uP: { value: new THREE.Vector4(0, 0, 0, 0) } },
    vertexShader: 'attribute vec3 color;varying vec3 vC;varying vec2 vU;void main(){vC=color;vU=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'uniform float op;uniform vec4 uP;varying vec3 vC;varying vec2 vU;void main(){float a=exp(-vU.y*vU.y*3.2)*pow(1.-clamp(vU.x,0.,1.),1.8)*smoothstep(0.,.08,vU.x+.02);if(uP.w>0.){float d=length(gl_FragCoord.xy-uP.xy);a*=smoothstep(uP.z*.97,uP.z*1.05,d);}gl_FragColor=vec4(vC*a*op,0.);}',
    transparent: true, depthWrite: false, depthTest: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
  Object.defineProperty(streakMat, 'opacity', { get() { return this.uniforms.op.value }, set(v) { if (this.uniforms) this.uniforms.op.value = v }, configurable: true });
  const streaks = new THREE.Mesh(sg, streakMat); streaks.frustumCulled = false; streaks.renderOrder = 7; scene.add(streaks); scene.add(camera);   // v5r20: in world space, along the ark's heading
  const fwd = new THREE.Vector3(), up1 = new THREE.Vector3(), up2 = new THREE.Vector3(), cpos = new THREE.Vector3(), sd = new THREE.Vector3(), hp0 = new THREE.Vector3(), hp1 = new THREE.Vector3();

  // v5r21: the docking bay on the ark's belly (return): a dark frame, two door leaves that slide apart, a warm lit interior,
  // guide lights that chase toward the bay, and two clamp arms that reach down, take the skiff and draw it up inside
  const bay = new THREE.Group(); bay.visible = false;
  const bayMet = new THREE.MeshStandardMaterial({ color: 0x6a7484, metalness: .45, roughness: .5 });   // v5r23: lighter trim metal (the dark frame read as a black bar)
  // v5r23: the door leaves are textured plate (panel seams, rivets, a hazard band on the meeting edge) with lit amber edge strips
  // in their emissive map; the frame carries a teal light line; the interior is a ribbed warm bay, capped well below white
  const bayTex = (() => { const c = document.createElement('canvas'); c.width = 256; c.height = 160; const g = c.getContext('2d'), e = document.createElement('canvas'); e.width = 256; e.height = 160; const q = e.getContext('2d');
    const gr = g.createLinearGradient(0, 0, 0, 160); gr.addColorStop(0, '#9aa5b6'); gr.addColorStop(1, '#6d7788'); g.fillStyle = gr; g.fillRect(0, 0, 256, 160);
    g.strokeStyle = '#3c4452'; g.lineWidth = 3; for (const x of [64, 128, 192]) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 160); g.stroke() } g.beginPath(); g.moveTo(0, 80); g.lineTo(256, 80); g.stroke();
    g.strokeStyle = '#c4ccd8'; g.lineWidth = 1; for (const x of [66, 130, 194]) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, 160); g.stroke() }
    g.fillStyle = '#e0e6ee'; for (let x = 10; x < 256; x += 22) for (const y of [8, 72, 88, 152]) { g.beginPath(); g.arc(x, y, 2.2, 0, 7); g.fill() }
    for (let i = -2; i < 18; i++) { g.fillStyle = i % 2 ? '#1a1a1a' : '#e8b030'; g.beginPath(); g.moveTo(232 + 0, i * 14); g.lineTo(256, i * 14 - 10); g.lineTo(256, i * 14 + 4); g.lineTo(232, i * 14 + 14); g.fill() }
    q.fillStyle = '#000'; q.fillRect(0, 0, 256, 160); q.fillStyle = '#ffb040'; q.fillRect(0, 0, 256, 5); q.fillRect(0, 155, 256, 5); q.fillStyle = '#ffd27a'; q.fillRect(226, 0, 4, 160);
    const t = new THREE.CanvasTexture(c), te = new THREE.CanvasTexture(e); t.colorSpace = te.colorSpace = THREE.SRGBColorSpace; return [t, te] })();
  const leafMat = new THREE.MeshStandardMaterial({ color: 0xffffff, map: bayTex[0], emissive: 0xffffff, emissiveMap: bayTex[1], emissiveIntensity: .9, metalness: .45, roughness: .5 });
  const BW = .9, BD = .44, WD = .42;   // v5r25: narrower than the hull, so plating shows round the opening
  // v5r25: the bay is a well recessed into the hull, not a box on it. The opening (where the hull's underside is the visible surface)
  // is marked in the stencil, its depth pushed back to far, and a lit well (ribbed walls dark at the lip, a warm lamp ceiling) is
  // drawn there at its true depth inside the hull; the door leaves slide away under the hull plating (shown only inside the
  // opening); a thin flush lip with the teal light line rims it. The skiff and the clamp arms draw after the well, so they ride into it.
  const stA = { stencilWrite: true, stencilRef: 1, stencilFunc: THREE.AlwaysStencilFunc, stencilZPass: THREE.ReplaceStencilOp };
  const stEq = { stencilWrite: true, stencilRef: 1, stencilFunc: THREE.EqualStencilFunc, stencilFail: THREE.KeepStencilOp, stencilZFail: THREE.KeepStencilOp, stencilZPass: THREE.KeepStencilOp };
  const maskMat = new THREE.MeshBasicMaterial(Object.assign({ colorWrite: false, depthWrite: false, side: THREE.DoubleSide }, stA));
  const clearMat = new THREE.ShaderMaterial(Object.assign({ vertexShader: 'void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'void main(){gl_FragDepth=1.;gl_FragColor=vec4(0.);}', colorWrite: false, depthWrite: true, depthFunc: THREE.AlwaysDepth, side: THREE.DoubleSide }, stEq));
  const wellTex = (() => { const c = document.createElement('canvas'); c.width = 128; c.height = 128; const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 128);
    gr.addColorStop(0, '#d9a468'); gr.addColorStop(.35, '#a8784a'); gr.addColorStop(.8, '#4a3220'); gr.addColorStop(1, '#1a120c'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    g.fillStyle = '#1a0e0866'; for (let x = 6; x < 128; x += 18) g.fillRect(x, 0, 4, 128); g.fillStyle = '#ffe2b044'; for (let x = 10; x < 128; x += 18) g.fillRect(x, 0, 1.5, 128);
    g.fillStyle = '#ffcf7a'; for (let x = 2; x < 128; x += 18) g.fillRect(x, 10, 8, 3);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t })();
  const inTex = (() => { const c = document.createElement('canvas'); c.width = 128; c.height = 128; const g = c.getContext('2d'), gr = g.createRadialGradient(64, 64, 6, 64, 64, 90); gr.addColorStop(0, '#ffe2b0'); gr.addColorStop(.45, '#c89058'); gr.addColorStop(1, '#4a3018'); g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    g.fillStyle = '#2a1a0e88'; for (let x = 8; x < 128; x += 20) g.fillRect(x, 0, 5, 128); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t })();
  const wellMat = new THREE.MeshBasicMaterial(Object.assign({ color: 0xffffff, map: wellTex, side: THREE.DoubleSide, toneMapped: false }, stEq));
  const bayLit = new THREE.MeshBasicMaterial(Object.assign({ color: 0xffffff, map: inTex, side: THREE.DoubleSide, toneMapped: false }, stEq));
  const edgeMat = new THREE.MeshBasicMaterial({ color: 0x4fd6c8, transparent: true, opacity: .85, toneMapped: false });
  const ro = (m, r) => { m.renderOrder = r; bay.add(m); return m };
  { const m = ro(new THREE.Mesh(new THREE.PlaneGeometry(BW, BD), maskMat), 1); m.rotation.x = Math.PI / 2; m.position.y = -.004 }
  { const m = ro(new THREE.Mesh(new THREE.PlaneGeometry(BW, BD), clearMat), 2); m.rotation.x = Math.PI / 2; m.position.y = -.004 }
  const bayIn = ro(new THREE.Mesh(new THREE.PlaneGeometry(BW, BD), bayLit), 3); bayIn.rotation.x = Math.PI / 2; bayIn.position.y = WD;
  for (const [w, x, z, ry] of [[BW, 0, BD / 2, 0], [BW, 0, -BD / 2, 0], [BD, BW / 2, 0, Math.PI / 2], [BD, -BW / 2, 0, Math.PI / 2]]) { const m = ro(new THREE.Mesh(new THREE.PlaneGeometry(w, WD), wellMat), 3); m.position.set(x, WD / 2 - .004, z); m.rotation.y = ry }
  // the lip: a thin flush trim ring (no protruding frame) and the teal light line on it
  for (const [w, d, x, z] of [[BW + .1, .05, 0, BD / 2 + .025], [BW + .1, .05, 0, -BD / 2 - .025], [.05, BD, BW / 2 + .025, 0], [.05, BD, -BW / 2 - .025, 0]]) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, .012, d), bayMet); m.position.set(x, -.006, z); bay.add(m) }
  for (const [w, d, x, z] of [[BW + .02, .012, 0, BD / 2 + .006], [BW + .02, .012, 0, -BD / 2 - .006], [.012, BD, BW / 2 + .006, 0], [.012, BD, -BW / 2 - .006, 0]]) { const m = new THREE.Mesh(new THREE.BoxGeometry(w, .008, d), edgeMat); m.position.set(x, -.014, z); bay.add(m) }
  const leafMatIn = leafMat.clone(); Object.assign(leafMatIn, stEq);
  const leaves = [-1, 1].map(sg => { const lg = new THREE.BoxGeometry(BW / 2, .02, BD); if (sg > 0) { const uv = lg.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setX(i, 1 - uv.getX(i)) } const m = new THREE.Mesh(lg, leafMatIn);   // v5r23: the hazard band on each leaf's meeting edge
  m.position.set(sg * BW / 4, .012, 0); m.renderOrder = 4; bay.add(m); return m });
  const guides = []; for (let i = 0; i < 12; i++) { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: 0xffb040, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false })); const k = i % 6, sg = i < 6 ? 1 : -1; sp.position.set(-BW / 2 + .06 + k * (BW - .12) / 5, -.06, sg * (BD / 2 + .09)); sp.scale.setScalar(.09); sp.userData.k = k; bay.add(sp); guides.push(sp) }
  // v5r24: the clamp arms are textured: gunmetal plate with a piston line, rivet rows and hazard chevrons at both ends, a lit amber strip
  const armTex = (() => { const c = document.createElement('canvas'); c.width = 64; c.height = 256; const g = c.getContext('2d'), e = document.createElement('canvas'); e.width = 64; e.height = 256; const q = e.getContext('2d');
    const gr = g.createLinearGradient(0, 0, 64, 0); gr.addColorStop(0, '#5a6372'); gr.addColorStop(.5, '#9aa4b4'); gr.addColorStop(1, '#4a525e'); g.fillStyle = gr; g.fillRect(0, 0, 64, 256);
    g.fillStyle = '#2c323c'; g.fillRect(28, 40, 8, 176); g.fillStyle = '#d0d8e4'; g.fillRect(30, 40, 2, 176);
    g.fillStyle = '#e4e9f0'; for (let y = 16; y < 256; y += 20) for (const x of [8, 56]) { g.beginPath(); g.arc(x, y, 2.4, 0, 7); g.fill() }
    for (const y0 of [0, 224]) for (let i = -1; i < 6; i++) { g.fillStyle = i % 2 ? '#141414' : '#f0b429'; g.beginPath(); g.moveTo(i * 14, y0); g.lineTo(i * 14 + 12, y0); g.lineTo(i * 14 + 26, y0 + 32); g.lineTo(i * 14 + 14, y0 + 32); g.fill() }
    q.fillStyle = '#000'; q.fillRect(0, 0, 64, 256); q.fillStyle = '#ff9a30'; q.fillRect(0, 34, 4, 188); q.fillRect(60, 34, 4, 188);
    const t = new THREE.CanvasTexture(c), te = new THREE.CanvasTexture(e); t.colorSpace = te.colorSpace = THREE.SRGBColorSpace; return [t, te] })();
  const armMat = new THREE.MeshStandardMaterial({ color: 0xffffff, map: armTex[0], emissive: 0xffffff, emissiveMap: armTex[1], emissiveIntensity: .8, metalness: .5, roughness: .45 });
  const arms = [-1, 1].map(sg => { const g = new THREE.Group(); const arm = new THREE.Mesh(new THREE.BoxGeometry(.1, 1, .12), armMat); arm.geometry.translate(0, -.5, 0); const jaw = new THREE.Mesh(new THREE.BoxGeometry(.2, .07, .16), leafMat); const lamp = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: 0xffa640, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false })); lamp.scale.setScalar(.2); g.add(arm, jaw, lamp); arm.renderOrder = jaw.renderOrder = 5; g.position.set(sg * .2, 0, 0); bay.add(g); return { g, arm, jaw, lamp, sg } });
  const rq = new THREE.Quaternion(), rm = new THREE.Matrix4();
  const bayP = new THREE.Vector3(), dP0 = new THREE.Vector3(), dC = new THREE.Vector3(), dP1 = new THREE.Vector3(), dP2 = new THREE.Vector3(), dq = new THREE.Quaternion(), NOSE = new THREE.Vector3(0, 0, -1), dTop = new THREE.Vector3(), dTmp = new THREE.Vector3();
  // the skiff's path in the ark's frame: in from behind and below on a curve that ends nose-up under the bay (0-.8 s), held while
  // the clamps reach it (.8-.95), then drawn straight up into the bay (.95-1.4)
  function dockPos(t, out) {
    if (t < .8) { const u = ease(seg(t, 0, .8)), a = 1 - u; return out.set(0, 0, 0).addScaledVector(dP0, a * a).addScaledVector(dC, 2 * a * u).addScaledVector(dP1, u * u) }
    return out.lerpVectors(dP1, dP2, ease(seg(t, .95, 1.4)));
  }
  let arkPts = null, arkR = 1; const arkC = new THREE.Vector3();   // v5r27: points on the ark's hull, its centre and bounding radius, in its own frame
  let ark = null, plat = null, platGo = new THREE.Vector3(-2.6, -.5, 2.2), tail = new THREE.Vector3(), hang = new THREE.Vector3(), platIn = new THREE.Vector3(), platOut = new THREE.Vector3(), engY = [0, 0];
  function stage(arkSrc, platSrc, arkTex) {
    ark = toonify(flatPaint(fit(arkSrc, ARK_LEN, true)), .009, 0x0b0f1c, kind === 'return' ? 2.6 : 1.3, 0, kind === 'return' ? .75 : 0, arkTex); world.add(ark);   // v5r36: every ark view is two-tone on the flat hull texture (flat-colour containers from its vertex paint)   // v5r34: the toon ark; v5r35: flatter on the close return views
    // a 3/4 hero angle: nose to the right and slightly toward the camera (v5r19: each return stop has its own angle)
    ark.rotation.set(.06, -.68, 0);
    if (kind === 'return') ark.rotation.set(RS.pitch, RS.yaw, RS.roll);
    ark.updateMatrixWorld(true);
    { const inv = ark.matrixWorld.clone().invert(), m = new THREE.Matrix4(); let n = 0; arkPts = [];   // v5r27: ~900 of the ark's own vertices (its frame), for the return's framing
      ark.traverse(o => { if (o.isMesh && o.geometry && o.geometry.attributes.position) n += o.geometry.attributes.position.count });
      const step = Math.max(1, Math.floor(n / 900));
      ark.traverse(o => { const P = o.isMesh && o.geometry && o.geometry.attributes.position; if (!P) return; m.multiplyMatrices(inv, o.matrixWorld);
        for (let i = 0; i < P.count; i += step) arkPts.push(new THREE.Vector3().fromBufferAttribute(P, i).applyMatrix4(m)) });
      const bb = new THREE.Box3().setFromPoints(arkPts); bb.getCenter(arkC); arkR = 0; for (const q of arkPts) arkR = Math.max(arkR, q.distanceTo(arkC)) }
    const box = new THREE.Box3().setFromObject(ark), sz = new THREE.Vector3(); box.getSize(sz);
    // engine nozzles at the tail (-x end of the long axis, in the ark's own frame)
    const tl = new THREE.Vector3(-ARK_LEN / 2 - .02, 0, 0);
    tail.copy(tl).applyMatrix4(ark.matrixWorld);
    engines.forEach((e, i) => { ark.add(e.g); e.g.position.set(-ARK_LEN / 2 + .02, i ? -.2 : .2, i ? -.1 : .1) });
    engLight.position.copy(tail);
    // hangar: on the near flank, a little forward of the middle
    const hp = new THREE.Vector3(2.1, -.18, .34);
    door.position.copy(hp); door.scale.set(.001, .32, 1); ark.add(door);
    doorGlow.position.copy(hp).add(new THREE.Vector3(0, 0, .05)); doorGlow.scale.setScalar(.01); ark.add(doorGlow);
    doorLight.position.copy(hp).add(new THREE.Vector3(0, 0, .5)); ark.add(doorLight);
    sweep.position.copy(hp).add(new THREE.Vector3(0, 0, .03)); sweep.scale.y = .5; ark.add(sweep);
    hang.copy(hp).applyMatrix4(ark.matrixWorld);
    plat = toonify(fit(platSrc, 1.95), .006, 0x0b0f1c, 0, 1); world.add(plat);   // v5r34: the skiff keeps its materials (it matches its game sprite) and takes the ark's ink line pFl = skiffFlames(plat.children[0].children[0], R.glow);   // v5r9: larger again, so it reads as the hero next to the ark
    platIn.copy(hang).add(new THREE.Vector3(0, 0, -.25));
    platOut.copy(hang).add(new THREE.Vector3(-.4, -.75, 1.5));
    plat.rotation.set(.12, -.35, 0);
    plat.position.copy(kind === 'launch' ? platIn : platOut); plat.scale.setScalar(kind === 'launch' ? .3 : 1);
    if (kind === 'return') {
      // the hull's underside under the forward cargo (a ray up from below in the ark's own frame), the bay flush with it
      const r0 = ark.rotation.clone(); ark.rotation.set(0, 0, 0); ark.position.set(0, 0, 0); ark.updateMatrixWorld(true);
      // sampled along the bow module; the lowest hull point there takes the bay
      const hm = []; ark.traverse(o => { if (o.isMesh && !isIn(o, bay) && o.material && o.material.blending === THREE.NormalBlending && !o.material.transparent) hm.push(o) });
      let bx = ARK_LEN * .36, by = -.4, hit = null;
      for (let k = 0; k < 9; k++) { const x = ARK_LEN * (.26 + k * .02), o0 = ark.localToWorld(new THREE.Vector3(x, -6, 0)), rc = new THREE.Raycaster(o0, ark.localToWorld(new THREE.Vector3(x, 0, 0)).sub(o0).normalize());
        const h = rc.intersectObjects(hm, false)[0]; if (h) { const y = ark.worldToLocal(h.point.clone()).y; if (!hit || y < by) { hit = h; by = y; bx = x } } }
      ark.rotation.copy(r0); ark.updateMatrixWorld(true);
      bayP.set(bx, by - .01, 0); bay.position.copy(bayP); bay.visible = true; ark.add(bay);
      dP2.copy(bayP).add(new THREE.Vector3(0, .1, 0)); dP1.copy(bayP).add(new THREE.Vector3(0, -.85, 0));
      dP0.copy(bayP).add(new THREE.Vector3(-2.6, -2.1, 1.2)); dC.copy(bayP).add(new THREE.Vector3(-.5, -2.0, .4));
      // v5r26: the emissive fallback: the skiff glows faintly with its own colours (emissive map = its base map), so no face of it falls to black
      plat.traverse(o => { if (o.isMesh) { o.material = Array.isArray(o.material) ? o.material.map(m => m.clone()) : o.material.clone(); for (const m of [].concat(o.material)) if (m && 'emissive' in m && m.emissive.getHex() === 0) { if (m.map && !m.emissiveMap) { m.emissiveMap = m.map; m.emissive.setHex(0xffffff); m.emissiveIntensity = .2 } else { m.emissive.setHex(0x2a3040); m.emissiveIntensity = Math.max(m.emissiveIntensity || 0, .5) } } } });
      world.remove(plat); ark.add(plat); plat.scale.setScalar(.315); plat.rotation.set(0, 0, 0); plat.traverse(o => { o.renderOrder = 5 });   // v5r25: after the bay's well, so the skiff shows inside it   // v5r35: 25% smaller, so its pods sit inside the hatch frame
      door.visible = false; sweep.visible = false; doorGlow.position.copy(bayP).add(new THREE.Vector3(0, -.06, 0)); doorLight.position.copy(bayP).add(new THREE.Vector3(0, -.4, 0));
    }
  }

  const WAPP = .23, WOFF = 0, WPB = .62;   // v5r29: the wide approach: aim toward the bay, pull back (WPB), and the view offset (negative: content moves down)
  const APP = 1.05;   // v5r28: how far above the docking angle the camera starts (radians): ~.25 over the skiff on the approach
  // camera: framed from the ark's bounding sphere so it is full size and centred on any aspect
  function frame(t) {
    const w = host.clientWidth || innerWidth, h = host.clientHeight || innerHeight;
    const dpr = Math.min(2, devicePixelRatio || 1);   // v5r11: full 2x, the hull detail and the planet edges stay crisp
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) { renderer.setPixelRatio(dpr); renderer.setSize(w, h, false); canvas.style.width = w + 'px'; canvas.style.height = h + 'px' }
    camera.aspect = w / h;
    const rz = kind === 'return' ? RS.rz : .62; world.rotation.z = camera.aspect < .8 ? rz : camera.aspect < 1.1 ? rz * .4 : 0;   // tall screens: the ark climbs on a diagonal to fill the height
    world.updateMatrixWorld(true);
    // fit the ark's length across the width and its height down the screen, whichever binds (full size on any aspect)
    const vf = THREE.MathUtils.degToRad(34) / 2, hf = Math.atan(Math.tan(vf) * camera.aspect);
    let dist = Math.max(ARK_LEN * .53 * Math.cos(world.rotation.z) / Math.tan(hf), ARK_LEN * .3 / Math.tan(vf)) + ARK_LEN * .2;
    let ang = kind === 'return' ? -.8 + (CS.elev + RS.de + .8) * ease(seg(t, 1.05, 1.85)) + APP * (1 - ease(seg(t, .3, .95))) : .3;   // v5r28: the approach is seen from above (a 3/4 top view on the deck), then the camera cranes down under the belly for the clamps   // camera slightly above (v5r21: the return starts below the belly)
    let target = new THREE.Vector3(0, 0, 0), push = 0, fov = 34;
    if (kind === 'launch') {
      // v5r10: the departure is its own beat: push in on the platform as it clears (1.75-2.4), hold on it while it waits,
      // a flash at 2.55, then a short follow as it leaves (the camera target rides with the platform)
      push = ease(seg(t, 1.75, 2.45));
      const pw = world.localToWorld(platOut.clone().addScaledVector(platGo, Math.pow(seg(t, 2.55, 3.5), 2)));
      target.lerpVectors(new THREE.Vector3(0, 0, 0), pw, push * .95);
      const fo = ease(seg(t, 2.6, 3.5));
      dist *= (1 - .62 * push + .18 * fo) * (camera.aspect > 1.1 ? 1.16 : 1); fov = 34 + 8 * push + 6 * fo;
    } else {
      // v5r20: the docking is its own beat: the camera starts close on the skiff and rides it into the bay (0-1.2 s), then pulls
      // back to the whole ark as the clamps take it and the door closes
      // v5r21: the docking is seen from below and close (the belly, the bay and the skiff rising into it), then the camera swings
      // out to the stop's own setup (pass, flyby or wide) for the warp
      const a = ease(seg(t, 1.05, 1.85)), sk = ark ? ark.localToWorld(dockPos(Math.min(t, 1.4), dTmp).clone()) : new THREE.Vector3();
      const bowW = ark ? ark.localToWorld(new THREE.Vector3(ARK_LEN * .32, 0, 0)) : new THREE.Vector3();
      const bw = ark ? ark.localToWorld(bayP.clone()) : sk; sk.lerp(bw, .2 + .25 * seg(t, .35, .9) + (camera.aspect > 1.1 ? WAPP * (1 - seg(t, .7, 1.05)) : 0));   // v5r29: wide screens aim higher on the approach, so the bay's edge is in the frame (ret_a-d1280 showed the skiff alone over the Moon)   // v5r28: the approach centres on the skiff (the 3/4 top view), the bay comes in as it climbs   // frame the skiff and the bay above it together
      target.lerpVectors(sk, new THREE.Vector3(0, 0, 0).lerp(bowW, RS.bw != null ? RS.bw : CS.bow), a);
      dist *= (.5 + .5 * a) * (1 - .05 * ease(seg(t, .2, 1.2)));
      const w2 = ease(seg(t, 1.9, 3.0)); dist *= 1 + CS.wd * w2; fov = 34 + CS.wf * w2;
      const cz = CS.zoom * (RS.zm || 1); dist *= (a < 1 ? .62 + (cz - .62) * a : cz) * (camera.aspect > 1.1 ? 1.25 + .45 * (1 - a) * ease(seg(t, .5, 1.0)) + WPB * (1 - ease(seg(t, .6, 1.05))) : 1);   // v5r28: not on the approach (from above and that far back the camera rose into the hull)   // v5r25: wide screens see the docking from further back (the hull ran off the top)
    }
    camera.fov = fov;
    // v5r16: the return frames the ark in the lower third, over the planet that fills the bottom of the backdrop
    if (kind === 'return') { const k = (camera.aspect < .8 ? 1 : .6) * (RS.vo != null ? RS.vo : CS.vo) * ease(seg(t, 1.05, 1.85)) - (camera.aspect > 1.1 ? WOFF * (1 - ease(seg(t, .7, 1.05))) : 0); camera.setViewOffset(w, h, 0, -h * k, w, h) }   // v5r29: (wide approach) the view slides up, the skiff sits low and the bay's lip shows at the top
    else { const k = camera.aspect < .8 ? .07 : camera.aspect > 1.1 ? .2 * (1 - .6 * ease(seg(t, 1.75, 2.45))) : .03; camera.setViewOffset(w, h, 0, h * k, w, h) }   // v5r26: wide screens lift the ark higher, so the skiff dropping out under it stays inside the frame (it was cut at the bottom edge)   // v5r17: the launch lifts the ark into the middle third (the backdrop is raised to meet it, so less empty sky on top)
    const drift = kind === 'launch' ? (1 - Math.min(1, t / DUR)) * .12 : .06 * Math.sin(t);
    const sideA = kind === 'return' ? .35 + (CS.side + RS.ds - .35) * ease(seg(t, 1.05, 1.85)) : 0;   // v5r19: the return orbits the camera round the ark per stop
    camera.position.set(target.x + Math.sin(drift * .3 + sideA) * dist * Math.cos(ang), target.y + Math.sin(ang) * dist, target.z + Math.cos(drift * .3 + sideA) * Math.cos(ang) * dist);
    // v5r28: on the approach (camera above the skiff) the camera never rises past the ark's belly (far back on wide screens and Jupiter it went into the hull)
    if (kind === 'return' && ark && bay.visible && t < 1.05) for (let k = 0; k < 24 && ark.worldToLocal(dTmp.copy(camera.position)).y > bayP.y - .35; k++) { ang -= .05; camera.position.set(target.x + Math.sin(drift * .3 + sideA) * dist * Math.cos(ang), target.y + Math.sin(ang) * dist, target.z + Math.cos(drift * .3 + sideA) * Math.cos(ang) * dist) }
    if (kind === 'launch' && t > 2.5 && t < 2.9) { const k = (1 - Math.abs(t - 2.65) / .25) * .025; camera.position.x += (Math.random() - .5) * k; camera.position.y += (Math.random() - .5) * k }
    camera.lookAt(target);
    camera.updateProjectionMatrix();
    if (kind === 'return' && ark && arkPts) fitArk(ease(seg(t, 1.05, 1.85)), target);
  }
  // v5r27: once the return reaches its stop's setup, the camera is framed from the ark's own hull (projected): the distance makes the ark span
  // ~62% of the frame width (inside 55-70% on every stop; never taller than 80% of the frame), and the ark is centred across, so
  // the ring or the nose is never cut (Kuiper's ring ran off the left edge, Mars's ark was ~35% wide). The stop's own angle stays.
  const fP = new THREE.Vector3(), fR = new THREE.Vector3(), fU = new THREE.Vector3(), fO = new THREE.Vector3();
  function spanArk() {
    ark.updateMatrixWorld(true); camera.updateMatrixWorld(true); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (const q of arkPts) { fP.copy(q).applyMatrix4(ark.matrixWorld).project(camera); x0 = Math.min(x0, fP.x); x1 = Math.max(x1, fP.x); y0 = Math.min(y0, fP.y); y1 = Math.max(y1, fP.y) }
    return [x0, x1, y0, y1];
  }
  function fitArk(a, target) {
    if (a <= 0) return;
    const T0 = target.clone(), dir = fO.subVectors(camera.position, target).normalize().clone(), D0 = camera.position.distanceTo(target);
    const sc = ark.matrixWorld.getMaxScaleOnAxis(), Rs = arkR * sc, C = arkC.clone().applyMatrix4(ark.matrixWorld);
    const T = T0.clone(); let D = D0;
    const at = (T, D) => { camera.position.copy(T).addScaledVector(dir, D); camera.lookAt(T); camera.updateMatrixWorld(true); return spanArk() };
    for (let pass = 0; pass < 2; pass++) {
      // the distance: a bisection on the ark's projected size (it shrinks with distance), never inside the ark's bounding sphere
      let lo = Math.max(C.distanceTo(T) + Rs * 1.08, Rs * 1.1), hi = Math.max(lo * 1.5, D0 * 4);
      for (let k = 0; k < 14; k++) { const m = (lo + hi) / 2, [x0, x1, y0, y1] = at(T, m), f = Math.max((x1 - x0) / 2 / .62, (y1 - y0) / 2 / .8); if (f > 1) lo = m; else hi = m }
      D = hi;
      // centre it across (and pull an end back in if it would leave the top or bottom)
      const [x0, x1, y0, y1] = at(T, D), th = Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2);
      camera.matrixWorld.extractBasis(fR, fU, fP);
      let cy = 0; if (y1 > .9) cy = y1 - .9; else if (y0 < -.9) cy = y0 + .9;
      T.addScaledVector(fR, (x0 + x1) / 2 * D * th * camera.aspect).addScaledVector(fU, cy * D * th);
    }
    target.copy(T0).lerp(T, a); at(target, D0 + (D - D0) * a);
  }

  function update(t) {
    if (!ark) return;
    const L = kind === 'launch';
    // hangar door
    const dOpen = L ? outC(seg(t, .25, 1.0)) * (1 - seg(t, 2.4, 3.0) * .7) : outC(seg(t, .6, 1.2)) * (1 - seg(t, 1.9, 2.4));
    door.scale.x = .001 + .42 * dOpen; doorMat.opacity = Math.min(1, 1.6 * dOpen);
    doorGlow.material.opacity = .3 * dOpen; doorGlow.scale.setScalar(.2 + .7 * dOpen); doorLight.intensity = 2.4 * dOpen;   // v5r38: the glow and light capped (the hangar read as a blown-out white rectangle)
    // platform
    if (L) { const u = outC(seg(t, .8, 2.1)), go = Math.pow(seg(t, 2.55, 3.5), 2); plat.position.lerpVectors(platIn, platOut, u); plat.position.addScaledVector(platGo, go); plat.position.y += t > 2.1 && t < 2.55 ? .02 * Math.sin((t - 2.1) * 14) : 0; plat.scale.setScalar(.3 + .7 * u); plat.rotation.z = .08 * Math.sin(t * 2) - .12 * go }
    else {
      // v5r21: nose first along its path (the nose turns up as it comes under the bay), its burn behind it
      dockPos(t, plat.position); dockPos(Math.max(0, t - .03), dTmp); dTop.subVectors(plat.position, dTmp);
      if (dTop.lengthSq() < 1e-6) dTop.set(0, 1, 0); dTop.normalize().lerp(new THREE.Vector3(0, 1, 0), seg(t, .6, .85)).normalize();
      dq.setFromUnitVectors(NOSE, dTop);
      // v5r24: the skiff rolls its top (the cockpit dome, local +y) toward the camera on the way in, so it reads as a ship, not an edge
      { const cl = ark.worldToLocal(camera.position.clone()).sub(plat.position), up = cl.addScaledVector(dTop, -cl.dot(dTop)); if (up.lengthSq() > 1e-6) { up.normalize(); { const tw = .62 * (1 - seg(t, .55, .9)), sd = new THREE.Vector3().crossVectors(dTop, up); up.multiplyScalar(Math.cos(tw)).addScaledVector(sd, Math.sin(tw)).normalize() }   /* v5r28: on the approach the deck turns ~35 deg off the lens (a 3/4 view: the deck and one flank, not a flat plan) */ const Z = dTop.clone().negate(), X = new THREE.Vector3().crossVectors(up, Z); rq.setFromRotationMatrix(rm.makeBasis(X, up, Z)); dq.slerp(rq, .8 * (1 - seg(t, 1.0, 1.4))) } }
      plat.quaternion.copy(dq); plat.visible = t < 1.4;
      { const on = (1 - seg(t, 1.3, 1.5)) * (RL ? 1 : .8), pw = plat.getWorldPosition(sTmp), cd = sTmp2.copy(camera.position).sub(pw).normalize();   // v5r26: the skiff's fill (from the camera side and below) and rim (from behind)
        sFill.intensity = 2.6 * on; sRim.intensity = 2.2 * on; sFill.target.position.copy(pw); sRim.target.position.copy(pw); sFill.target.updateMatrixWorld(); sRim.target.updateMatrixWorld();
        sFill.position.copy(pw).addScaledVector(cd, 4).add(sDown); sRim.position.copy(pw).addScaledVector(cd, -5).add(sUp) }
      const op = outC(seg(t, .3, .8)) * (1 - ease(seg(t, 1.45, 1.9)));
      for (const l of leaves) l.position.x = Math.sign(l.position.x) * (BW / 4 + BW / 2 * op);
      bayLit.color.setScalar(.25 + .75 * op); wellMat.color.setScalar(.3 + .7 * op); doorLight.intensity = 3.2 * op; doorGlow.material.opacity = .28 * op; doorGlow.scale.setScalar(.3 + .6 * op);   // v5r23: the bay glow capped (it blew out to white)
      bay.visible = t < 1.95;   // v5r23: once the doors have shut the bay leaves the shot (from the side and below it read as a black plate on the hull)
      const docked = t > 1.4;
      for (const g of guides) { const ph = (t * 3 - g.userData.k / 6) % 1; g.material.color.setHex(docked ? 0x6dff9a : 0xffb040); g.material.opacity = op * (docked ? .8 * (1 - seg(t, 1.4, 1.55)) : .25 + .75 * Math.max(0, 1 - ph * 3)) }   // v5r38: along the bay only, small, and out once docked (they lay as soft green blobs on the teal container in ret_dock)
      const reach = outC(seg(t, .72, .95)), pull = ease(seg(t, .95, 1.4)), L = Math.max(.02, (bayP.y - (dP1.y + (dP2.y - dP1.y) * pull) - .2) * reach);   // the jaws hold the skiff's nose all the way in
      for (const A of arms) { A.g.visible = reach > .01 && t < 1.7; A.arm.scale.y = L; A.jaw.position.y = -L; A.jaw.rotation.z = A.sg * .5 * (1 - seg(t, .9, 1.0)); A.lamp.position.set(A.sg * .06, -L, .1); A.lamp.material.color.setHex(t > .95 ? 0x6dff9a : 0xffa640); A.lamp.material.opacity = reach * .8 }
    }
    // light sweep across the hangar mouth (return)
    if (!L) { const u = seg(t, 1.2, 1.75); sweep.material.opacity = u > 0 && u < 1 ? Math.sin(u * Math.PI) : 0; sweep.position.x = 2.1 - .25 + .5 * u }
    // engines: flare (launch) or spool (return)
    const e = L ? outC(seg(t, 1.5, 2.1)) : ease(seg(t, 1.5, 2.3));
    const flick = 1 + .08 * Math.sin(t * 61) + .05 * Math.sin(t * 37);
    for (const en of engines) { en.cone.scale.set(.3 + 1.7 * e * flick, .6 + .6 * e, .6 + .6 * e); en.plume.scale.set(.3 + 1.4 * e * (2 - flick), .6 + .7 * e, .6 + .7 * e); en.core.material.opacity = Math.min(1, 1.2 * e); en.core.scale.setScalar(.25 + .65 * e * flick) }
    flameMat.uniforms.op.value = 1.1 * e; plumeMat.uniforms.op.value = .55 * e; engLight.intensity = 10 * e;
    // ark drift: launch eases forward as the engines bite; return holds then leaps into the warp
    if (L) ark.position.set(.5 * Math.pow(seg(t, 1.9, 3.0), 2), 0, 0); else ark.position.copy(dTmp.set(1, 0, 0).applyEuler(ark.rotation)).multiplyScalar(3 * Math.pow(seg(t, 2.3, 3.0), 2));   // v5r21: the return's leap runs along the nose
    ark.rotation.z = .02 * Math.sin(t * .9);
    // v5r29: the skiff's own nozzle flames: lit from the release on the launch, on the approach of the return until the clamps take it
    if (plat) flameSet(pFl, L ? Math.max(.35 * seg(t, 1.45, 1.65) * (1 - seg(t, 1.9, 2.2)), seg(t, 2.3, 2.55)) * (1 - seg(t, 3.3, 3.5)) : (plat.visible ? 1 - seg(t, .72, .95) : 0), t);
    // separation flare and the platform's own burn (launch)
    if (L && plat) { const sp = Math.max(0, 1 - Math.abs(t - 1.5) / .22, 1.3 * (1 - Math.abs(t - 2.55) / .18)), bn = Math.max(seg(t, 1.45, 1.65) * .6, seg(t, 2.4, 2.6)) * (1 - seg(t, 3.3, 3.5));
      plat.getWorldPosition(sepFlare.position); sepFlare.position.z -= .6; sepFlare.material.opacity = Math.min(.32, sp * .4); sepFlare.scale.setScalar(.6 + 2.8 * sp);   // v5r11: behind the platform and capped, so it never washes the hull out
      plat.getWorldPosition(sepBurn.position); sepBurn.position.x -= .35 * plat.scale.x; sepBurn.material.opacity = bn * (1 + .15 * Math.sin(t * 53)); sepBurn.scale.setScalar(.6 + 1.2 * bn) }
    else if (!L && plat && plat.visible) { const bn = 1 - seg(t, .7, .9); plat.getWorldPosition(sepBurn.position); sepBurn.position.add(dTmp.copy(NOSE).applyQuaternion(plat.getWorldQuaternion(dq)).multiplyScalar(-.75)); sepBurn.material.opacity = .6 * bn; sepBurn.scale.setScalar(.4 + .45 * bn); sepFlare.material.opacity = 0 }   // v5r28: smaller and softer (seen from above on the approach it washed out a third of the frame)
    else { sepFlare.material.opacity = 0; sepBurn.material.opacity = 0 }
    if (L && plat) {
      const dir = platOut.clone().sub(hang), full = dir.length(); dir.normalize();
      const perp = new THREE.Vector3().crossVectors(dir, new THREE.Vector3(0, 0, 1)).normalize();
      const reach = outC(seg(t, 1.8, 2.12)) * (1 - ease(seg(t, 2.66, 3.0))), open = outC(seg(t, 2.52, 2.66)), held = t >= 2.08 && t < 2.55;
      const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(1, 0, 0), dir);
      clamps.forEach((c, i) => { const sg = i ? -1 : 1, off = .3 + .28 * open; c.g.visible = reach > .02;
        c.g.position.copy(hang).addScaledVector(perp, sg * off); c.g.quaternion.copy(q);
        c.arm.scale.x = Math.max(.01, full * reach * .9); c.jaw.position.set(full * reach * .9, -sg * (.06 - .05 * open), 0); c.jaw.rotation.z = -sg * .5 * open;
        c.lamp.position.set(full * reach * .9, sg * .08, .08); c.lamp.material.color.setHex(t < 2.45 ? 0xffa640 : 0x7dff9a);
        c.lamp.material.opacity = reach * (held ? .75 + .25 * Math.sin(t * 18) : .55); c.lamp.scale.setScalar(.22) });
      const th = Math.max(.35 * seg(t, 2.3, 2.5), 1 - .25 * seg(t, 2.9, 3.5)) * seg(t, 2.3, 2.62);
      const on = th > .01;
      if (on && !pBack) { pBack = platGo.clone().negate().normalize(); pQ = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(-1, 0, 0), pBack) }
      const fk = 1 + .12 * Math.sin(t * 71) + .06 * Math.sin(t * 43);
      pGlow.forEach((s, i) => { s.visible = on; if (!on) return;   // behind the skiff, along its line of flight, each glow wider and dimmer
        s.position.copy(plat.position).addScaledVector(pBack, (.5 + .26 * i * (.6 + .6 * th)) * plat.scale.x);
        s.material.opacity = th * (.26 - .04 * i) * fk; /* v5r16: capped and warm, the burn never blooms the hull to white */ s.scale.setScalar((.34 + .1 * i) * (.6 + .5 * th) * plat.scale.x * fk) });
    } else { for (const c of clamps) c.g.visible = false; pFlame.visible = false; for (const s of pGlow) s.visible = false }
    if (L && plat) { sepBurn.scale.multiplyScalar(1.1); sepBurn.material.opacity = Math.min(.24, sepBurn.material.opacity) }
    // engine trail: where the platform was a moment ago, fading back along its path
    for (let i = 0; i < trail.length; i++) { const s = trail[i], tj = t - (i + 1) * .045;
      const u = L ? outC(seg(tj, .8, 2.1)) : ease(seg(tj, 0, 1.35)), on = L ? seg(t, 1.45, 1.6) * (1 - seg(t, 3.3, 3.5)) : (1 - seg(t, .9, 1.35));
      if (!plat || on <= 0 || !L) { s.material.opacity = 0; continue }   // v5r21: the return has no trail (the skiff now rides the ark's own frame)
      tv.lerpVectors(L ? platIn : platOut, L ? platOut : platIn, u); if (L) tv.addScaledVector(platGo, Math.pow(seg(tj, 2.55, 3.5), 2)); world.localToWorld(s.position.copy(tv)); s.position.x += (L ? -1 : 1) * (.5 + i * .17) * plat.scale.x; s.position.y += (L ? -1 : 1) * i * .03;
      const k = 1 - i / trail.length; s.material.opacity = .9 * on * k; s.scale.setScalar((.16 + .5 * k) * plat.scale.x) }   // v5r9: a denser streak behind the platform
    // flash
    const fl = L ? Math.max(0, 1 - Math.abs(t - 2.58) / .2) : Math.max(0, 1 - Math.abs(t - 2.55) / .3);
    flash.material.opacity = fl * .26; flash.scale.setScalar(1.5 + 3 * fl);
    renderer.toneMappingExposure = L ? 1 - .3 * Math.max(fl, Math.max(0, 1 - Math.abs(t - 2.55) / .3)) : 1;   // v5r11: exposure dips through the flare (no blown-out platform)
    flash.position.copy(camera.position).add(camera.getWorldDirection(new THREE.Vector3()).multiplyScalar(2));
    // warp streaks (return)
    const w = L ? 0 : seg(t, 1.9, 3.0);
    streakMat.opacity = w > 0 ? Math.min(1, w * 2.2) : 0;
    { const D = RET_DISC[opts.stop]; if (D && kind === 'return') { const cw = host.clientWidth || innerWidth, ch = host.clientHeight || innerHeight, wd = cw > ch * 1.05, d = wd ? D.w : D.p, iw = wd ? 1920 : 1080, ih = wd ? 1080 : 2340, sc = Math.max(cw / iw, ch / ih) * 1.02, ox = (cw - iw * sc) / 2, oy = (ch - ih * sc) / 2, pr = renderer.getPixelRatio();
      streakMat.uniforms.uP.value.set((ox + d[0] * iw * sc) * pr, (ch - (oy + d[1] * ih * sc)) * pr, d[2] * iw * sc * pr, 1) } }
    if (w > 0) {
      // the ark's nose direction in the world; streaks lie parallel to it in a tube round the ark and stream from bow to stern
      fwd.set(1, 0, 0).applyQuaternion(ark.getWorldQuaternion(new THREE.Quaternion())).normalize();
      up1.set(0, 1, 0).cross(fwd); if (up1.lengthSq() < 1e-4) up1.set(0, 0, 1).cross(fwd); up1.normalize(); up2.crossVectors(fwd, up1).normalize();
      const c0 = ark.getWorldPosition(new THREE.Vector3()); camera.getWorldPosition(cpos);
      for (let i = 0; i < NS; i++) {
        const s = sv[i]; s.z -= s.s * (.25 + 2.2 * w) / 60 * .9; if (s.z < -22) s.z += 44;
        const R0 = 1.6 + s.r * 1.5, len = (.4 + 7 * w * w) * s.k;
        hp0.copy(c0).addScaledVector(up1, Math.cos(s.a) * R0).addScaledVector(up2, Math.sin(s.a) * R0).addScaledVector(fwd, s.z);
        hp1.copy(hp0).addScaledVector(fwd, -len);
        const nc = Math.min(hp0.distanceTo(cpos), hp1.distanceTo(cpos), hp0.clone().lerp(hp1, .5).distanceTo(cpos));   // v5r27: a streak that passes by the lens would smear into a band across the frame: it fades out near the camera
        sd.subVectors(cpos, hp0).cross(fwd).normalize().multiplyScalar(s.wd * 4.2 * (.6 + w) * Math.min(1, Math.max(0, (nc - 2.5) / 2)));   // wider, as the soft edge eats into it
        sp.set([hp0.x - sd.x, hp0.y - sd.y, hp0.z - sd.z, hp0.x + sd.x, hp0.y + sd.y, hp0.z + sd.z, hp1.x - sd.x * .3, hp1.y - sd.y * .3, hp1.z - sd.z * .3, hp1.x + sd.x * .3, hp1.y + sd.y * .3, hp1.z + sd.z * .3], i * 12);   // tapered to a third at the tail
      }
    }
    sg.attributes.position.needsUpdate = true;
    if (opts.onPhase) opts.onPhase(t);
  }

  let t0 = 0;
  const tick = now => {
    if (stopped) return;
    if (!t0) t0 = now;
    const t = opts.at != null ? opts.at : (now - t0) / 1000;
    const D = kind === 'launch' ? DUR_L : DUR; frame(Math.min(t, D)); update(Math.min(t, D));
    renderer.render(scene, camera);
    if (opts.at == null && t >= D) { finish(false); return }
    raf = requestAnimationFrame(tick);
  };
  function finish(failed) { if (stopped) return; stopped = true; cancelAnimationFrame(raf); cleanup(); resolveDone(!!failed) }
  function cleanup() {
    scene.traverse(o => { if (o.geometry && o !== ark && !(ark && isIn(o, ark)) && !(plat && isIn(o, plat))) o.geometry.dispose() });
    flameMat.dispose(); plumeMat.dispose(); doorMat.dispose(); doorTex.dispose(); streakMat.dispose(); bayMet.dispose(); leafMat.dispose(); leafMatIn.dispose(); bayLit.dispose(); edgeMat.dispose(); maskMat.dispose(); clearMat.dispose(); wellMat.dispose(); wellTex.dispose(); bayTex[0].dispose(); bayTex[1].dispose(); inTex.dispose(); bay.traverse(o => { if (o.geometry) o.geometry.dispose(); if (o.isSprite) o.material.dispose() }); pfMat.dispose(); pFlame.geometry.dispose(); clampMat.dispose(); for (const c of clamps) { c.arm.geometry.dispose(); c.jaw.geometry.dispose() }
    renderer.setAnimationLoop(null); renderer.clear();
    if (canvas.parentNode) canvas.parentNode.removeChild(canvas);
  }
  function isIn(o, root) { while (o) { if (o === root) return true; o = o.parent } return false }

  ready.then(([a, p, tx]) => {
    if (stopped) return;
    try { stage(a, p, tx) } catch (e) { finish(true); return }
    // compile first so the first frame does not hitch, then run
    const go = () => { if (!stopped) raf = requestAnimationFrame(tick) };
    (renderer.compileAsync ? renderer.compileAsync(scene, camera).catch(() => { }) : Promise.resolve()).then(() => Promise.resolve(opts.onReady ? opts.onReady() : 0)).then(go);   // v5r27: onReady may return a promise (the page waits for the stop backdrop), the clock starts after it
  }, () => finish(true));

  return { done, stop: () => finish(false), seek: t => { opts.at = t } };
}
