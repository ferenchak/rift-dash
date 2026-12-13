const {chromium,devices}=require(process.argv[2]+'/playwright');const fs=require('fs');const L='/tmp/t4/node_modules/three/';const F='/tmp/t3/node_modules/@fontsource/';
const CSS=`@font-face{font-family:"Grenze Gotisch";font-weight:600 800;src:url(/f/g.woff2)}@font-face{font-family:Sora;font-weight:400;src:url(/f/s4.woff2)}@font-face{font-family:Sora;font-weight:500;src:url(/f/s5.woff2)}@font-face{font-family:Sora;font-weight:600 800;src:url(/f/s6.woff2)}`;
const FM={g:'grenze-gotisch/files/grenze-gotisch-latin-800-normal.woff2',s4:'sora/files/sora-latin-400-normal.woff2',s5:'sora/files/sora-latin-500-normal.woff2',s6:'sora/files/sora-latin-600-normal.woff2'};
// t40 (v5 cockpit): the bridge home with no locked icons; features arrive one at a time with one reveal; old saves keep
// everything without a reveal; Start plays the launch (skippable), the field intro, the Field cleared card with the course,
// a voyage choice with visible costs that is saved; the seed vault; touch steering (re-anchor at walls, follow-finger, low lag).
const PORT=process.env.PORT||8766,O=process.env.SHOTS||'/tmp/';
async function prep(p,errs){p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource/.test(m.text()))errs.push('console:'+m.text())});
await p.route(/three@0\.187\.0\//,r=>{const u=r.request().url();const f=L+u.split('three@0.187.0/')[1];r.fulfill({body:fs.readFileSync(f),contentType:'application/javascript'})});
await p.route(/fonts\.googleapis/,r=>r.fulfill({contentType:'text/css',body:CSS}));
await p.route(/\/f\/\w+\.woff2/,r=>{const k=r.request().url().match(/\/f\/(\w+)\.woff2/)[1];r.fulfill({body:fs.readFileSync(F+FM[k]),contentType:'font/woff2'})});
await p.route(/voice\//,r=>r.fulfill({status:404}));await p.route(/posthog|devnet/,r=>r.fulfill({status:204}))}
const SIZES={p390:{viewport:{width:390,height:844},deviceScaleFactor:2,isMobile:true,hasTouch:true},p375:{viewport:{width:375,height:667},deviceScaleFactor:2,isMobile:true,hasTouch:true},d1280:{viewport:{width:1280,height:800},deviceScaleFactor:1}};
const OUT=process.env.OUT||'/tmp/r5/s/';fs.mkdirSync(OUT,{recursive:true});
const stars={};for(let i=0;i<23;i++)stars[i]=3;
const SV={rb:{lvl:23,stars,bit:1240,eth:6,q:35,xp:2600,seen:{boot:1,boot2:1,launch:1,cargo:1,w0_in:1,w0_mid:1,w1_in:1,w1_mid:1,w2_in:1},cal:{coins:['bit','pup'],style:'careful',goal:'story'}},mute:true};
const which=(process.argv[3]||'home').split(',');const sizes=(process.argv[4]||'p390,p375,d1280').split(',');
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});
for(const sz of sizes){const ctx=await b.newContext(SIZES[sz]);const p=await ctx.newPage();const errs=[];await prep(p,errs);
  await p.addInitScript(v=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',v)}},JSON.stringify(SV));
  await p.goto('http://127.0.0.1:'+PORT+'/'+(process.env.Q||'?seq')+'#test');await p.waitForTimeout(1500);
  for(const w of which){try{const f=require(__dirname+'/steps.js')[w];await p.evaluate(w=>{const t=document.getElementById('fakeT');if(t)t.remove();const v=document.getElementById('voy');if(v&&w!=='choice')v.hidden=true;if(window.__rb&&__rb.rb)__rb.rb.bit=1390},w);   // v5r19: one demo stargold balance (1,390) in every shot; the victory adds its haul to it   // v5r10: a voyage choice left open by the victory's auto-continue never sits over the next frame
  if(!/launch|ret/.test(w))await p.evaluate(()=>{__rb.endClip()});if(f)await f(p);await p.screenshot({path:OUT+w+'-'+sz+'.png'});console.log(w,sz,await p.evaluate(()=>['menu','talk','voy','msg','clipL','loRew','loShop','forge','loSurv','hud'].filter(i=>{const e=document.getElementById(i);return e&&!e.hidden&&getComputedStyle(e).display!=='none'}).join(',')))}catch(e){console.log(w,sz,e.message)}}
  if(errs.length)console.log(sz,errs.slice(0,5));await ctx.close()}
await b.close()})();
