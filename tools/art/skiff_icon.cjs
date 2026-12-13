// v5r29: tools/art/skiff_icon.cjs: the same bake at 512x512 for the small reward-list icon (art/ships/ship-skiff.webp), a 3/4 view
// node tools/art/skiff_icon.cjs $(npm root -g) [el] [yaw] [r]   (OUT=/tmp/r29h/ -> ship-skiff.png; then PIL to webp)
// (from skiff_hero.cjs) v5r12: the home cradle shows the same ship as the play paddle: models/ships/skiff.glb (the V-wing) baked to
// art/ships/skiff-hero.webp (1280x720, transparent), nose away from the viewer like in play, seen from behind and above.
// v5r28: an optional camera distance (argv 5; the shipped hero frames match r 3.65, then a shift: tools/art/skiff_hero_fit.py)
// node tools/art/skiff_hero.cjs $(npm root -g) [el] [yaw] [r]   (static server on 8766, three in /tmp/t4 like tools/shots); then cwebp/PIL to webp
const {chromium}=require(process.argv[2]+'/playwright');const fs=require('fs');const L='/tmp/t4/node_modules/three/';
const OUT=process.env.OUT||'/tmp/art12/';
const HTML=`<!doctype html><html><body style="margin:0;background:transparent"><canvas id="c" width="512" height="512"></canvas>
<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
const R=new THREE.WebGLRenderer({canvas:document.getElementById('c'),alpha:true,antialias:true,preserveDrawingBuffer:true});R.setClearColor(0,0);R.outputColorSpace=THREE.SRGBColorSpace;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=1.0;
const pm=new THREE.PMREMGenerator(R);const env=pm.fromScene(new RoomEnvironment(),.04).texture;
window.bake=async(el,yaw,rr)=>{const sc=new THREE.Scene();sc.environment=env;sc.environmentIntensity=.6;
 sc.add(new THREE.HemisphereLight(0xdfe8ff,0x1a2030,1.0));const d=new THREE.DirectionalLight(0xfff0dc,2.4);d.position.set(-3,6,4);sc.add(d);const d2=new THREE.DirectionalLight(0x7fe0ff,1.4);d2.position.set(5,2,-4);sc.add(d2);
 const gl=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/models/ships/skiff.glb');const m=gl.scene;
 const box=new THREE.Box3().setFromObject(m),c=new THREE.Vector3(),z=new THREE.Vector3();box.getCenter(c);box.getSize(z);m.position.sub(c);
 const g=new THREE.Group();g.add(m);const s=2/Math.max(z.x,z.y,z.z);g.scale.setScalar(s);g.rotation.y=Math.PI/2+yaw;sc.add(g);   // nose (+x) away from the camera
 const cam=new THREE.PerspectiveCamera(24,1,.1,50);const r=rr||6.2;cam.position.set(0,Math.sin(el)*r,Math.cos(el)*r);cam.lookAt(0,0,0);
 R.render(sc,cam);return R.domElement.toDataURL('image/png')};
window.ready=1;
</script></body></html>`;
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:512,height:512}});
 await p.route(/\/three\//,r=>{const u=r.request().url();r.fulfill({body:fs.readFileSync(L+u.split('/three/')[1]),contentType:'application/javascript'})});
 await p.route(/__bake\.html/,r=>r.fulfill({body:HTML,contentType:'text/html'}));
 await p.goto('http://127.0.0.1:8766/__bake.html');await p.waitForFunction(()=>window.ready);
 const u=await p.evaluate(([e,y,r])=>window.bake(e,y,r),[+(process.argv[3]||.62),+(process.argv[4]||0),+(process.argv[5]||0)]);fs.writeFileSync(OUT+'ship-skiff.png',Buffer.from(u.split(',')[1],'base64'));console.log('ok');
 await b.close()})();
