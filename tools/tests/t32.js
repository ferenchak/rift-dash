const {chromium}=require(process.argv[2]+'/playwright');const fs=require('fs');const L='/tmp/t4/node_modules/three/';const F='/tmp/t3/node_modules/@fontsource/';
const CSS=`@font-face{font-family:"Grenze Gotisch";font-weight:600 800;src:url(/f/g.woff2)}@font-face{font-family:Sora;font-weight:400;src:url(/f/s4.woff2)}@font-face{font-family:Sora;font-weight:500;src:url(/f/s5.woff2)}@font-face{font-family:Sora;font-weight:600 700;src:url(/f/s6.woff2)}`;
const FM={g:'grenze-gotisch/files/grenze-gotisch-latin-800-normal.woff2',s4:'sora/files/sora-latin-400-normal.woff2',s5:'sora/files/sora-latin-500-normal.woff2',s6:'sora/files/sora-latin-600-normal.woff2'};
async function page(b,w,h,errs,mob){const p=await b.newPage({viewport:{width:w,height:h},hasTouch:!!mob,isMobile:!!mob,deviceScaleFactor:mob?2:1});p.on('pageerror',e=>errs.push(e.message));
await p.route(/three@0\.187\.0\//,r=>{const u=r.request().url();const f=L+u.split('three@0.187.0/')[1];r.fulfill({body:fs.readFileSync(f),contentType:'application/javascript'})});
await p.route(/fonts\.googleapis/,r=>r.fulfill({contentType:'text/css',body:CSS}));
await p.route(/\/f\/\w+\.woff2/,r=>{const k=r.request().url().match(/\/f\/(\w+)\.woff2/)[1];r.fulfill({body:fs.readFileSync(F+FM[k]),contentType:'font/woff2'})});
await p.route(/voice\//,r=>r.fulfill({status:404}));await p.route(/posthog|devnet/,r=>r.fulfill({status:204}));return p}
// t32: phase 3. mission board (progress + claim + chip), raid dock (fuel, start, three parts, finish, board), the relay gate after level 50, one level per galaxy rule. Screenshots at 390x844 and 1280x800.
const O='/tmp/rb/';fs.mkdirSync(O,{recursive:true});
const stars={};for(let i=0;i<50;i++)stars[i]=2;
const SV={rb:{lvl:50,bit:900,eth:20,sol:3,stars,part:{hull:2,thr:2,cra:1,shd:1},cal:{coins:['bit','usd'],style:'careful',goal:'story'},seen:{boot:1,boot2:1,credits:1,w0_in:1,w4_out:1},
  base:{on:1,starter:1,cr:600,bp:20,mod:{hangar:2,storage:2,uplink:1,foundry:1,defence:0},ships:['skiff','hauler'],cores:['plasma','iron']},mat:{stone:200,metal:200,ice:150,plat:3,oliv:4,diam:2,dust:1}},mute:true};
const ok=[],bad=[];const chk=(n,c,x)=>{(c?ok:bad).push(n+(x!==undefined?' '+JSON.stringify(x):''))};
const settle=(p,ms)=>p.waitForTimeout(ms||250);
async function playOut(p,secs){return p.evaluate(async s=>{const R=__rb;for(let i=0;i<s*60;i++){const G=R.G;if(!G||G.over)break;const pd=G.pads[0];let lo=null;for(const b of G.balls)if(!b.stuck&&b.vy>0&&(!lo||b.y>lo.y))lo=b;if(lo)pd.tx=lo.x;if(G.balls.some(b=>b.stuck)){G.launched=1;for(const b of G.balls)if(b.stuck){b.vx=60;b.vy=-280;b.stuck=null}}if(G.slow>0)G.slow=0;R.step(1/60);if(i%120===0)await new Promise(r=>setTimeout(r,0))}const G=R.G;return G&&{over:G.over,won:G.won,left:G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity).length,t:Math.round(G.t)}},secs)}
async function finish(p){let r=await playOut(p,40);if(r&&!r.over){await p.evaluate(()=>{for(const k of __rb.G.bricks)if(k.hp!==Infinity&&k.k!=='B')k.hp=Math.min(k.hp,1);if(__rb.G.boss)__rb.G.boss.hp=1});r=await playOut(p,60)}
  if(r&&!r.over){await p.evaluate(()=>{const G=__rb.G;for(const k of G.bricks)if(k.hp!==Infinity)k.hp=0;if(G.mirQ)G.mirQ.length=0;G.slow=0});r=await playOut(p,2)}return r}
async function skipScenes(p){for(let i=0;i<12;i++){const s=await p.evaluate(()=>({talk:!document.getElementById('talk').hidden,G:!!__rb.G}));if(s.G)return true;if(s.talk)await p.click('#tSkip');else await p.mouse.click(5,400);await settle(p,300)}return false}
(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const errs=[];const log=(...a)=>console.log(...a);
for(const [w,h,tag] of [[390,844,'m'],[1280,800,'d']]){
const p=await page(b,w,h,errs,0);const ev=[];p.on('request',r=>{if(/posthog/.test(r.url())){try{ev.push(JSON.parse(r.postData()).event)}catch(e){}}});
await p.addInitScript(v=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',v)}},JSON.stringify(SV));
p.on('pageerror',e=>console.log('STACK',e.stack));p.on('console',m=>{if(m.type()==='error'&&!/404|Failed to load resource/.test(m.text()))errs.push('console:'+m.text())});
await p.goto('http://127.0.0.1:8766/#test');await settle(p,900);
// ---- missions
const ms0=await p.evaluate(()=>{const L=__rb.base.msAll();return {n:L.length,wk:L.filter(m=>m.wk).length,kinds:L.map(m=>m.k+':'+m.n)}});chk('missions generated',ms0.n===4&&ms0.wk===1,ms0);
const pr0=await p.evaluate(()=>__rb.base.msAll().reduce((a,m)=>a+m.p,0));
await p.evaluate(()=>__rb.newGame('solo',12));await settle(p,300);const r0=await finish(p);await settle(p,900);
const pr1=await p.evaluate(()=>__rb.base.msAll().map(m=>m.k+' '+m.p+'/'+m.n));log(tag,'progress',JSON.stringify(pr1),JSON.stringify(r0));
chk('missions progress',await p.evaluate(a=>__rb.base.msAll().reduce((s,m)=>s+m.p,0)>a,pr0),pr1);
await p.evaluate(()=>{document.getElementById('msg').hidden=true;__rb.toMenu()});
await p.evaluate(()=>{const m=__rb.base.msAll()[1];m.p=m.n;__rb.toMenu()});await settle(p);
chk('menu chip',await p.evaluate(()=>!document.getElementById('msnN').hidden&&+document.getElementById('msnN').textContent>=1));
await p.screenshot({path:O+'r32_menu_chip_'+tag+'.png'});
if(!(await p.isVisible('#msnB')))await p.evaluate(()=>__rb.goTab('levels'));await p.waitForTimeout(200);await p.click('#msnB');await settle(p,500);chk('chip opens board',await p.evaluate(()=>!document.getElementById('base').hidden&&document.querySelector('#baseP h3').textContent==='Task board'));
await p.screenshot({path:O+'r32_missions_'+tag+'.png'});await p.evaluate(()=>document.getElementById('baseP').scrollIntoView());await p.screenshot({path:O+'r32_missions_panel_'+tag+'.png'});
const before=await p.evaluate(()=>JSON.stringify([__rb.rb.bit,__rb.rb.eth,__rb.rb.mat]));
await p.click("[data-claim=\"1\"]");await settle(p,400);
chk('claimed',await p.evaluate(b=>__rb.base.msAll()[1].got===1&&JSON.stringify([__rb.rb.bit,__rb.rb.eth,__rb.rb.mat])!==b,before));
chk('mission_claimed event',ev.includes('mission_claimed'),ev.slice(-5));
chk('no second claim after a clock change',await p.evaluate(()=>{const M=__rb.rb.base.ms;M.d='2000-01-01';M.wk='';const L=__rb.base.msAll();return L[1].got===1&&__rb.base.claim(1)===false}));
// ---- raid dock
await p.click('[data-mod="raids"]');await settle(p);await p.screenshot({path:O+'r32_raid_unbuilt_'+tag+'.png'});
await p.click('[data-up="raids"]');await p.evaluate(()=>__rb.base.finish());await settle(p,400);chk('dock built',await p.evaluate(()=>__rb.rb.base.mod.raids===1&&__rb.rb.base.raid.fuel===0));
await p.evaluate(()=>{Object.assign(__rb.rb.mat,{stone:150,metal:150,ice:150,plat:9,oliv:9,diam:9,dust:9});__rb.rb.bit+=3000;__rb.rb.eth+=30;__rb.base.upgrade('raids');__rb.base.finish();__rb.base.upgrade('raids');__rb.base.finish();__rb.base.sel('raids')});await settle(p);
await p.click('[data-raid="1"]');await p.click('[data-tier="3"]');await settle(p,300);
await p.screenshot({path:O+'r32_raids_'+tag+'.png'});
// v5r3: no fuel cells; a raid costs 6 energy
await p.click('[data-mod="foundry"]');await settle(p);chk('no fuel row',!(await p.$('[data-fuel]')));
const en0=await p.evaluate(()=>{__rb.rb.en.n=Math.max(__rb.rb.en.n,12);return __rb.rb.en.n});
await p.click('[data-mod="raids"]');await settle(p);await p.click('[data-rgo]');await settle(p,500);
const rs=await p.evaluate(()=>({mode:__rb.G&&__rb.G.mode,en:__rb.rb.en.n,mods:__rb.G.L.mods,hud:document.getElementById('hLvl').textContent}));chk('raid started',rs.mode==='raid'&&rs.en===en0-6,rs);chk('raid_started event',ev.includes('raid_started'));
await settle(p,400);await p.screenshot({path:O+'r32_raidplay_'+tag+'.png'});
for(let part=0;part<3;part++){const r=await finish(p);await settle(p,500);chk('raid part '+(part+1),r&&r.won,r);if(part<2){await p.click('[data-a=rnext]');await settle(p,400);chk('part '+(part+2)+' runs',await p.evaluate(n=>__rb.G.mode==='raid'&&__rb.RAID.part===n,part+1))}}
const rend=await p.evaluate(()=>({card:document.getElementById('msgP').innerText.slice(0,200),best:Object.values(__rb.rb.base.raid.best)}));log(tag,'raid end',JSON.stringify(rend));
chk('raid finished',/Run cleared/.test(rend.card)&&rend.best.length===1&&ev.includes('raid_finished'),rend);
await p.screenshot({path:O+'r32_raidend_'+tag+'.png'});
await p.click('[data-a=rbase]');await settle(p,400);chk('board shown',await p.evaluate(()=>!!document.querySelector('.rboard li')));await p.screenshot({path:O+'r32_raidboard_'+tag+'.png'});
// targets in the base
const small=await p.evaluate(()=>[...document.querySelectorAll('#base button')].filter(b=>b.getClientRects().length).filter(b=>{const r=b.getBoundingClientRect();return r.height<44||r.width<44}).map(b=>b.textContent.slice(0,20)));chk('targets',!small.length,small);
const ov=await p.evaluate(()=>[...document.querySelectorAll('#base *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>innerWidth+1}).map(e=>e.className||e.tagName).slice(0,5));chk('no overflow',!ov.length,ov);
const txt=await p.evaluate(()=>document.getElementById('base').innerText);chk('no dot joins or caps',!/ · /.test(txt)&&!/\b[A-Z]{4,}\b/.test(txt));
// ---- relay gate
await p.evaluate(()=>{__rb.rb.base.cr+=200;__rb.rb.base.bp+=8;__rb.rb.mat.metal+=60;__rb.base.sel('hangar')});await settle(p);
await p.click('[data-ship="long"]');await settle(p,300);chk('long-range built',await p.evaluate(()=>__rb.rb.base.ships.includes('long')));
await p.keyboard.press('Escape');await settle(p,400);
chk('menu offers gate',await p.evaluate(()=>document.getElementById('playT').textContent==='Fly to the ring'));   // v5r15: the ring everywhere
await p.click('#playB');await settle(p,3400);
await p.evaluate(()=>{});if(await p.evaluate(()=>document.getElementById('talk').hidden))await p.mouse.click(5,400);await settle(p,2200);
await p.screenshot({path:O+'r32_gate_'+tag+'.png'});
chk('gate scene',await p.evaluate(()=>!document.getElementById('talk').hidden&&document.getElementById('tWho').textContent.length>0));
await skipScenes(p);await settle(p,500);
const g1=await p.evaluate(()=>({gate:__rb.rb.gate,mode:__rb.G&&__rb.G.mode,well:!!(__rb.G&&__rb.G.well),hud:document.getElementById('hLvl').textContent}));chk('gate opened',g1.gate===1&&g1.mode==='galaxy'&&g1.well,g1);chk('gate_opened event',ev.includes('gate_opened'));
// well bends a core
const bendv=await p.evaluate(()=>{const G=__rb.G,w=G.well,b=G.balls[0];b.stuck=null;G.launched=1;b.x=w.x-40;b.y=w.y+60;b.vx=0;b.vy=-300;__rb.step(1/60);__rb.step(1/60);return Math.abs(b.vx)});chk('well bends',bendv>5,bendv);
await settle(p,1200);await p.screenshot({path:O+'r32_sgra_'+tag+'.png'});
const gw=await finish(p);chk('sgra level won',gw&&gw.won,gw);await settle(p,900);await p.evaluate(()=>document.getElementById('msg').hidden=true);
// gas
await p.evaluate(()=>{__rb.rb.seen.g6_in=1;__rb.newGame('galaxy',10)});await settle(p,300);
const gas=await p.evaluate(()=>{const G=__rb.G,z=G.gas[0],b=G.balls[0];b.stuck=null;G.launched=1;b.x=z.x;b.y=z.y;b.vx=100;b.vy=-200;__rb.step(1/60);const v1=Math.hypot(b.vx,b.vy);b.x=z.x;b.y=z.y+z.ry*3;__rb.step(1/60);const v2=Math.hypot(b.vx,b.vy);b.x=170;b.y=500;b.vy=280;return [Math.round(v1),Math.round(v2),G.gas.length]});chk('gas slows',gas[2]===3&&gas[0]<gas[1]*.8,gas);
await settle(p,1500);await p.screenshot({path:O+'r32_lmc_'+tag+'.png'});
const lw=await finish(p);chk('lmc level won',lw&&lw.won,lw);await settle(p,900);await p.evaluate(()=>document.getElementById('msg').hidden=true);
// twin field
await p.evaluate(()=>{__rb.rb.seen.g7_in=1;__rb.newGame('galaxy',20)});await settle(p,300);
const tw=await p.evaluate(()=>{const G=__rb.G,C=(G.cols||11)-1,k=G.bricks.find(k=>/[123]/.test(k.k)&&k.ci>=0&&k.ci<C/2&&G.bricks.some(o=>o.by===k.by&&o.ci===C-k.ci)),t=G.bricks.find(o=>o.by===k.by&&o.ci===C-k.ci);const b=G.balls[0];b.stuck=null;G.launched=1;
  for(const x of [k,t]){x.hp=1;b.x=x.x+x.w/2;b.y=x.y+x.h+8;b.vx=0;b.vy=-300;__rb.step(1/60);__rb.step(1/60)}const q=G.mirQ.length;b.x=20;b.y=500;b.vy=300;for(let i=0;i<80;i++){G.pads[0].tx=b.x;__rb.step(1/60)}return {mir:G.bricks.filter(x=>x.mir&&x.hp>0).length,q}});
chk('twin respawn',tw.mir>0,tw);
await settle(p,600);await p.screenshot({path:O+'r32_andromeda_'+tag+'.png'});
const aw=await finish(p);chk('andromeda level won',aw&&aw.won,aw);await settle(p,900);await p.evaluate(()=>document.getElementById('msg').hidden=true);
// star map shows the chapters, menu shows the chapter
await p.evaluate(()=>__rb.toMenu());await settle(p,500);chk('menu chapter (sub line hidden unless boss/gate/depth)',await p.evaluate(()=>{const s=document.getElementById('mSub');return s.hidden===!s.textContent}),await p.evaluate(()=>document.getElementById('mSub').textContent));
await p.screenshot({path:O+'r32_menu_gal_'+tag+'.png'});
await p.click('#lvlB');await settle(p,500);chk('star map galaxy tab',await p.evaluate(()=>!!document.querySelector('[data-g]')&&document.querySelectorAll('#wTabs .pl').length===8));await p.screenshot({path:O+'r32_map_'+tag+'.png'});
// boss of each chapter runs
for(const gi of [9,19,29]){const r=await p.evaluate(gi=>{for(const id of ['g5_boss','g6_boss','g7_boss'])__rb.rb.seen[id]=1;__rb.newGame('galaxy',gi);const G=__rb.G;G.balls[0].stuck=null;G.launched=1;G.balls[0].vx=50;G.balls[0].vy=-280;for(let i=0;i<60*8;i++)__rb.step(1/60);return {boss:!!G.boss,hp:G.boss&&G.boss.hp}},gi);chk('boss '+gi,r.boss,r);await p.evaluate(()=>{__rb.G.over=true})}
await p.close()}
// old save without phase 3 fields
const q=await page(b,390,844,errs,0);await q.addInitScript(()=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',JSON.stringify({rb:{lvl:25,bit:10,seen:{boot:1,boot2:1},cal:{coins:['bit','usd'],style:'careful',goal:'story'},base:{on:1,starter:1,mod:{hangar:1}}}}))}});await q.goto('http://127.0.0.1:8766/#test');await settle(q,600);
chk('old save',await q.evaluate(()=>__rb.rb.base.mod.missions===1&&__rb.rb.base.mod.raids===0&&__rb.rb.base.raid.fuel===0&&__rb.base.msAll().length===4));await q.close();
log('ok',ok.length,'bad',JSON.stringify(bad));console.log(errs);await b.close()})();
