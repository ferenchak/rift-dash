const {chromium}=require(process.argv[2]+'/playwright');const fs=require('fs');const L='/tmp/t4/node_modules/three/';const F='/tmp/t3/node_modules/@fontsource/';
const CSS=`@font-face{font-family:"Grenze Gotisch";font-weight:600 800;src:url(/f/g.woff2)}@font-face{font-family:Sora;font-weight:400;src:url(/f/s4.woff2)}@font-face{font-family:Sora;font-weight:500;src:url(/f/s5.woff2)}@font-face{font-family:Sora;font-weight:600 700;src:url(/f/s6.woff2)}`;
const FM={g:'grenze-gotisch/files/grenze-gotisch-latin-800-normal.woff2',s4:'sora/files/sora-latin-400-normal.woff2',s5:'sora/files/sora-latin-500-normal.woff2',s6:'sora/files/sora-latin-600-normal.woff2'};
async function page(b,w,h,errs,mob){const p=await b.newPage({viewport:{width:w,height:h},hasTouch:!!mob,isMobile:!!mob,deviceScaleFactor:mob?2:1});p.on('pageerror',e=>errs.push(e.message));
await p.route(/three@0\.187\.0\//,r=>{const u=r.request().url();const f=L+u.split('three@0.187.0/')[1];r.fulfill({body:fs.readFileSync(f),contentType:'application/javascript'})});
await p.route(/fonts\.googleapis/,r=>r.fulfill({contentType:'text/css',body:CSS}));
await p.route(/\/f\/\w+\.woff2/,r=>{const k=r.request().url().match(/\/f\/(\w+)\.woff2/)[1];r.fulfill({body:fs.readFileSync(F+FM[k]),contentType:'font/woff2'})});
await p.route(/voice\//,r=>r.fulfill({status:404}));await p.route(/posthog|devnet/,r=>r.fulfill({status:204}));return p}
// t30: the base. unlock, every module, ship + core in a level, shipment + fast-forward, alloy, shower defence, screenshots
const O='/tmp/rb/';fs.mkdirSync(O,{recursive:true});
const SV={rb:{lvl:12,bit:900,eth:20,sol:3,stars:{},part:{hull:2,thr:2,cra:1,shd:1},cal:{coins:['bit','usd'],style:'careful',goal:'story',voucher:'shd'},vUsed:'shd',seen:{boot:1,boot2:1,w1_in:1,w1_mid:1,w1_boss:1,halving:1,consensus:1,rug_lesson:1,relight:1}},mute:true};
const ok=[],bad=[];const chk=(n,c,x)=>{(c?ok:bad).push(n+(x!==undefined?' '+JSON.stringify(x):''))};
async function settle(p,ms){await p.waitForTimeout(ms||250)}
// a story line (the first relight, a level-up) can open over the screen: close it before a click so it never eats the tap
async function clk(p,sel,o){await p.evaluate(()=>{for(let i=0;i<8&&window.__rb&&__rb.TK;i++)__rb.endTalk()});await p.click(sel,o)}
// fast play: aim the paddle under the lowest core and step the sim
async function playOut(p,secs){return p.evaluate(async s=>{const R=__rb;for(let i=0;i<s*60;i++){const G=R.G;if(!G||G.over)break;const pd=G.pads[0];let lo=null;for(const b of G.balls)if(!b.stuck&&b.vy>0&&(!lo||b.y>lo.y))lo=b;if(lo)pd.tx=lo.x;if(G.balls.some(b=>b.stuck))R.G.launched=1,(()=>{for(const b of G.balls)if(b.stuck){b.vx=60;b.vy=-280;b.stuck=null}})();if(G.slow>0)G.slow=0;R.step(1/60);if(i%120===0)await new Promise(r=>setTimeout(r,0))}const G=R.G;return G&&{over:G.over,won:G.won,left:G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity).length,t:Math.round(G.t),mat:G.matBanked||G.mat}},secs)}
(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const errs=[];const log=(...a)=>console.log(...a);
for(const [w,h,tag] of [[390,844,'m'],[1280,800,'d']]){
const p=await page(b,w,h,errs,0);await p.addInitScript(v=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',v)}},JSON.stringify(SV));
p.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource/.test(m.text()))errs.push('console:'+m.text())});
await p.goto('http://127.0.0.1:8766/#test');await settle(p,800);
// not there before the belt (v5: a feature's button appears when it opens), unlocked by the test hook
chk('no base tab before it opens (v5: no locked icons)',await p.evaluate(()=>document.getElementById('baseB').hidden&&!__rb.BASE.unlocked()));
await p.evaluate(()=>__rb.goTab('base'));await settle(p);chk('stays closed',await p.evaluate(()=>document.getElementById('base').hidden));
await p.evaluate(()=>{__rb.base.unlock();__rb.rb.xp=3000});await p.evaluate(()=>__rb.openBase());await settle(p,600);
chk('base opens',await p.evaluate(()=>!document.getElementById('base').hidden&&__rb.rb.base.starter===1));
await p.evaluate(()=>{const r=__rb.rb;Object.assign(r.mat,{stone:140,metal:120,ice:90,plat:3,oliv:4,diam:2,dust:1});r.bit+=400;r.eth+=8;__rb.base.sel('hangar')});await settle(p);
await p.screenshot({path:O+'r30_base_'+tag+'.png'});
// every module opens
for(const m of ['hangar','storage','uplink','foundry','missions','raids','defence']){await clk(p,'[data-mod="'+m+'"]');await settle(p,150);const t=await p.evaluate(()=>document.querySelector('#baseP h3').textContent);chk('module '+m,t.length>3,t)}
// build modules
await clk(p,'[data-mod="foundry"]');await clk(p,'[data-up="foundry"]');await p.evaluate(()=>__rb.base.finish());await settle(p);chk('foundry built',await p.evaluate(()=>__rb.rb.base.mod.foundry===1));
await clk(p,'[data-mod="hangar"]');await clk(p,'[data-up="hangar"]');await p.evaluate(()=>__rb.base.finish());await settle(p);chk('hangar 2',await p.evaluate(()=>__rb.rb.base.mod.hangar===2));
// alloy
const before=await p.evaluate(()=>__rb.rb.mat.metal);await clk(p,'[data-mod="foundry"]');await clk(p,'[data-make="osteel"]');await clk(p,'[data-make="osteel"]');await clk(p,'[data-make="comp"]');await settle(p,900);
chk('alloys made',await p.evaluate(b=>__rb.rb.base.alloy.osteel===2&&__rb.rb.base.alloy.comp===1&&__rb.rb.mat.metal===b-16,before));await p.screenshot({path:O+'r30_foundry_'+tag+'.png'});
// ship and core
await clk(p,'[data-mod="hangar"]');await clk(p,'[data-ship="interceptor"]');await settle(p);await clk(p,'[data-core="shard"]');await settle(p);
chk('picked',await p.evaluate(()=>[__rb.rb.base.ship,__rb.rb.base.core]).then(x=>x[0]==='interceptor'&&x[1]==='shard'));await p.screenshot({path:O+'r30_hangar_'+tag+'.png'});
// play a level with them
await p.evaluate(()=>__rb.newGame('solo',12));await settle(p,300);
const g0=await p.evaluate(()=>({w:__rb.G.pads[0].w,ship:__rb.G.ship.k,core:__rb.G.core.k}));chk('level ship',g0.ship==='interceptor'&&g0.core==='shard'&&g0.w<90,g0);   // v5r13: the paddle is 20% wider since v5r12 (hull tier 2 = 102, interceptor x.82 = 84)
await p.evaluate(()=>{__rb.G.balls[0].stuck=null;__rb.G.balls[0].vx=40;__rb.G.balls[0].vy=-280;__rb.G.launched=1});for(let i=0;i<40;i++){await p.evaluate(()=>__rb.step(1/60))}
await p.evaluate(()=>__rb.dash(1));await p.evaluate(()=>{for(let i=0;i<10;i++)__rb.step(1/60)});chk('dash',await p.evaluate(()=>__rb.G.pads[0].dashAt!=null));
await settle(p,400);await p.screenshot({path:O+'r30_play_'+tag+'.png'});
let r1=await playOut(p,60);if(r1&&!r1.over){await p.evaluate(()=>{for(const k of __rb.G.bricks)if(k.hp!==Infinity&&k.k!=='B')k.hp=Math.min(k.hp,1)});r1=await playOut(p,90)}if(r1&&!r1.over){await p.evaluate(()=>{for(const k of __rb.G.bricks)if(k.hp!==Infinity)k.hp=0});r1=await playOut(p,2)}await settle(p,900);log(tag,'card',await p.evaluate(()=>document.getElementById('msgP').innerText.replace(/\n/g,' | ')));await p.screenshot({path:O+'r30_clear_'+tag+'.png'});chk('level played',r1&&(r1.won||r1.over),r1);
const mats=await p.evaluate(()=>__rb.rb.mat);log(tag,'after level',JSON.stringify(r1),JSON.stringify(mats));
await p.evaluate(()=>{document.getElementById('msg').hidden=true});
// other cores in physics, briefly
for(const c of ['iron','thermal','magnet','gravity']){const res=await p.evaluate(c=>{const r=__rb.rb;if(!r.base.cores.includes(c))r.base.cores.push(c);r.base.core=c;r.base.ship='miner';if(!r.base.ships.includes('miner'))r.base.ships.push('miner');__rb.newGame('solo',13);const G=__rb.G;G.balls[0].stuck=null;G.balls[0].vx=50;G.balls[0].vy=-280;G.launched=1;for(let i=0;i<600&&!G.over;i++){const lo=G.balls.find(b=>b.vy>0);if(lo)G.pads[0].tx=lo.x;__rb.step(1/60)}return {core:G.core.k,left:G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity).length,drill:G.drill}},c);chk('core '+c,res.core===c,res)}
await p.evaluate(()=>{document.getElementById('msg').hidden=true;__rb.G.over=true});
// shipment
await p.evaluate(()=>__rb.openBase('uplink'));await settle(p);await clk(p,'[data-send]');await settle(p,900);
chk('sent',await p.evaluate(()=>!!__rb.rb.base.out));await p.screenshot({path:O+'r30_uplink_'+tag+'.png'});
const cr0=await p.evaluate(()=>__rb.rb.bit);await p.evaluate(()=>__rb.base.ff(11*60*1000));await settle(p,1200);
chk('landed',await p.evaluate(()=>!!document.querySelector('[data-unload]')));await clk(p,'[data-unload]');await settle(p);
chk('unloaded',await p.evaluate(c=>__rb.rb.bit>c&&!__rb.rb.base.out,cr0));
// storage growth over 30 h counts as 24 h
const st0=await p.evaluate(()=>__rb.rb.mat.stone);await p.evaluate(()=>__rb.base.ff(30*3600*1000));const st1=await p.evaluate(()=>__rb.rb.mat.stone);chk('growth capped',st1>st0&&st1<=Math.min(150,Math.ceil(st0*1.01**0+st0*.01*24)+1),[st0,st1]);
await clk(p,'[data-mod="storage"]');await settle(p);await p.screenshot({path:O+'r30_storage_'+tag+'.png'});
// shower: the new day after ff has a warning; build the ring, fit armour, defend
await p.evaluate(()=>{const b=__rb.rb.base;b.shw={d:new Date().toLocaleDateString('sv'),at:Date.now()+(b.skew||0)+3600e3,st:'warn'};__rb.rb.bit+=3000;__rb.rb.eth+=5;Object.assign(__rb.rb.mat,{stone:150,metal:150,ice:150,plat:9,oliv:9});});
await p.evaluate(()=>__rb.openBase('defence'));await settle(p);await clk(p,'[data-up="defence"]');await p.evaluate(()=>__rb.base.finish());await settle(p);await clk(p,'[data-arm="comp"]');await settle(p);
chk('armour',await p.evaluate(()=>__rb.rb.base.arm===1));await p.screenshot({path:O+'r30_defence_'+tag+'.png'});
await clk(p,'[data-shower]');await settle(p,400);chk('shower level',await p.evaluate(()=>__rb.G&&__rb.G.mode==='shower'&&__rb.G.L.shower===1&&document.getElementById('hLvl').textContent==='Meteor shower'));
await p.screenshot({path:O+'r30_shower_'+tag+'.png'});
const sr=await playOut(p,120);chk('shower resolved',sr&&sr.over,sr);await settle(p,300);
const sst=await p.evaluate(()=>__rb.rb.base.shw.st);chk('shower state',['won','hit'].includes(sst),sst);
await clk(p,'[data-a=base]');await settle(p,500);chk('back to base',await p.evaluate(()=>!document.getElementById('base').hidden));
// tier 3 refit needs an alloy
const t3=await p.evaluate(()=>{const r=__rb.rb;r.lvl=Math.max(r.lvl,30);r.bit=5000;r.eth=50;r.sol=5;r.part.thr=2;r.base.alloy.osteel=0;__rb.bay();const a=__rb.buyPart('thr');r.base.alloy.osteel=1;const b2=__rb.buyPart('thr');return [a,b2,r.part.thr,r.base.alloy.osteel]});chk('tier3 alloy',t3[0]===false&&t3[1]===true&&t3[2]===3&&t3[3]===0,t3);
// Escape closes the base back to the menu
await p.evaluate(()=>__rb.openBase());await p.keyboard.press('Escape');await settle(p);chk('escape',await p.evaluate(()=>!document.getElementById('menu').hidden&&document.activeElement.id==='baseB'));
// sizes: buttons in the base at least 44 px
await p.evaluate(()=>__rb.openBase('hangar'));await settle(p);
const small=await p.evaluate(()=>[...document.querySelectorAll('#base button')].filter(b=>b.getClientRects().length).filter(b=>{const r=b.getBoundingClientRect();return r.height<44||r.width<44}).map(b=>b.textContent.slice(0,20)));chk('targets',!small.length,small);
const ov=await p.evaluate(()=>[...document.querySelectorAll('#base *')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>innerWidth+1}).map(e=>e.className||e.tagName).slice(0,5));chk('no overflow',!ov.length,ov);
await p.close()}
// old save without base fields still loads
const q=await page(b,390,844,errs,0);await q.addInitScript(()=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',JSON.stringify({rb:{lvl:25,bit:10,seen:{boot:1,boot2:1},cal:{coins:['bit','usd'],style:'careful',goal:'story'}}}))}});await q.goto('http://127.0.0.1:8766/#test');await settle(q,600);
chk('old save',await q.evaluate(()=>__rb.rb.base.mod.hangar===1&&__rb.rb.mat.stone===0&&!document.getElementById('baseB').classList.contains('lock')));await q.close();
log('ok',ok.length,'bad',JSON.stringify(bad));console.log(errs);await b.close()})();
