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

function init() {
  const canvas = document.createElement('canvas');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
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

export function preload() {
  try { if (!R) R = init() } catch (e) { return Promise.reject(e) }
  return Promise.all([load('models/ark/ark-meshy.glb'), load('models/ships/skiff.glb')]);
}

// opts: { kind:'launch'|'return', host: element to put the canvas in, onPhase(name), ark: {flip}, test }
// returns { done: Promise, stop() }
// v5r19: one camera per return stop: the ark's angle (pitch, yaw, roll), the camera's height (elev, radians) and its swing round
// the ark (side), how close (zoom: .66 is about 1.5x the v5r18 size), how low in the frame (low) and a sideways shift (dx)
// v5r20: three camera setups across the stops, not one diagonal: 'track' (the 3/4 side view, the ark on the diagonal), 'bow'
// (low and ahead: the nose comes at the camera, the ark level across the frame) and 'over' (high above, looking down the ark's
// back onto the planet). rz is the ark's climb on tall screens (the old fixed .62).
const RET_SHOT = {
  earth:   { cam: 'track', pitch: .06, yaw: -.68, roll: 0,    elev: .3,  side: 0,    zoom: .66, low: 1,   dx: 0,    rz: .62 },
  moon:    { cam: 'bow',   pitch: .04, yaw: .55,  roll: .05,  elev: -.12, side: .2,  zoom: .74, low: .7,  dx: .02,  rz: .12 },
  mars:    { cam: 'over',  pitch: -.5, yaw: -.3,  roll: -.1,  elev: 1.0, side: -.2,  zoom: .7,  low: 1.1, dx: -.03, rz: .35 },
  belt:    { cam: 'track', pitch: .14, yaw: -.5,  roll: .16,  elev: .12, side: .2,   zoom: .62, low: .9,  dx: 0,    rz: .62 },
  jupiter: { cam: 'bow',   pitch: .02, yaw: .7,   roll: -.06, elev: -.1, side: -.25, zoom: .74, low: 1.1, dx: .04,  rz: .1 },
  saturn:  { cam: 'over',  pitch: -.45, yaw: -.4, roll: .1,   elev: .95, side: .3,   zoom: .7,  low: 1.1, dx: -.02, rz: .3 },
  neptune: { cam: 'track', pitch: -.04, yaw: -.9, roll: -.12, elev: .5,  side: -.15, zoom: .7,  low: 1,   dx: .03,  rz: .62 },
  kuiper:  { cam: 'bow',   pitch: .1,  yaw: .5,   roll: .15,  elev: -.08, side: .4,  zoom: .72, low: .85, dx: -.04, rz: .15 },
};
export function play(opts) {
  if (!R) R = init();
  const { renderer, canvas } = R;
  const host = opts.host; host.prepend(canvas); canvas.className = 'cine3d';
  const kind = opts.kind === 'return' ? 'return' : 'launch';
  const RS = RET_SHOT[opts.stop] || RET_SHOT.earth;
  let stopped = false, raf = 0, resolveDone;
  const done = new Promise(r => { resolveDone = r });
  const ready = Promise.all([load('models/ark/ark-meshy.glb'), load('models/ships/skiff.glb')]);

  const scene = new THREE.Scene(); scene.environment = R.env; scene.environmentIntensity = .22;
  const camera = new THREE.PerspectiveCamera(34, 1, .05, 200);
  // light rig: warm key from the front left and above, cool rim from behind right, a dim blue fill from below
  scene.add(new THREE.HemisphereLight(0x9fb8ff, 0x140c08, .3));
  const key = new THREE.DirectionalLight(0xffcf9a, 1.7); key.position.set(-4, 5, 6); scene.add(key);
  const rim = new THREE.DirectionalLight(0x7cc8ff, 2.6); rim.position.set(5, 2, -6); scene.add(rim);
  const rim2 = new THREE.DirectionalLight(0x4fd6c8, 1.2); rim2.position.set(-6, -1, -5); scene.add(rim2);

  const ARK_LEN = 6;
  const world = new THREE.Group(); scene.add(world);
  const fx = new THREE.Group(); scene.add(fx);
  // hangar door light: a warm slab on the ark's flank that opens (scales up) and a glow sprite on it
  const doorMat = new THREE.MeshBasicMaterial({ color: 0xffd9a0, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide });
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
  const sepBurn = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: 0x9fe8ff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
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
  let pBack = null, pQ = null;
  // v5r8: the platform's engine trail: glows laid back along its own path (computed from the timeline, so seeking works)
  const trail = []; for (let i = 0; i < 16; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: R.glow, color: i < 2 ? 0xdff8ff : 0x7fdcff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false })); s.renderOrder = 8; scene.add(s); trail.push(s) }
  const tv = new THREE.Vector3();
  // light sweep (return): a thin bright bar that crosses the hangar mouth
  const sweep = new THREE.Mesh(new THREE.PlaneGeometry(.06, 1), new THREE.MeshBasicMaterial({ color: 0xbff4ff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide }));
  // warp streaks (return): v5r17: one radial set from one vanishing point (the view's centre, where the ark sits), each a thin
  // wedge with its own width, length and tint (gold, white, a few cyan), bright at the head and gone at the tail
  const NS = 150, sp = new Float32Array(NS * 12), sv = [], scol = new Float32Array(NS * 12), sidx = [];
  const TINT = [[1, .8, .5], [1, .92, .78], [.7, .9, 1], [1, .72, .42]];
  for (let i = 0; i < NS; i++) { const a = Math.random() * Math.PI * 2, r = .7 + Math.pow(Math.random(), .7) * 4.6, k = .35 + Math.random() * 1.3, c = TINT[Math.random() < .14 ? 2 : Math.random() < .5 ? 0 : Math.random() < .5 ? 1 : 3];
    const e = Math.min(1, Math.max(0, (r - .8) / 2.2)), b = (.25 + .75 * e * e) * (.5 + Math.random() * .5);
    sv.push({ a, r, k, z: Math.random() * 44 - 22, s: 18 + Math.random() * 26, wd: .003 + Math.pow(Math.random(), 2.4) * .018 });
    scol.set([c[0] * b, c[1] * b, c[2] * b, c[0] * b, c[1] * b, c[2] * b, 0, 0, 0, 0, 0, 0], i * 12); const o = i * 4; sidx.push(o, o + 1, o + 2, o + 1, o + 3, o + 2) }
  const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3)); sg.setAttribute('color', new THREE.BufferAttribute(scol, 3)); sg.setIndex(sidx);
  // pure light: add to what is behind and leave the canvas alpha alone (plain additive darkens the CSS backdrop on a transparent canvas)
  const streakMat = new THREE.MeshBasicMaterial({ color: 0xffffff, vertexColors: true, transparent: true, opacity: 0, premultipliedAlpha: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor, depthWrite: false, depthTest: false, side: THREE.DoubleSide });
  const streaks = new THREE.Mesh(sg, streakMat); streaks.frustumCulled = false; streaks.renderOrder = 7; scene.add(streaks); scene.add(camera);   // v5r20: in world space, along the ark's heading
  const fwd = new THREE.Vector3(), up1 = new THREE.Vector3(), up2 = new THREE.Vector3(), cpos = new THREE.Vector3(), sd = new THREE.Vector3(), hp0 = new THREE.Vector3(), hp1 = new THREE.Vector3();

  let ark = null, plat = null, platGo = new THREE.Vector3(-2.6, -.5, 2.2), tail = new THREE.Vector3(), hang = new THREE.Vector3(), platIn = new THREE.Vector3(), platOut = new THREE.Vector3(), engY = [0, 0];
  function stage(arkSrc, platSrc) {
    ark = fit(arkSrc, ARK_LEN, true); world.add(ark);
    // a 3/4 hero angle: nose to the right and slightly toward the camera (v5r19: each return stop has its own angle)
    ark.rotation.set(.06, -.68, 0);
    if (kind === 'return') ark.rotation.set(RS.pitch, RS.yaw, RS.roll);
    ark.updateMatrixWorld(true);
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
    plat = fit(platSrc, 1.95); world.add(plat);   // v5r9: larger again, so it reads as the hero next to the ark
    platIn.copy(hang).add(new THREE.Vector3(0, 0, -.25));
    platOut.copy(hang).add(new THREE.Vector3(-.4, -.75, 1.5));
    plat.rotation.set(.12, -.35, 0);
    plat.position.copy(kind === 'launch' ? platIn : platOut); plat.scale.setScalar(kind === 'launch' ? .3 : 1);
  }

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
    const ang = kind === 'return' ? RS.elev : .3;   // camera slightly above
    let target = new THREE.Vector3(0, 0, 0), push = 0, fov = 34;
    if (kind === 'launch') {
      // v5r10: the departure is its own beat: push in on the platform as it clears (1.75-2.4), hold on it while it waits,
      // a flash at 2.55, then a short follow as it leaves (the camera target rides with the platform)
      push = ease(seg(t, 1.75, 2.45));
      const pw = world.localToWorld(platOut.clone().addScaledVector(platGo, Math.pow(seg(t, 2.55, 3.5), 2)));
      target.lerpVectors(new THREE.Vector3(0, 0, 0), pw, push * .95);
      const fo = ease(seg(t, 2.6, 3.5));
      dist *= 1 - .62 * push + .18 * fo; fov = 34 + 8 * push + 6 * fo;
    } else {
      // v5r20: the docking is its own beat: the camera starts close on the skiff and rides it into the bay (0-1.2 s), then pulls
      // back to the whole ark as the clamps take it and the door closes
      const a = ease(seg(t, .75, 1.6)), sk = world.localToWorld(platOut.clone().lerp(platIn, ease(seg(t, 0, 1.35))));
      target.lerpVectors(sk, new THREE.Vector3(0, 0, 0), a);
      dist *= (.42 + .58 * a) * (1.1 - .06 * ease(seg(t, .2, 1.7)) * (1 - ease(seg(t, 1.9, 2.4))));   // v5r9: a slight push as the platform docks, the whole ark (bow too) stays in frame
      const w2 = ease(seg(t, 1.9, 3.0)); dist *= 1 + .25 * w2; fov = 34 + 22 * w2;
      dist *= RS.zoom * (camera.aspect > 1.1 ? 1.28 : 1);   // v5r19: the ark about 1.5x larger in the return (a little less on wide screens, where it already spans the width)
    }
    camera.fov = fov;
    // v5r16: the return frames the ark in the lower third, over the planet that fills the bottom of the backdrop
    if (kind === 'return') { const k = (camera.aspect < .8 ? .2 : .1) * RS.low; camera.setViewOffset(w, h, -w * RS.dx * (camera.aspect < .8 ? .5 : 1), -h * k, w, h) }
    else { const k = camera.aspect < .8 ? .07 : .03; camera.setViewOffset(w, h, 0, h * k, w, h) }   // v5r17: the launch lifts the ark into the middle third (the backdrop is raised to meet it, so less empty sky on top)
    const drift = kind === 'launch' ? (1 - Math.min(1, t / DUR)) * .12 : .06 * Math.sin(t);
    const sideA = kind === 'return' ? RS.side : 0;   // v5r19: the return orbits the camera round the ark per stop
    camera.position.set(target.x + Math.sin(drift * .3 + sideA) * dist * Math.cos(ang), target.y + Math.sin(ang) * dist, target.z + Math.cos(drift * .3 + sideA) * Math.cos(ang) * dist);
    if (kind === 'launch' && t > 2.5 && t < 2.9) { const k = (1 - Math.abs(t - 2.65) / .25) * .025; camera.position.x += (Math.random() - .5) * k; camera.position.y += (Math.random() - .5) * k }
    camera.lookAt(target);
    camera.updateProjectionMatrix();
  }

  function update(t) {
    if (!ark) return;
    const L = kind === 'launch';
    // hangar door
    const dOpen = L ? outC(seg(t, .25, 1.0)) * (1 - seg(t, 2.4, 3.0) * .7) : outC(seg(t, .6, 1.2)) * (1 - seg(t, 1.9, 2.4));
    door.scale.x = .001 + .42 * dOpen; doorMat.opacity = .9 * dOpen;
    doorGlow.material.opacity = .85 * dOpen; doorGlow.scale.setScalar(.2 + 1.1 * dOpen); doorLight.intensity = 6 * dOpen;
    // platform
    if (L) { const u = outC(seg(t, .8, 2.1)), go = Math.pow(seg(t, 2.55, 3.5), 2); plat.position.lerpVectors(platIn, platOut, u); plat.position.addScaledVector(platGo, go); plat.position.y += t > 2.1 && t < 2.55 ? .02 * Math.sin((t - 2.1) * 14) : 0; plat.scale.setScalar(.3 + .7 * u); plat.rotation.z = .08 * Math.sin(t * 2) - .12 * go }
    else { const u = ease(seg(t, 0, 1.35)); plat.position.lerpVectors(platOut, platIn, u); plat.scale.setScalar(1 - .7 * u); plat.visible = u < .995 }
    // light sweep across the hangar mouth (return)
    if (!L) { const u = seg(t, 1.2, 1.75); sweep.material.opacity = u > 0 && u < 1 ? Math.sin(u * Math.PI) : 0; sweep.position.x = 2.1 - .25 + .5 * u }
    // engines: flare (launch) or spool (return)
    const e = L ? outC(seg(t, 1.5, 2.1)) : ease(seg(t, 1.5, 2.3));
    const flick = 1 + .08 * Math.sin(t * 61) + .05 * Math.sin(t * 37);
    for (const en of engines) { en.cone.scale.set(.3 + 1.7 * e * flick, .6 + .6 * e, .6 + .6 * e); en.plume.scale.set(.3 + 1.4 * e * (2 - flick), .6 + .7 * e, .6 + .7 * e); en.core.material.opacity = Math.min(1, 1.2 * e); en.core.scale.setScalar(.25 + .65 * e * flick) }
    flameMat.uniforms.op.value = 1.1 * e; plumeMat.uniforms.op.value = .55 * e; engLight.intensity = 10 * e;
    // ark drift: launch eases forward as the engines bite; return holds then leaps into the warp
    ark.position.x = L ? .5 * Math.pow(seg(t, 1.9, 3.0), 2) : 3 * Math.pow(seg(t, 2.3, 3.0), 2);
    ark.rotation.z = .02 * Math.sin(t * .9);
    // separation flare and the platform's own burn (launch)
    if (L && plat) { const sp = Math.max(0, 1 - Math.abs(t - 1.5) / .22, 1.3 * (1 - Math.abs(t - 2.55) / .18)), bn = Math.max(seg(t, 1.45, 1.65) * .6, seg(t, 2.4, 2.6)) * (1 - seg(t, 3.3, 3.5));
      plat.getWorldPosition(sepFlare.position); sepFlare.position.z -= .6; sepFlare.material.opacity = Math.min(.32, sp * .4); sepFlare.scale.setScalar(.6 + 2.8 * sp);   // v5r11: behind the platform and capped, so it never washes the hull out
      plat.getWorldPosition(sepBurn.position); sepBurn.position.x -= .35 * plat.scale.x; sepBurn.material.opacity = bn * (1 + .15 * Math.sin(t * 53)); sepBurn.scale.setScalar(.6 + 1.2 * bn) }
    else if (!L && plat && plat.visible) { const bn = 1 - seg(t, .9, 1.35); plat.getWorldPosition(sepBurn.position); sepBurn.position.x += .4 * plat.scale.x; sepBurn.material.opacity = .85 * bn; sepBurn.scale.setScalar(.6 + .8 * bn); sepFlare.material.opacity = 0 }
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
      if (!plat || on <= 0 || (!L && !plat.visible)) { s.material.opacity = 0; continue }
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
        sd.subVectors(cpos, hp0).cross(fwd).normalize().multiplyScalar(s.wd * 2.6 * (.6 + w));
        sp.set([hp0.x - sd.x, hp0.y - sd.y, hp0.z - sd.z, hp0.x + sd.x, hp0.y + sd.y, hp0.z + sd.z, hp1.x, hp1.y, hp1.z, hp1.x, hp1.y, hp1.z], i * 12);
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
    flameMat.dispose(); plumeMat.dispose(); doorMat.dispose(); streakMat.dispose(); pfMat.dispose(); pFlame.geometry.dispose(); clampMat.dispose(); for (const c of clamps) { c.arm.geometry.dispose(); c.jaw.geometry.dispose() }
    renderer.setAnimationLoop(null); renderer.clear();
    if (canvas.parentNode) canvas.parentNode.removeChild(canvas);
  }
  function isIn(o, root) { while (o) { if (o === root) return true; o = o.parent } return false }

  ready.then(([a, p]) => {
    if (stopped) return;
    try { stage(a, p) } catch (e) { finish(true); return }
    // compile first so the first frame does not hitch, then run
    const go = () => { if (!stopped) raf = requestAnimationFrame(tick) };
    (renderer.compileAsync ? renderer.compileAsync(scene, camera).catch(() => { }) : Promise.resolve()).then(() => { if (opts.onReady) opts.onReady(); go() });
  }, () => finish(true));

  return { done, stop: () => finish(false), seek: t => { opts.at = t } };
}
