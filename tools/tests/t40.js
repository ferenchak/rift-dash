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
const ok=[],bad=[];const chk=(n,c,x)=>{(c?ok:bad).push(n+(x!==undefined?' '+JSON.stringify(x):''))};
const W=ms=>new Promise(r=>setTimeout(r,ms));
async function page(b,sv,q){const ctx=await b.newContext(Object.assign({},devices['iPhone 13']));const p=await ctx.newPage();const errs=[];await prep(p,errs);
  if(sv)await p.addInitScript(v=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',v)}},JSON.stringify(sv));
  await p.goto('http://127.0.0.1:'+PORT+'/'+(q||'?flat')+'#test');await p.waitForTimeout(900);return {p,ctx,errs}}
const vis=(p,id)=>p.evaluate(i=>{const e=document.getElementById(i);return !!e&&!e.hidden&&e.getClientRects().length>0},id);
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});
// 1. fresh save: the bridge, one Start, no locked icons, no tab bar
const NEW={rb:{seen:{boot:1,boot2:1,launch:1}},mute:true};
let {p,ctx,errs}=await page(b,NEW);
const h=await p.evaluate(()=>{const q=s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length);return {locks:q('#menu .lkd,#menu .lk,#tabbar .lock,#tabbar .lkb svg').length,side:q('#menu .sb').map(e=>e.id),tab:!document.getElementById('tabbar').hidden,ck:document.getElementById('ckImg').classList.contains('ok'),
  start:(()=>{const r=document.getElementById('playB').getBoundingClientRect();return [r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight,r.top/innerHeight]})()}});
chk('no locked icons',h.locks===0,h);chk('no side buttons yet',h.side.length===0,h.side);chk('no tab bar with one tab',!h.tab);chk('cockpit art',h.ck);chk('start on the console',h.start[0]&&h.start[1]>.6&&h.start[1]<.9,h.start);
await p.screenshot({path:O+'t40_home_new.png'});
// 2. features arrive one per visit, with one reveal and a New tag; opening it clears the tag
await p.evaluate(()=>{__rb.rb.lvl=3;__rb.rb.xp=400;__rb.toMenu()});await p.waitForTimeout(200);
let r1=await p.evaluate(()=>({n:document.querySelectorAll('.new').length,shown:[...document.querySelectorAll('#menu .sb,#modeRow .sb,#tabbar .tab')].filter(e=>!e.hidden).map(e=>e.id),nw:[...document.querySelectorAll('.nw')].map(e=>e.parentElement.id),tab:!document.getElementById('tabbar').hidden}));
chk('one reveal per visit',r1.n===1&&r1.nw.length===1&&r1.nw[0]==='lvlB',r1);chk('tab bar with two tabs',r1.tab&&r1.shown.includes('lvlB')&&r1.shown.includes('homeB'),r1);
await p.waitForTimeout(500);await p.screenshot({path:O+'t40_reveal.png'});
for(let i=0;i<4;i++){await p.evaluate(()=>__rb.toMenu());await p.waitForTimeout(80)}
const r2=await p.evaluate(()=>({shown:[...document.querySelectorAll('#menu .sb,#modeRow .sb,#tabbar .tab')].filter(e=>!e.hidden).map(e=>e.id),unl:__rb.rb.unl}));
chk('later visits add the rest',['upB','dayB','relB'].every(i=>r2.shown.includes(i)),r2);
await p.click('#lvlB');await p.waitForTimeout(200);chk('opening clears New',await p.evaluate(()=>!document.querySelector('#lvlB .nw')&&__rb.rb.unl.levels===1));
await ctx.close();
// 3. an old save keeps every opened feature, with no reveal
const stars={};for(let i=0;i<23;i++)stars[i]=3;
({p,ctx,errs}=await page(b,{rb:{lvl:23,stars,bit:300,eth:4,seen:{boot:1,boot2:1,launch:1,cargo:1},cal:{coins:['bit','pup'],style:'careful',goal:'story'}},mute:true}));
const o=await p.evaluate(()=>({n:document.querySelectorAll('.new,.nw').length,shown:[...document.querySelectorAll('#menu .sb,#modeRow .sb,#tabbar .tab')].filter(e=>!e.hidden).map(e=>e.id)}));
chk('old save: no reveals',o.n===0,o);chk('old save: features there',['lvlB','upB','relB','dayB','duoB','homeB'].every(i=>o.shown.includes(i)),o.shown);
chk('vault line under the stop name (v5r5: no ring gauge)',!(await vis(p,'vaultG'))&&/Vault holding\. [\d.]+ light years to go\./.test(await p.textContent('#mSub')));
await ctx.close();
// 4. Start: the launch from the bay, skippable; the field intro; the Field cleared card; a choice on the way
const S2={rb:{lvl:2,stars:{0:3,1:3},seen:{boot:1,boot2:1,launch:1,w0_in:1,w0_mid:1,cargo:1},cal:{coins:['bit','pup'],style:'careful',goal:'story'},unl:{levels:1}},mute:true};
({p,ctx,errs}=await page(b,S2,'?flat&seq'));
await p.click('#playB');await p.waitForTimeout(150);
const l1=await p.evaluate(()=>document.getElementById('menu').classList.contains('lch'));chk('launch plays',l1);
await p.waitForTimeout(400);chk('launch clip shows',await vis(p,'clipL'));await p.click('#clipL').catch(()=>{});chk('a tap skips the clip',!(await vis(p,'clipL')));
const t0=Date.now();await p.waitForFunction(()=>__rb.G&&__rb.G.intro,null,{timeout:6000}).catch(()=>{});const tl=Date.now()-t0;
chk('launch then the field intro, short',await p.evaluate(()=>!!(__rb.G&&__rb.G.intro))&&tl<4000,tl);
await p.screenshot({path:O+'t40_intro.png'});
await p.touchscreen.tap(195,(await p.evaluate(()=>innerHeight))-30);await p.waitForTimeout(80);chk('tap skips the intro, no launch',await p.evaluate(()=>!__rb.G.intro&&__rb.G.balls.some(b=>b.stuck)));
await p.evaluate(()=>{for(const k of __rb.G.bricks)if(k.hp!==Infinity&&k.k!=='B')k.hp=0;__rb.G.lost=0;__rb.step(.016)});await p.waitForFunction(()=>document.querySelector('#msgP h2'),null,{timeout:5000}).catch(()=>{});
const card=await p.evaluate(()=>({img:!!document.querySelector('#msgP .vcard img'),h:document.querySelector('#msgP h2').textContent,t:document.getElementById('msgP').textContent,nx:(document.querySelector('#msgP [data-a=next]')||{}).textContent}));
chk('field cleared card (v5r7: Field cleared on the ribbon, the stop and level under it)',card.h==='Field cleared'&&/Earth orbit 3/.test(card.t)&&!/Next:/.test(card.t)&&!/Score 0/.test(card.t)&&card.img&&card.nx==='Fly on',card);
await p.screenshot({path:O+'t40_clear.png'});
await p.evaluate(()=>{__rb.rb.bit=100;__rb.rb.eth=3});await p.click('#msgP [data-a=next]');await p.waitForTimeout(300);
const ev=await p.evaluate(()=>({on:!document.getElementById('voy').hidden,t:document.getElementById('voyT').textContent,n:document.querySelectorAll('#voyO .vopt').length,fx:[...document.querySelectorAll('#voyO .vfx')].map(e=>e.textContent),img:document.getElementById('voyI').getAttribute('src')}));
chk('choice event before cluster 4',ev.on&&ev.n>=2&&ev.fx.every(t=>t.length>0),ev);
await p.waitForTimeout(400);await p.screenshot({path:O+'t40_event.png'});
const id=await p.evaluate(()=>Object.keys(__rb.rb.voy.at).length?__rb.rb.voy.at[3]:null);
const bit0=await p.evaluate(()=>__rb.rb.bit);await p.click('#voyO [data-vo="0"]');await p.waitForTimeout(150);
chk('choice saved and applied',await p.evaluate(i=>__rb.rb.voy.ch[i]===0&&!!document.querySelector('.vout'),id),id);
await p.click('#voyGo');await p.waitForFunction(()=>__rb.G&&__rb.G.li===3,null,{timeout:6000}).catch(()=>{});chk('flies on to cluster 4',await p.evaluate(()=>__rb.G&&__rb.G.li===3));
// 5. the vault: a lost core costs 3%, a boon from a choice applies
await p.evaluate(()=>{const G=__rb.G;G.intro=null;const v=__rb.rb.vault;G.balls.length=0;__rb.step(.016);window.__v=[v,__rb.rb.vault]});
const vv=await p.evaluate(()=>window.__v);chk('lost core shakes the vault',vv[0]-vv[1]===3,vv);
await ctx.close();
// 6. touch steering
({p,ctx,errs}=await page(b,S2));
await p.evaluate(()=>{__rb.newGame('solo',4)});await p.waitForTimeout(300);
const cdp=await ctx.newCDPSession(p);const T=async(type,x,y)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:type==='touchEnd'?[]:[{x,y,id:1}]});
const lay=await p.evaluate(()=>__rb.lay),sy=Math.round(lay.VH-30);
await T('touchStart',195,sy);for(let x=195;x<=390;x+=15){await T('touchMove',x,sy)}await T('touchMove',389,sy);await W(60);await W(60);
const atWall=await p.evaluate(()=>{const p=__rb.G.pads[0];return p.tx});await T('touchMove',369,sy);await W(60);
const back=await p.evaluate(()=>__rb.G.pads[0].tx);chk('moving back from the wall moves at once',atWall-back>8,[atWall,back]);
for(let i=0;i<3;i++)await p.evaluate(()=>__rb.step(1/60));const lag=await p.evaluate(()=>{const p=__rb.G.pads[0];return Math.abs(p.tx-p.x)});chk('little smoothing lag',lag<6,lag);
await T('touchEnd');
await p.evaluate(()=>{__rb.rb.touchAbs=1});await T('touchStart',100,sy);await T('touchMove',110,sy);await T('touchMove',120,sy);await W(60);
const ab=await p.evaluate(x=>{const L=__rb.lay,p=__rb.G.pads[0];return [p.tx,(x-L.FX)/L.SC]},120);chk('follow-finger maps the finger x',Math.abs(ab[0]-ab[1])<1||ab[0]>ab[1],ab);await T('touchEnd');
// 7. content: at least 10 events, every picture is there
const evs=await p.evaluate(()=>window.RB_VOYAGE.events.map(e=>e.art));const uniq=[...new Set(evs)];
const miss=[];for(const a of uniq){const r=await p.request.get('http://127.0.0.1:'+PORT+'/art/events/'+a+'.webp');if(r.status()!==200)miss.push(a)}
chk('ten or more events, all pictures',evs.length>=10&&!miss.length,miss);
for(const f of ['art/cockpit/cockpit-phone.webp','art/cockpit/cockpit-wide.webp','art/cockpit/planet-stream.webp']){const r=await p.request.get('http://127.0.0.1:'+PORT+'/'+f);chk(f,r.status()===200)}
chk('no errors',!errs.length,errs);await ctx.close();
await b.close();console.log(JSON.stringify(ok.length)+' ok');console.log(JSON.stringify(bad))})();
