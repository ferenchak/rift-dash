const {chromium,devices}=require(process.argv[2]+'/playwright');const fs=require('fs');const {spawn}=require('child_process');const L='/tmp/t4/node_modules/three/';const F='/tmp/t3/node_modules/@fontsource/';
const CSS=`@font-face{font-family:"Grenze Gotisch";font-weight:600 800;src:url(/f/g.woff2)}@font-face{font-family:Sora;font-weight:400;src:url(/f/s4.woff2)}@font-face{font-family:Sora;font-weight:500;src:url(/f/s5.woff2)}@font-face{font-family:Sora;font-weight:600 700;src:url(/f/s6.woff2)}`;
const FM={g:'grenze-gotisch/files/grenze-gotisch-latin-800-normal.woff2',s4:'sora/files/sora-latin-400-normal.woff2',s5:'sora/files/sora-latin-500-normal.woff2',s6:'sora/files/sora-latin-600-normal.woff2'};
// t41: v5 live ops. Save migration (credits -> stargold, core upgrades -> directions, welcome shards once), currency names on screen,
// daily tasks and the daily/weekly/monthly tracks, day reset and a clock moved back, the supply drop, upgrade directions, the shop
// (Nova and stargold buys, the in-app sheet without a bridge, a mock StoreKit bridge, duplicate transactions, the starter pack once),
// energy refills, survival (endless rows, result, local best, offline queue), fastest clears, and the leaderboard API in server.mjs.
async function prep(p,errs){p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource/.test(m.text()))errs.push('console:'+m.text())});
await p.route(/three@0\.187\.0\//,r=>{const u=r.request().url();const f=L+u.split('three@0.187.0/')[1];r.fulfill({body:fs.readFileSync(f),contentType:'application/javascript'})});
await p.route(/fonts\.googleapis/,r=>r.fulfill({contentType:'text/css',body:CSS}));
await p.route(/\/f\/\w+\.woff2/,r=>{const k=r.request().url().match(/\/f\/(\w+)\.woff2/)[1];r.fulfill({body:fs.readFileSync(F+FM[k]),contentType:'font/woff2'})});
await p.route(/voice\//,r=>r.fulfill({status:404}));await p.route(/posthog|devnet/,r=>r.fulfill({status:204}))}
const ok=[],bad=[];const chk=(n,c,x)=>{(c?ok:bad).push(n+(x!==undefined?' '+JSON.stringify(x):''))};
const stars={};for(let i=0;i<23;i++)stars[i]=3;
const SV={rb:{lvl:23,stars,bit:900,eth:6,up:{power:3,lives:1,dur:2,ring:1,luck:2,width:1},seen:{boot:1,boot2:1,launch:1},cal:{coins:['bit','pup'],style:'careful',goal:'story'}},mute:true};
const ROOT=process.cwd().includes('rift-dash')?process.cwd():'/home/user/rift-dash';
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});const errs=[];
const ctx=await b.newContext(Object.assign({},devices['iPhone 13']));const p=await ctx.newPage();await prep(p,errs);
await p.addInitScript(v=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.clear();localStorage.setItem('riftdash2',v)}},JSON.stringify(SV));
await p.goto('http://127.0.0.1:8766/?flat#test');await p.waitForTimeout(900);
// 1. migration
const m=await p.evaluate(()=>{const r=__rb.rb;return {q:r.q,dir:r.lo.dir,parts:r.lo.parts,up:r.up,bit:r.bit,eth:r.eth}});
chk('welcome shards',m.q===50,m.q);chk('stargold kept, blueprints folded in (v5r3: 25 each)',m.bit===900+6*25&&m.eth===0,m.bit);
chk('core upgrades became directions',m.dir.core===15&&m.dir.pups===12&&m.dir.salv===16&&m.dir.hull===0,m.dir);
chk('rb.up kept or better',m.up.power>=3&&m.up.lives>=1&&m.up.dur>=2&&m.up.ring>=1&&m.up.luck>=2&&m.up.width===1,m.up);
chk('welcome parts',Object.values(m.parts).every(v=>v===10),m.parts);
await p.reload();await p.waitForTimeout(800);
chk('migrates once',await p.evaluate(()=>__rb.rb.q===50&&__rb.rb.lo.parts.hull===10));
// 2. names on screen
const home=await p.evaluate(()=>document.body.innerText);chk('no credits word on home',!/credit/i.test(home));
chk('top bar aria',await p.evaluate(()=>/stargold, 50 Nova/.test(document.getElementById('curB').getAttribute('aria-label'))));
await p.click('#curB');await p.waitForTimeout(250);const cu=await p.evaluate(()=>document.getElementById('cuL').innerText);
chk('supplies sheet names',/stargold/.test(cu)&&/Nova/.test(cu)&&!/credit/i.test(cu),cu.slice(0,80));await p.keyboard.press('Escape');await p.waitForTimeout(150);
// 3. tasks and tracks
const L=()=>p.evaluate(()=>__rb.LIVE.test);
const t=await p.evaluate(()=>{const T=__rb.LIVE.test,D=T.day();return {n:D.list.length,first:D.list[0].k,ks:D.list.map(x=>x.k)}});
chk('four tasks, clear first',t.n===4&&t.first==='clear',t);
for(let i=0;i<3;i++){await p.evaluate(()=>{__rb.toMenu();__rb.newGame('solo',5);__rb.G.t=30;for(const k of __rb.G.bricks)if(k.hp!==Infinity)k.hp=0;__rb.step(1/60)});await p.waitForTimeout(2200);await p.evaluate(()=>{if(__rb.TK)__rb.endTalk()});await p.waitForTimeout(600)}
await p.evaluate(()=>{__rb.toMenu()});await p.waitForTimeout(300);
const c1=await p.evaluate(()=>{const D=__rb.LIVE.test.day();return {p:D.list[0].p,fast:__rb.rb.lo.fast['lvl-6']}});
chk('clears count',c1.p===3,c1);chk('fastest clear kept',c1.fast>0,c1);
await p.click('#chestB');await p.waitForTimeout(300);chk('rewards hub from Rewards',await p.evaluate(()=>!document.getElementById('loRew').hidden));
await p.click('[data-task="0"]');await p.waitForTimeout(200);
const pts=await p.evaluate(()=>{const r=__rb.rb.lo;return [r.d.pts,r.w.pts,r.m.pts,r.d.list[0].got]});chk('claim fills three tracks',pts.join()==='20,20,20,1',pts);
const ch0=await p.evaluate(()=>__rb.rb.chests.common|0);await p.click('[data-node="d:0"]');await p.waitForTimeout(250);
chk('node pays a chest',await p.evaluate(c=>(__rb.rb.chests.common|0)===c+1&&!document.getElementById('msg').hidden,ch0));
chk('node once',await p.evaluate(()=>__rb.LIVE.test.claimNode('d',0)===null));
await p.click('#msgP [data-a="lo-open"]');await p.waitForTimeout(250);chk('open it now',await p.evaluate(()=>!document.getElementById('chest').hidden));
const pt0=await p.evaluate(()=>Object.values(__rb.rb.lo.parts).reduce((a,b)=>a+b,0));
await p.click('#chGo');await p.waitForTimeout(900);
chk('chest pays parts',await p.evaluate(n=>Object.values(__rb.rb.lo.parts).reduce((a,b)=>a+b,0)>n,pt0));
chk('chest task counted',await p.evaluate(()=>{const x=__rb.LIVE.test.day().list.find(t=>t.k==='chest');return !x||x.p===1}));
for(let i=0;i<8&&await p.evaluate(()=>!document.getElementById('chest').hidden);i++){if(await p.evaluate(()=>!document.getElementById('chGo').hidden)){await p.click('#chGo');await p.waitForTimeout(900)}await p.click('#chX');await p.waitForTimeout(300)}chk('back to the hub after the chest',await p.evaluate(()=>!document.getElementById('loRew').hidden));
// 4. day reset and the clock moved back
const dr=await p.evaluate(()=>{const T=__rb.LIVE.test,r=__rb.rb.lo;const k0=T.day().k;r.d.k='2000-01-01';const k1=T.day().k;const fresh=r.d.pts===0;r.dmax='2099-01-01';const k2=T.dayNow();r.dmax=k0;r.d.k=k0;return {k0,k1,fresh,k2}});
chk('new day, new tasks',dr.k1===dr.k0&&dr.fresh,dr);chk('clock back keeps the later day',dr.k2==='2099-01-01',dr);
await p.evaluate(()=>{const T=__rb.LIVE.test;__rb.rb.lo.d.k='2000-01-01';T.day()});
// 5. supply drop
const sd=await p.evaluate(()=>{const T=__rb.LIVE.test,D=__rb.rb.lo.drop;D.n=0;D.t=Date.now()+(__rb.rb.enSkew||0);const a=T.drop().n;__rb.skew(8*3600e3+1000);const b=T.drop().n;__rb.skew(48*3600e3);const c=T.drop().n;D.t=Date.now()+(__rb.rb.enSkew||0)+9e9;const d=T.drop().t<=Date.now()+(__rb.rb.enSkew||0);return {a,b,c,d}});
chk('supply drop every 8 h, cap 2, clock back',sd.a===0&&sd.b===1&&sd.c===2&&sd.d,sd);
// 6. upgrade directions
const up=await p.evaluate(()=>{const T=__rb.LIVE.test,r=__rb.rb;r.bit=5000;const c=T.dirCost('hull'),b0=r.bit,p0=r.lo.parts.hull;const okk=T.upDir('hull');const m=__rb.LIVE.mul('hull');
  r.lo.parts.core=999;r.bit=999999;for(let i=0;i<10;i++)T.upDir('core');return {okk,paid:b0-r.bit,c,p:p0-r.lo.parts.hull,m,core:r.lo.dir.core,power:r.up.power,lives:r.up.lives}});
chk('hull level costs stargold and plates',up.okk&&up.p===up.c.parts&&up.m>1,up);chk('core milestones drive rb.up',up.core===25&&up.power===5&&up.lives===2,up);
const ul=await p.evaluate(()=>{const T=__rb.LIVE.test,r=__rb.rb;r.lo.dir.thr=30;r.lo.parts.thr=50;r.q=0;r.bit=1e6;const c=T.dirCost('thr');const a=T.upDir('thr');r.q=500;const b=T.upDir('thr');return {c,a,b,q:r.q,l:r.lo.dir.thr}});
chk('ultra needs Nova',ul.c.q===100&&!ul.a&&ul.b&&ul.q===400&&ul.l===31,ul);
await p.evaluate(()=>__rb.goTab('forge'));await p.waitForTimeout(300);chk('upgrades tab first',await p.evaluate(()=>!document.getElementById('ft_up').hidden&&document.querySelectorAll('#ft_up .lo-dir').length===5));
// 7. shop
await p.evaluate(()=>{__rb.toMenu();__rb.rb.q=100});await p.click('#loShopS');await p.waitForTimeout(300);chk('shop open',await p.evaluate(()=>!document.getElementById('loShop').hidden));
const r0=await p.evaluate(()=>__rb.rb.chests.rare|0);await p.click('[data-buy="chest"][data-k="rare"]');await p.waitForTimeout(300);
chk('rare chest for 60 shards',await p.evaluate(r=>__rb.rb.q===40&&(__rb.rb.chests.rare|0)===r+1,r0));
await p.evaluate(()=>{if(!document.getElementById('chest').hidden)document.getElementById('chX').click()});await p.waitForTimeout(200);
await p.evaluate(()=>{__rb.LIVE.open('loShop');__rb.LIVE.renderShop()});await p.waitForTimeout(200);
await p.click('[data-buy="chest"][data-k="epic"]');await p.waitForTimeout(200);chk('not enough shards',await p.evaluate(()=>/Not enough yet/.test(document.getElementById('msgP').innerText)&&__rb.rb.q===40));
await p.click('#msgP [data-a="lo-shop"]');await p.waitForTimeout(200);
await p.click('[data-iap="rb.nova.500"]');await p.waitForTimeout(200);chk('in-app sheet on the web',await p.evaluate(()=>/Available in the app/.test(document.getElementById('msgP').innerText)&&__rb.rb.q===40));
await p.click('#msgP [data-a="lo-shop"]');await p.waitForTimeout(200);
const iap=await p.evaluate(async()=>{let n=0;window.RB_IAP={buy:id=>Promise.resolve({ok:true,id:'tx'+(id==='rb.nova.500'?1:++n+10)})};const T=__rb.LIVE.test;await T.buyReal('rb.nova.500');const a=__rb.rb.q;await T.buyReal('rb.nova.500');const b=__rb.rb.q;
  await T.buyReal('rb.offer.starter');const s1=__rb.rb.q,sk=__rb.rb.skins.includes('nebula');await T.buyReal('rb.offer.starter');const s2=__rb.rb.q;window.RB_IAP={buy:()=>Promise.resolve({ok:false})};await T.buyReal('rb.nova.80');const c=__rb.rb.q;delete window.RB_IAP;return {a,b,s1,s2,sk,c}});
chk('bridge grants 500',iap.a===540,iap);chk('duplicate transaction ignored',iap.b===540,iap);chk('starter pack once',iap.s1===740&&iap.s2===740&&iap.sk,iap);chk('cancelled purchase grants nothing',iap.c===740,iap);
await p.evaluate(()=>{document.getElementById('msg').hidden=true});
// 8. energy refill
const en=await p.evaluate(()=>{const e=__rb.en();e.n=2;const q=__rb.rb.q;__rb.LIVE.test.buySoft('energy');return {n:__rb.en().n,dq:q-__rb.rb.q}});chk('energy refill 20 for 40',en.n===22&&en.dq===40,en);
await p.evaluate(()=>{document.getElementById('msg').hidden=true;__rb.toMenu()});
// 9. survival
chk('survival button open',await p.evaluate(()=>!document.getElementById('loSurvS').hidden));
const sv=await p.evaluate(()=>{const R=__rb;R.LIVE.test.survStart();const G=R.G;if(G.mode!=='surv')return {mode:G.mode};for(const k of G.bricks)if(k.hp!==Infinity)k.hp=0;R.step(1/60);const refill=G.bricks.filter(k=>k.hp>0).length;
  for(let i=0;i<60*50;i++){const pd=G.pads[0];let lo=null;for(const c of G.balls)if(!c.stuck&&c.vy>0&&(!lo||c.y>lo.y))lo=c;if(lo)pd.tx=pd.x=lo.x;for(const c of G.balls)if(c.stuck){c.stuck=null;c.vx=50;c.vy=-300}R.step(1/60);if(G.over)break}
  const t=G.t;G.lives=1;G.balls.length=0;R.step(1/60);return {mode:G.mode,refill,t,over:G.over,best:R.rb.lo.sbest}});
chk('survival refills an empty field',sv.mode==='surv'&&sv.refill>0,sv);chk('survival ends with a best',sv.over&&sv.best>5,sv);
await p.waitForTimeout(600);chk('survival result',await p.evaluate(()=>/You held/.test(document.getElementById('msgP').innerText)));
chk('offline: run queued for the board',await p.evaluate(()=>__rb.rb.lo.lbq.some(x=>x.b==='surv')));
await p.click('#msgP [data-a="lo-surv"]');await p.waitForTimeout(900);
chk('ranks page offline: one Resets in tag over the board (v5r10), podium and your rank card (v5r14: or your row as the card), no error box',await p.evaluate(()=>{const B=document.getElementById('loSurvB');return !document.getElementById('loSurv').hidden&&B.querySelectorAll('.lo-tag').length===1&&/Resets in \d+[dh]/.test(B.innerText)&&B.querySelectorAll('.lo-bot').length>=6&&!/\(AI\)/.test(B.innerText)&&!!B.querySelector('.lo-pod')&&!!B.querySelector('.lo-mecard,.lo-rows li.me.big')&&/Your best/.test(B.innerText)&&!B.querySelector('.lo-off')}));
chk('no errors (static)',!errs.length,errs.slice(0,3));
// 10. the leaderboard API (server.mjs serves the game and /api/lb)
const DIR='/tmp/t41lb_'+Date.now();const srv=spawn('node',['server.mjs'],{cwd:ROOT,env:Object.assign({},process.env,{PORT:'8797',DATA_DIR:DIR}),stdio:'ignore'});await new Promise(r=>setTimeout(r,900));
try{
const ctx2=await b.newContext(Object.assign({},devices['iPhone 13']));const q=await ctx2.newPage();const e2=[];await prep(q,e2);
await q.addInitScript(v=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.clear();localStorage.setItem('riftdash2',v)}},JSON.stringify(SV));
await q.goto('http://127.0.0.1:8797/?flat#test');await q.waitForTimeout(900);
const api=await q.evaluate(async()=>{const T=__rb.LIVE.test;T.setName('Nova Test');const a=await T.lbPost('surv',95.5,{rocks:200});const bad=await T.lbPost('surv',2,{rocks:1});const g=await T.lbGet('surv');const l=await T.lbPost('lvl-6',30.2,{rocks:50});const l2=await T.lbPost('lvl-6',3,{rocks:50});
  const r=await fetch('/api/lb/surv',{method:'POST',body:JSON.stringify({id:'p_zzzzzzzzzz',name:'x',s:50})});return {a,bad,g,l,l2,nm:r.status}});
chk('post a survival time',api.a&&api.a.ok&&api.a.rank===1,api.a);chk('too short rejected',api.bad===null,api.bad);chk('board lists the name',api.g&&api.g.top[0].name==='Nova Test'&&api.g.me&&api.g.me.rank===1,api.g);
chk('fastest clear posted',api.l&&api.l.ok,api.l);chk('impossible clear rejected',api.l2===null);chk('bad name rejected',api.nm===400,api.nm);
const rl=await q.evaluate(async()=>{let c=0;for(let i=0;i<25;i++){const r=await fetch('/api/lb/lvl-7',{method:'POST',body:JSON.stringify({id:'p_rate0000001',name:'Rate',s:40+i,m:{rocks:40}})});if(r.status===429)c++}return c});chk('rate limit',rl>0,rl);
await q.evaluate(()=>__rb.LIVE.open('loSurv'));await q.evaluate(()=>__rb.LIVE.renderSurv());await q.waitForTimeout(900);
chk('board on the survival page',await q.evaluate(()=>/Nova Test/.test(document.getElementById('loSurvB').innerText)));
chk('no errors (server)',!e2.length,e2.slice(0,3));
await new Promise(r=>setTimeout(r,5600));chk('board saved to DATA_DIR',fs.existsSync(DIR+'/leaderboards.json'));
}finally{srv.kill()}
console.log(ok.length+' ok');console.log(JSON.stringify(bad));await b.close()})();
