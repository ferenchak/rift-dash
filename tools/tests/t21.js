const {chromium}=require(process.argv[2]+'/playwright');const fs=require('fs');const L='/tmp/t4/node_modules/three/';const F='/tmp/t3/node_modules/@fontsource/';
const CSS=`@font-face{font-family:"Grenze Gotisch";font-weight:600 800;src:url(/f/g.woff2)}@font-face{font-family:Sora;font-weight:400;src:url(/f/s4.woff2)}@font-face{font-family:Sora;font-weight:500;src:url(/f/s5.woff2)}@font-face{font-family:Sora;font-weight:600 700;src:url(/f/s6.woff2)}`;
const FM={g:'grenze-gotisch/files/grenze-gotisch-latin-800-normal.woff2',s4:'sora/files/sora-latin-400-normal.woff2',s5:'sora/files/sora-latin-500-normal.woff2',s6:'sora/files/sora-latin-600-normal.woff2'};
async function page(b,w,h,errs,mob){const p=await b.newPage({viewport:{width:w,height:h},hasTouch:!!mob,isMobile:!!mob,deviceScaleFactor:mob?2:1});p.on('pageerror',e=>errs.push(e.message));
await p.route(/three@0\.187\.0\//,r=>{const u=r.request().url();const f=L+u.split('three@0.187.0/')[1];r.fulfill({body:fs.readFileSync(f),contentType:'application/javascript'})});
await p.route(/fonts\.googleapis/,r=>r.fulfill({contentType:'text/css',body:CSS}));
await p.route(/\/f\/\w+\.woff2/,r=>{const k=r.request().url().match(/\/f\/(\w+)\.woff2/)[1];r.fulfill({body:fs.readFileSync(F+FM[k]),contentType:'font/woff2'})});
await p.route(/voice\//,r=>r.fulfill({status:404}));await p.route(/posthog|devnet/,r=>r.fulfill({status:204}));return p}
async function pg(b,w,h,errs,mob){const p=await page(b,w,h,errs,mob);if(!mob)return p;await p.close();const c=await b.newContext({viewport:{width:w,height:h},hasTouch:true,isMobile:true,deviceScaleFactor:1});const q=await c.newPage();q.on('pageerror',e=>errs.push(e.message));
for(const [re,fn] of [[/three@0\.187\.0\//,r=>{const u=r.request().url();r.fulfill({body:fs.readFileSync(L+u.split('three@0.187.0/')[1]),contentType:'application/javascript'})}],[/fonts\.googleapis/,r=>r.fulfill({contentType:'text/css',body:CSS})],[/\/f\/\w+\.woff2/,r=>{const k=r.request().url().match(/\/f\/(\w+)\.woff2/)[1];r.fulfill({body:fs.readFileSync(F+FM[k]),contentType:'font/woff2'})}],[/voice\//,r=>r.fulfill({status:404})],[/posthog|devnet/,r=>r.fulfill({status:204})]])await q.route(re,fn);return q}
const MODE=process.argv[3]||'all';
(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const errs=[];const O='/tmp/rb/';const log=(...a)=>console.log(...a);
// A: fresh profile, cold open, calibration, plan, level starts
const m=await pg(b,390,844,errs,1);await m.goto('http://127.0.0.1:8766/?boot#test');await m.waitForSelector('#btGo:not([hidden])',{timeout:15000});await m.click('#btGo');await m.waitForTimeout(400);
// v5r10: a new pilot goes from the cold open straight into level 1 on the quick-start plan; the survey comes once after level 3
await m.waitForTimeout(1500);for(let i=0;i<30&&!(await m.evaluate(()=>!!__rb.G));i++){await m.evaluate(()=>{const c=document.getElementById('cnSkip');if(c&&c.offsetParent)c.click();const t=document.getElementById('talk');if(t&&!t.hidden)document.getElementById('tNext').click();else if(!__rb.G)document.body.click()});await m.waitForTimeout(250)}
log('no survey first',await m.evaluate(()=>document.getElementById('calib').hidden),'plan',JSON.stringify(await m.evaluate(()=>__rb.rb.cal&&[__rb.rb.cal.voucher,__rb.rb.cal.auto])),'level',await m.evaluate(()=>__rb.G&&[__rb.G.mode,__rb.G.li]));
await m.evaluate(()=>{__rb.rb.lvl=3;__rb.endTalk();__rb.toMenu()});await m.waitForTimeout(900);log('survey after level 3',await m.evaluate(()=>!document.getElementById('calib').hidden&&!document.getElementById('cQuick')));
await m.screenshot({path:O+'r21_cal1.png'});await m.click('[data-c=sol]');await m.click('[data-c=bit]');await m.waitForTimeout(500);
await m.screenshot({path:O+'r21_cal2.png'});await m.click('[data-s=fast]');await m.waitForTimeout(200);await m.screenshot({path:O+'r21_cal3.png'});await m.click('[data-g=scores]');await m.waitForTimeout(300);
await m.screenshot({path:O+'r21_plan.png'});log('plan',await m.evaluate(()=>document.querySelector('.plan').innerText.replace(/\n/g,' | ')));
await m.click('#cGo');await m.waitForTimeout(900);log('cal',JSON.stringify(await m.evaluate(()=>__rb.rb.cal)),'menu',await m.evaluate(()=>!document.getElementById('menu').hidden&&document.getElementById('calib').hidden));
await m.evaluate(()=>__rb.toMenu());await m.waitForTimeout(700);log('asked once',await m.evaluate(()=>document.getElementById('calib').hidden));
if(MODE==='a'){console.log(errs);await b.close();return}
// C: refit bay and surge
const SV={rb:{lvl:3,bit:500,eth:6,sol:1,stars:{0:3,1:2,2:3},cal:{coins:['eth','pup'],style:'chaos',goal:'collect',voucher:'cra'},seen:{boot:1,w0_in:1,w0_mid:1,halving:1,consensus:1}},mute:true};
const c=await pg(b,390,844,errs,1);await c.addInitScript(v=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',v)}},JSON.stringify(SV));await c.goto('http://127.0.0.1:8766/#test');await c.waitForTimeout(700);
await c.evaluate(()=>__rb.bay('voucher'));await c.waitForTimeout(850);await c.screenshot({path:O+'r21_bay_voucher.png'});
log('after voucher',JSON.stringify(await c.evaluate(()=>[__rb.rb.part,__rb.rb.vUsed,document.getElementById('bayNum').textContent])));
await c.click('[data-p=hull]');await c.waitForTimeout(330);await c.screenshot({path:O+'r21_bay_sweep.png'});await c.waitForTimeout(600);await c.screenshot({path:O+'r21_bay.png'});
log('after hull',JSON.stringify(await c.evaluate(()=>[__rb.rb.part,__rb.rb.bit,document.getElementById('bayNum').textContent])));
await c.evaluate(()=>__rb.newGame('solo',3));await c.waitForTimeout(400);const w0=await c.evaluate(()=>__rb.G.pads[0].w);await c.evaluate(()=>__rb.surge());await c.waitForTimeout(150);
log('surge',JSON.stringify(await c.evaluate(()=>({s:__rb.G.surge,txt:document.getElementById('hSurge').textContent,vis:!document.getElementById('hSurge').hidden}))),'w',w0);await c.screenshot({path:O+'r21_surge.png'});
const e=await pg(b,390,844,errs,1);await e.addInitScript(v=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',v)}},JSON.stringify({rb:{lvl:2,bit:50,cal:{coins:['bit','usd'],style:'careful',goal:'story',voucher:'shd'},seen:{boot:1,w0_in:1,w0_mid:1}},mute:true}));await e.goto('http://127.0.0.1:8766/#test');await e.waitForTimeout(600);
await e.evaluate(()=>{__rb.newGame('solo',2);for(const k of __rb.G.bricks)k.hp=0});await e.waitForTimeout(1800);log('l3 card',await e.evaluate(()=>document.getElementById('msgP').innerText.replace(/\n/g,' | ')));
await e.click('[data-a=fit]');await e.waitForTimeout(1300);log('voucher fitted',JSON.stringify(await e.evaluate(()=>__rb.rb.part)));await e.click('[data-a=next]');await e.waitForTimeout(600);
await e.evaluate(()=>{for(const k of __rb.G.bricks)k.hp=0});await e.waitForTimeout(1800);await e.click('[data-a=menu]');await e.waitForTimeout(250);await e.screenshot({path:O+'r21_lit.png'});log('lit',await e.evaluate(()=>document.querySelectorAll('#rail .lit').length));await e.close();
if(MODE==='c'){console.log(errs);await b.close();return}
// B: menu at phone and desktop, sheets
const MS={rb:{lvl:13,bit:340,eth:12,sol:2,stars:{0:3,1:3,2:2,3:3,4:2,5:3,6:1,7:3,8:2,9:3,10:3,11:2,12:1},relics:{heart:1,lens:0},streak:{n:3,last:new Date(Date.now()-864e5).toLocaleDateString('sv')},cal:{coins:['sol','usd'],style:'fast',goal:'story',voucher:'thr'},vUsed:'thr',part:{hull:1,thr:2,cra:0,shd:1},seen:{boot:1}},mute:true};
for(const [w,h,mob,tag] of [[390,844,1,'m'],[1280,800,0,'d']]){const q=await pg(b,w,h,errs,mob);await q.addInitScript(v=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',v)}},JSON.stringify(MS));await q.goto('http://127.0.0.1:8766/#test');await q.waitForTimeout(900);
  await q.screenshot({path:O+'r21_menu_'+tag+'.png'});
  log(tag,'overflow',JSON.stringify(await q.evaluate(()=>{const o=[];for(const e of document.querySelectorAll('#menu button,#menu p,#menu h1,#menu li')){const r=e.getBoundingClientRect();if(r.width&&(r.right>innerWidth+1||r.bottom>innerHeight+1||e.scrollWidth>e.clientWidth+1))o.push(e.id||e.className||e.tagName)}return o})));
  log(tag,'btn heights',JSON.stringify(await q.evaluate(()=>[...document.querySelectorAll('#menu button')].map(b=>b.id+':'+Math.round(b.getBoundingClientRect().height)))));
  await q.click('#upB');await q.waitForTimeout(300);await q.screenshot({path:O+'r21_forge_'+tag+'.png'});
  await q.click('[data-ft=core]');await q.waitForTimeout(200);await q.screenshot({path:O+'r21_forgecore_'+tag+'.png'});await q.keyboard.press('Escape');await q.waitForTimeout(200);
  await q.click('#lvlB');await q.waitForTimeout(300);await q.screenshot({path:O+'r21_map_'+tag+'.png'});await q.keyboard.press('Escape');
  await q.click('#profB');await q.waitForTimeout(300);await q.screenshot({path:O+'r21_prof_'+tag+'.png'});await q.keyboard.press('Escape');
  await q.click('#setB');await q.waitForTimeout(300);await q.screenshot({path:O+'r21_set_'+tag+'.png'});await q.keyboard.press('Escape');
  await q.click('#curB');await q.waitForTimeout(300);await q.screenshot({path:O+'r21_cur_'+tag+'.png'});await q.keyboard.press('Escape');
  if(tag==='m'){await q.click('#upB');await q.waitForTimeout(200);await q.click('[data-ft=skiff]');await q.waitForTimeout(100);await q.click('[data-pf=cra]');await q.waitForTimeout(450);await q.screenshot({path:O+'r21_bay_m.png'});log('bought via forge',JSON.stringify(await q.evaluate(()=>[__rb.rb.part,__rb.rb.bit,!document.getElementById('bay').hidden])))}
  await q.close()}
console.log(errs);await b.close()})();
