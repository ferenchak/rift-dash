// v5r10: bake the victory chest as two whole images per tier, closed and open (art/chests/vic-<tier>[-open].webp), from the
// chest GLBs: the mesh is split at its rim plane, the lid hinges back on its rear edge, the mouth glows. The victory card
// crossfades closed -> open, so there is never a cut through a flat sprite.
// v5r15: worn painted steel and brushed trim under the rocks' light rig; webp: python3 -c PIL resize 384, quality 86
// node tools/art/chest_open.cjs $(npm root -g) [seam fraction]   (static server on 8766, three in /tmp/t4 like tools/shots)
const {chromium}=require(process.argv[2]+'/playwright');const fs=require('fs');const L='/tmp/t4/node_modules/three/';
const OUT=process.env.OUT||(__dirname+'/../../public/art/chests/');const ONLY=process.env.ONLY;
const HTML=`<!doctype html><html><body style="margin:0;background:transparent"><canvas id="c" width="512" height="512"></canvas>
<script type="importmap">{"imports":{"three":"/three/build/three.module.js","three/addons/":"/three/examples/jsm/"}}</script>
<script type="module">
import * as THREE from 'three';import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
const R=new THREE.WebGLRenderer({canvas:document.getElementById('c'),alpha:true,antialias:true,preserveDrawingBuffer:true});R.setClearColor(0,0);R.outputColorSpace=THREE.SRGBColorSpace;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=1.05;
const pm=new THREE.PMREMGenerator(R);const env=pm.fromScene(new RoomEnvironment(),.04).texture;
const SRC={common:'rare'},MATC={common:{'ch-body-rare':[.012,.05,.2],'ch-gem-rare':[.08,.4,1],'ch-glow-rare':[.08,.4,1]}};
window.bake=async(tier,open,seamF,ang)=>{const sc=new THREE.Scene();sc.environment=env;
 // v5r15: the rocks' and the ship's light: a low ambient, a warm key from the upper left, a warm rim behind right and a cool rim behind left
 sc.environmentIntensity=.55;sc.add(new THREE.HemisphereLight(0xbfd0ff,0x1a1420,.45));const d=new THREE.DirectionalLight(0xffe2c0,3.4);d.position.set(-3,6,6);sc.add(d);
 const d2=new THREE.DirectionalLight(0x7cc8ff,2.2);d2.position.set(-6,3,-4);sc.add(d2);const d3=new THREE.DirectionalLight(0xffb070,2.8);d3.position.set(6,2.5,-4);sc.add(d3);
 const gl=await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/models/chests/chest-'+(SRC[tier]||tier)+'.glb');
 // v5r13: the common victory chest is the rare chest's shell (gold trim, gems) in the common colours
 gl.scene.traverse(o=>{const c=o.isMesh&&MATC[tier]&&MATC[tier][o.material.name];if(c){o.material=o.material.clone();o.material.color.setRGB(c[0],c[1],c[2]);if(o.material.emissive&&/glow|gem/.test(o.material.name))o.material.emissive.setRGB(c[0]*.6,c[1]*.6,c[2]*.6)}});// v5r15: worn materials like the rocks and the hull: a hammered, scratched surface (bump + roughness map), painted steel for the
 // body, brushed metal for the trim, all from one canvas noise; UVs are box-projected per triangle below
 if(!window.WEAR){const cv=document.createElement('canvas');cv.width=cv.height=512;const g=cv.getContext('2d');g.fillStyle='#808080';g.fillRect(0,0,512,512);
  let sd=7;const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;
  for(let i=0;i<2600;i++){const x=rnd()*512,y=rnd()*512,r=2+rnd()*9,v=100+rnd()*60|0;g.fillStyle='rgba('+v+','+v+','+v+',.35)';g.beginPath();g.arc(x,y,r,0,7);g.fill()}
  for(let i=0;i<420;i++){const x=rnd()*512,y=rnd()*512,a=rnd()*Math.PI,l=8+rnd()*46,v=rnd()<.5?200:40;g.strokeStyle='rgba('+v+','+v+','+v+','+(.25+rnd()*.4)+')';g.lineWidth=.6+rnd()*1.2;g.beginPath();g.moveTo(x,y);g.lineTo(x+Math.cos(a)*l,y+Math.sin(a)*l);g.stroke()}
  for(let y=0;y<512;y+=64){g.fillStyle='rgba(30,30,30,.35)';g.fillRect(0,y,512,2)}for(let x=0;x<512;x+=128){g.fillStyle='rgba(30,30,30,.35)';g.fillRect(x,0,2,512)}
  const t=new THREE.CanvasTexture(cv);t.wrapS=t.wrapT=THREE.RepeatWrapping;t.repeat.set(1.6,1.6);window.WEAR=t}
 gl.scene.traverse(o=>{if(!o.isMesh)return;const m=o.material=o.material.clone(),nm=m.name||'';
  if(/gem|glow/.test(nm)&&!/Palette/.test(nm))return;
  const trim=/trim/.test(nm)||(m.metalness>.9);m.bumpMap=window.WEAR;m.bumpScale=trim?.6:1.4;m.roughnessMap=window.WEAR;
  if(trim){m.roughness=.55;m.metalness=1}else{m.roughness=.74;m.metalness=.5;if(!m.map){const l=m.color.r*.3+m.color.g*.55+m.color.b*.15;m.color.lerp(new THREE.Color(l,l,l),.3).multiplyScalar(.8)}}m.envMapIntensity=.9});
 const flt=g0=>{let g=g0.index?g0.toNonIndexed():g0;const o=new THREE.BufferGeometry();const F=['getX','getY','getZ','getW'];for(const nm in g.attributes){const a=g.attributes[nm],arr=new Float32Array(a.count*a.itemSize);for(let i=0;i<a.count;i++)for(let c=0;c<a.itemSize;c++)arr[i*a.itemSize+c]=a[F[c]](i);o.setAttribute(nm,new THREE.BufferAttribute(arr,a.itemSize))}return o};
 const ms=[];gl.scene.updateMatrixWorld(true);gl.scene.traverse(o=>{if(o.isMesh)ms.push(o)});
 const box=new THREE.Box3();for(const m of ms){const g=flt(m.geometry);g.computeBoundingBox();box.union(g.boundingBox.clone().applyMatrix4(m.matrixWorld))}const ctr=new THREE.Vector3(),sz=new THREE.Vector3();box.getCenter(ctr);box.getSize(sz);const k=2/Math.max(sz.x,sz.y,sz.z);
 const T=new THREE.Matrix4().makeScale(k,k,k).multiply(new THREE.Matrix4().makeTranslation(-ctr.x,-box.min.y,-ctr.z));
 const B=new THREE.Box3().setFromCenterAndSize(new THREE.Vector3(0,sz.y*k/2,0),sz.clone().multiplyScalar(k)),H=B.max.y,seam=H*seamF;
 if(window.HIST){const out=[];for(const m of ms){let g=flt(m.geometry).applyMatrix4(m.matrixWorld).applyMatrix4(T);const P=g.attributes.position;for(let i=0;i<P.count;i++)out.push([P.getX(i),P.getY(i),P.getZ(i)])}return JSON.stringify({H,sz:[sz.x*k,sz.y*k,sz.z*k],mats:ms.map(m=>m.material.name),pts:out.filter((_,i)=>i%3==0)})}
 const root=new THREE.Group();sc.add(root);const piv=new THREE.Group(),hz=B.min.z+.02;piv.position.set(0,seam,hz);root.add(piv);
 for(const m of ms){let geo=flt(m.geometry).applyMatrix4(m.matrixWorld).applyMatrix4(T);
 if(!m.material.map){const Q=geo.attributes.position,uv=new Float32Array(Q.count*2),a=new THREE.Vector3(),b=new THREE.Vector3(),c=new THREE.Vector3(),nn=new THREE.Vector3();   // v5r15: box-projected UVs for the wear map
  for(let t=0;t<Q.count/3;t++){a.fromBufferAttribute(Q,3*t);b.fromBufferAttribute(Q,3*t+1);c.fromBufferAttribute(Q,3*t+2);nn.subVectors(c,b).cross(b.clone().sub(a)).set(Math.abs(nn.x),Math.abs(nn.y),Math.abs(nn.z));
   for(let v=0;v<3;v++){const q=[a,b,c][v],U=nn.x>=nn.y&&nn.x>=nn.z?[q.z,q.y]:nn.y>=nn.z?[q.x,q.z]:[q.x,q.y];uv[(3*t+v)*2]=U[0]*.9;uv[(3*t+v)*2+1]=U[1]*.9}}
  geo.setAttribute('uv',new THREE.BufferAttribute(uv,2))}
 const P=geo.attributes.position,n=P.count/3,lidT=[],bodyT=[];
  // small parts (clasp, gems, studs) stay whole: triangles joined by shared corners form a part; a part shorter than a third
  // of the chest goes to the side of its centre, the big shells are cut at the rim plane
  const par=new Int32Array(n).map((_,i)=>i),fd=i=>{while(par[i]!==i)i=par[i]=par[par[i]];return i},key=new Map();
  for(let t=0;t<n;t++)for(let v=0;v<3;v++){const i=3*t+v,kk=Math.round(P.getX(i)*500)+','+Math.round(P.getY(i)*500)+','+Math.round(P.getZ(i)*500),o=key.get(kk);if(o==null)key.set(kk,t);else par[fd(t)]=fd(o)}
  const cs=new Map();for(let t=0;t<n;t++){const r=fd(t);let c=cs.get(r);if(!c)cs.set(r,c={lo:1e9,hi:-1e9,sy:0,n:0});for(let v=0;v<3;v++){const y=P.getY(3*t+v);c.lo=Math.min(c.lo,y);c.hi=Math.max(c.hi,y);c.sy+=y;c.n++}}
  for(let t=0;t<n;t++){const c=cs.get(fd(t));let y;if(c.hi-c.lo<H/3||!/body|Palette/i.test(m.material.name||''))y=c.sy/c.n;else y=(P.getY(3*t)+P.getY(3*t+1)+P.getY(3*t+2))/3;(y>seam?lidT:bodyT).push(t)}
 const part=ts=>{const g=new THREE.BufferGeometry();for(const nm in geo.attributes){const a=geo.attributes[nm],arr=new Float32Array(ts.length*3*a.itemSize);let o=0;for(const t of ts)for(let v=0;v<3;v++)for(let c=0;c<a.itemSize;c++)arr[o++]=a.getComponent?a.getComponent(3*t+v,c):a.array[(3*t+v)*a.itemSize+c];g.setAttribute(nm,new THREE.BufferAttribute(arr,a.itemSize,false))}return g};
 const mat=m.material;root.add(new THREE.Mesh(part(bodyT),mat));const lidG=part(lidT);lidG.translate(0,-seam,-hz);piv.add(new THREE.Mesh(lidG,mat))}
 { // the lid's open underside gets a dark lining, so the inside of the shell never shows
  // v5r16: the lining catches the mouth's light: a warm glow that is brightest at the hinge (nearest the coins) and fades up the lid
  const lc=document.createElement('canvas');lc.width=lc.height=256;const lg=lc.getContext('2d'),lgr=lg.createRadialGradient(128,236,10,128,216,250);lgr.addColorStop(0,'#ffd890');lgr.addColorStop(.35,'#d88838');lgr.addColorStop(.75,'#6a3410');lgr.addColorStop(1,'#2a1406');lg.fillStyle=lgr;lg.fillRect(0,0,256,256);
  const ltx=new THREE.CanvasTexture(lc);ltx.colorSpace=THREE.SRGBColorSpace;
  const ld=new THREE.Mesh(new THREE.PlaneGeometry((B.max.x-B.min.x)*.97,(B.max.z-B.min.z)*.95),new THREE.MeshStandardMaterial({color:0x2a1608,roughness:.7,emissive:0xffffff,emissiveMap:ltx,emissiveIntensity:open?.85:0,side:THREE.DoubleSide}));ld.rotation.x=Math.PI/2;ld.position.set(0,-.004,(B.max.z-B.min.z)*.5-.02);piv.add(ld)}
 if(open){piv.rotation.x=-ang;
  // the mouth: a dark well under a warm light, sized to the rim
  const w=(B.max.x-B.min.x)*.9,dz=(B.max.z-B.min.z)*.86;const well=new THREE.Mesh(new THREE.PlaneGeometry(w,dz),new THREE.MeshBasicMaterial({color:0x2a1406}));well.rotation.x=-Math.PI/2;well.position.set(0,seam+.006,(B.max.z+B.min.z)/2);root.add(well);
  const cv=document.createElement('canvas');cv.width=cv.height=256;const g=cv.getContext('2d'),rg=g.createRadialGradient(128,128,4,128,128,128);rg.addColorStop(0,'#fffbe8');rg.addColorStop(.3,'#ffe08a');rg.addColorStop(.6,'#ffb84a88');rg.addColorStop(1,'#ffb84a00');g.fillStyle=rg;g.fillRect(0,0,256,256);const tx=new THREE.CanvasTexture(cv);tx.colorSpace=THREE.SRGBColorSpace;
  const gl1=new THREE.Mesh(new THREE.PlaneGeometry(w*1.05,dz*1.1),new THREE.MeshBasicMaterial({map:tx,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending}));gl1.rotation.x=-Math.PI/2;gl1.position.set(0,seam+.012,(B.max.z+B.min.z)/2);root.add(gl1);
  const pl=new THREE.PointLight(0xffc86a,6,3,1.4);pl.position.set(0,seam+.25,(B.max.z+B.min.z)/2);root.add(pl);
  // v5r16: real coins: thick struck discs (a stamped face, a milled edge), heaped in the mouth and spilling over the front lip
  // onto the floor; lit by the warm mouth light and the key, so each one reads as metal with an edge, not a flat disc
  if(!window.COINF){const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d');const rg=g.createRadialGradient(52,48,6,64,64,64);rg.addColorStop(0,'#fff2c0');rg.addColorStop(.55,'#e8b850');rg.addColorStop(1,'#9a6414');g.fillStyle=rg;g.fillRect(0,0,128,128);
   g.strokeStyle='#7a4a0c';g.lineWidth=7;g.beginPath();g.arc(64,64,56,0,7);g.stroke();g.strokeStyle='#ffe7a0';g.lineWidth=2;g.beginPath();g.arc(64,64,49,0,7);g.stroke();
   g.fillStyle='#b07818';g.beginPath();for(let i=0;i<10;i++){const r=i%2?13:30,a=-Math.PI/2+i*Math.PI/5;g.lineTo(64+Math.cos(a)*r,64+Math.sin(a)*r)}g.closePath();g.fill();g.strokeStyle='#fff0b8';g.lineWidth=1.5;g.stroke();
   window.COINF=new THREE.CanvasTexture(c);window.COINF.colorSpace=THREE.SRGBColorSpace;
   const e=document.createElement('canvas');e.width=64;e.height=8;const h=e.getContext('2d');for(let x=0;x<64;x++){h.fillStyle=x%2?'#8a5410':'#f0c460';h.fillRect(x,0,1,8)}window.COINE=new THREE.CanvasTexture(e);window.COINE.colorSpace=THREE.SRGBColorSpace;window.COINE.wrapS=THREE.RepeatWrapping;window.COINE.repeat.set(6,1)}
  const face=new THREE.MeshStandardMaterial({map:window.COINF,metalness:.85,roughness:.32,color:0xffffff,emissive:0x3a2004,emissiveIntensity:.6,envMapIntensity:1.2});
  const edge=new THREE.MeshStandardMaterial({map:window.COINE,metalness:.9,roughness:.4,color:0xffffff,emissive:0x2a1602,envMapIntensity:1.1});
  const cr=w*.085,cg=new THREE.CylinderGeometry(cr,cr,cr*.26,28,1);let sd=11;const rnd=()=>(sd=(sd*16807)%2147483647)/2147483647;
  const zc=(B.max.z+B.min.z)/2,coin=(x,y,z,rx,rz)=>{const m=new THREE.Mesh(cg,[edge,face,face]);m.position.set(x,y,z);m.rotation.set(rx,rnd()*6.28,rz);root.add(m)};
  for(let i=0;i<46;i++){const u=rnd()*2-1,v=rnd()*2-1,x=u*w*.42,z=zc+v*dz*.4,hgt=.13*(1-.55*u*u)*(1-.45*v*v);coin(x,seam-.02+hgt*(.55+.45*rnd()),z,(rnd()-.5)*.9,(rnd()-.5)*.9)}
  // the spill: over the front lip, down the face, and a few on the floor in front
  const fz=B.max.z;[[-.12,seam+.03,fz-.02,.9,.2],[.05,seam-.02,fz+.02,1.25,-.3],[.2,seam*.62,fz+.05,1.45,.5],[-.02,seam*.34,fz+.1,1.5,-.2],[.32,.03,fz+.3,.12,.1],[.08,.02,fz+.42,-.08,.2],[-.22,.025,fz+.28,.2,-.15],[.5,.02,fz+.12,.05,.3]].forEach(c=>coin(c[0],c[1],c[2],c[3],c[4]));
 }
 root.rotation.y=-.55;
 const cam=new THREE.PerspectiveCamera(30,1,.1,50);cam.position.set(0,3.2,6.3);cam.lookAt(0,.86,0);
 // frame on the open state, so both images share one camera and scale
 R.render(sc,cam);return R.domElement.toDataURL('image/png')};
window.ready=1;
</script></body></html>`;
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:512,height:512}});
 await p.route(/\/three\//,r=>{const u=r.request().url();r.fulfill({body:fs.readFileSync(L+u.split('/three/')[1]),contentType:'application/javascript'})});
 await p.route(/__bake\.html/,r=>r.fulfill({body:HTML,contentType:'text/html'}));
 await p.goto('http://127.0.0.1:8766/__bake.html');await p.waitForFunction(()=>window.ready);
 const SEAM={legendary:.46},seamF0=+(process.argv[3]||.5),ang=+(process.argv[4]||1.15);
 for(const t of (ONLY||'common,rare,epic,legendary').split(','))for(const open of [0,1]){const u=await p.evaluate(([t,o,s,a])=>window.bake(t,o,s,a),[t,open,SEAM[t]||seamF0,ang]);fs.writeFileSync(OUT+'vic-'+t+(open?'-open':'')+'.png',Buffer.from(u.split(',')[1],'base64'));console.log(t,open)}
 await b.close()})();
