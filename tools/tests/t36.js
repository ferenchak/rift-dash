const {chromium,devices}=require(process.argv[2]+'/playwright');const fs=require('fs');const L='/tmp/t4/node_modules/three/';const F='/tmp/t3/node_modules/@fontsource/';
const CSS=`@font-face{font-family:"Grenze Gotisch";font-weight:600 800;src:url(/f/g.woff2)}@font-face{font-family:Sora;font-weight:400;src:url(/f/s4.woff2)}@font-face{font-family:Sora;font-weight:500;src:url(/f/s5.woff2)}@font-face{font-family:Sora;font-weight:600 700;src:url(/f/s6.woff2)}`;
const FM={g:'grenze-gotisch/files/grenze-gotisch-latin-800-normal.woff2',s4:'sora/files/sora-latin-400-normal.woff2',s5:'sora/files/sora-latin-500-normal.woff2',s6:'sora/files/sora-latin-600-normal.woff2'};
// t36: the store build (v4). No crypto words on any screen; the core speeds up per hit and resets after a lost core; creeping rows end
// the level at the red line; a black hole bends the core and swallows drops; energy spend, refund, regen, offline regen and the gate;
// chest opening; building a module on a timer; player level-ups; tabs appear as they open (v5, no locked icons); the shell fits an iPhone 13.
async function prep(p,errs){p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource/.test(m.text()))errs.push('console:'+m.text())});
await p.route(/three@0\.187\.0\//,r=>{const u=r.request().url();const f=L+u.split('three@0.187.0/')[1];r.fulfill({body:fs.readFileSync(f),contentType:'application/javascript'})});
await p.route(/fonts\.googleapis/,r=>r.fulfill({contentType:'text/css',body:CSS}));
await p.route(/\/f\/\w+\.woff2/,r=>{const k=r.request().url().match(/\/f\/(\w+)\.woff2/)[1];r.fulfill({body:fs.readFileSync(F+FM[k]),contentType:'font/woff2'})});
await p.route(/voice\//,r=>r.fulfill({status:404}));await p.route(/posthog|devnet/,r=>r.fulfill({status:204}))}
const CRYPTO=/\b(bits?|ether|sol drops?|crypto|tokens?|coins?|rugs?|rug pull|airdrops?|hashrate|wallets?|blockchain|solana)\b/i;
const ok=[],bad=[];const chk=(n,c,x)=>{(c?ok:bad).push(n+(x!==undefined?' '+JSON.stringify(x):''))};
const stars={};for(let i=0;i<23;i++)stars[i]=3;
const SV={rb:{lvl:23,stars,bit:300,eth:4,sol:2,seen:{boot:1,boot2:1,launch:1},cal:{coins:['bit','pup'],style:'careful',goal:'story'},rocks:{'m-pallasite':1}},mute:true};
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});const errs=[];
const ctx=await b.newContext(Object.assign({},devices['iPhone 13']));const p=await ctx.newPage();await prep(p,errs);
await p.addInitScript(v=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',v)}},JSON.stringify(SV));
await p.goto('http://127.0.0.1:8766/?flat#test');await p.waitForTimeout(900);
// migration: sol drops became blueprints, xp came from old stars
chk('sol migrated (v5r3: blueprints fold into stargold)',await p.evaluate(()=>__rb.rb.sol===0&&__rb.rb.eth===0));chk('xp from stars',await p.evaluate(()=>__rb.rb.xp>0&&__rb.plvl()>=3),await p.evaluate(()=>[__rb.rb.xp,__rb.plvl()]));
// 1. no crypto words on any screen
const seen=[];const scan=async name=>{const t=await p.evaluate(()=>document.body.innerText);const m=t.match(CRYPTO);if(m)seen.push(name+': '+m[0]+' in "'+t.slice(Math.max(0,m.index-40),m.index+40).replace(/\n/g,' ')+'"')};
await scan('home');
for(const [tab,sub] of [['#upB','ships'],['#upB','core'],['#upB','skiff'],['#upB','paint'],['#lvlB',null],['#relB','rocks'],['#relB','space'],['#relB','relics'],['#baseB',null]]){await p.click(tab);await p.waitForTimeout(250);if(sub){await p.click(tab==='#upB'?'[data-ft='+sub+']':'[data-cx='+sub+']');await p.waitForTimeout(150)}await scan(tab+' '+(sub||''))}
for(const m of ['hangar','storage','uplink','missions','foundry','raids','defence']){await p.evaluate(m=>__rb.base.sel(m),m);await p.waitForTimeout(100);await scan('base '+m)}
await p.click('#homeB');await p.waitForTimeout(200);
for(const id of ['#profB','#curB','#enB','#setB','#duoB']){if(!(await p.isVisible(id)))await p.evaluate(()=>__rb.goTab('levels'));await p.waitForTimeout(200);await p.click(id);await p.waitForTimeout(250);await scan(id);await p.keyboard.press('Escape');await p.waitForTimeout(150)}
chk('wallet hidden in store build',await p.evaluate(()=>['walB','pWal'].every(i=>{const e=document.getElementById(i);return !e||e.hidden})&&!document.querySelector('script[src*=web3]')));
// a won and a lost level card
await p.evaluate(()=>{__rb.newGame('solo',23);for(const k of __rb.G.bricks)if(k.hp!==Infinity)k.hp=0;__rb.step(1/60)});await p.waitForTimeout(1800);await scan('win card');
await p.evaluate(()=>{__rb.toMenu();__rb.newGame('solo',23);const G=__rb.G;G.lives=1;G.balls.length=0;__rb.step(1/60)});await p.waitForTimeout(900);await scan('fail card');
chk('no crypto words',!seen.length,seen);
// 2. the core speeds up with hits, up to a cap, and resets when a core is lost
const sp=await p.evaluate(()=>{__rb.toMenu();__rb.newGame('solo',6);const G=__rb.G,b=G.balls[0];b.stuck=null;b.vx=50;b.vy=-300;const out=[];
  for(let i=0;i<60*40&&!G.over;i++){const pd=G.pads[0];let lo=null;for(const c of G.balls)if(!c.stuck&&c.vy>0&&(!lo||c.y>lo.y))lo=c;if(lo)pd.tx=pd.x=lo.x;for(const c of G.balls)if(c.stuck){c.stuck=null;c.vx=50;c.vy=-300}__rb.step(1/60);out.push(G.spd||0)}
  const max=Math.max(...out),lives=G.lives;G.balls.length=0;__rb.step(1/60);return {max,after:G.spd,lives0:lives,lives1:G.lives,ramp:G.ramp}});
chk('speeds up',sp.max>0.05&&sp.max<=0.4+1e-9,sp);chk('reset after lost core',sp.after===0&&sp.lives1===sp.lives0-1,sp);
// 3. creeping rows: a creep level from stage 2 ends at the red line
const cr=await p.evaluate(()=>{__rb.toMenu();const li=__rb.rb.lvl>12?12:12;__rb.newGame('solo',12);const G=__rb.G,y0=Math.max(...G.bricks.map(k=>k.y));let n=0;
  while(!G.over&&n<60*400){for(const c of G.balls)c.stuck=G.pads[0];__rb.step(1/60);n++}return {creep:!!G.L.creep,over:G.over,why:G.failWhy,secs:Math.round(n/60),y0,card:document.getElementById('msgP').innerText.split('\n')[0]}});
chk('creep loss',cr.creep&&cr.over&&cr.why==='creep'&&cr.secs>40&&/reached your line/.test(cr.card),cr);
// 4. gravity: the black hole bends the core towards it and swallows a falling drop
const gv=await p.evaluate(()=>{__rb.toMenu();__rb.newGame('solo',17);const G=__rb.G,B=G.bodies&&G.bodies[0];if(!B)return {none:1};G.bricks.forEach(k=>{if(k.y>B.y-B.R-30)k.hp=0});
  const b=G.balls[0];b.stuck=null;b.x=B.x+B.R*.45;b.y=B.y+B.R*.3;b.vx=0;b.vy=-320;for(let i=0;i<6;i++)__rb.step(1/60);const vx=b.vx;
  G.drops.push({x:B.x,y:B.y-4,k:'bit',vy:120,dir:1});const n0=G.drops.length;__rb.step(1/60);return {k:B.k,vx,dropGone:G.drops.length<n0}});
chk('black hole pulls',gv.k==='hole'&&gv.vx<-5,gv);chk('black hole swallows drops',gv.dropGone,gv);
const ps=await p.evaluate(()=>{__rb.toMenu();__rb.newGame('solo',13);const G=__rb.G,B=G.bodies&&G.bodies[0];if(!B)return {none:1};const b=G.balls[0];b.stuck=null;b.x=B.x;b.y=B.y+B.R*.4;b.vx=0;b.vy=-300;for(let i=0;i<4;i++)__rb.step(1/60);return {k:B.k,heat:b.heat>0}});
chk('a star heats the core',ps.k==='sun'&&ps.heat,ps);
// the pulsar beam kicks a core that crosses it (the angle turns, the speed stays) and leaves a core off the beam alone
const pu=await p.evaluate(()=>{__rb.toMenu();__rb.newGame('solo',27);const G=__rb.G,B=G.bodies&&G.bodies[0];if(!B)return {none:1};G.bricks.forEach(k=>{if(Math.hypot(k.x+k.w/2-B.x,k.y+k.h/2-B.y)<B.R+40)k.hp=0});
  const shot=off=>{const b=G.balls[0];b.stuck=null;b.pk=0;const a=B.a+off+1.15/60;b.x=B.x+Math.cos(a)*B.R*.5;b.y=B.y+Math.sin(a)*B.R*.5;b.vx=0;b.vy=-300;const s0=Math.hypot(b.vx,b.vy);__rb.step(1/60);
    return {turn:Math.abs(Math.atan2(b.vy,b.vx)-Math.atan2(-300,0)),sp:Math.hypot(b.vx,b.vy)/s0,pk:b.pk>0}};
  const on=shot(0),back=shot(Math.PI),off=shot(Math.PI/2);return {k:B.k,on,back,off}});
chk('pulsar beam kicks the core',pu.k==='pulsar'&&pu.on.pk&&pu.on.turn>.3&&pu.back.pk&&pu.back.turn>.3,pu);chk('pulsar keeps the core speed',pu.on&&pu.on.sp>.9,pu);chk('pulsar ignores a core off the beam',pu.off&&!pu.off.pk&&pu.off.turn<.1,pu);
// 5. energy: spend 4, refund 2 on a loss, regen 1 per 12 min (also offline), the gate when empty
const en=await p.evaluate(()=>{__rb.toMenu();const r=__rb.rb;r.enForce=1;r.en={n:20,t:Date.now()+(r.enSkew||0)};__rb.newGame('solo',8);const a=__rb.en().n;const G=__rb.G;G.lives=1;G.balls.length=0;__rb.step(1/60);const bk=__rb.en().n;
  __rb.toMenu();r.en={n:10,t:Date.now()+(r.enSkew||0)};__rb.skew(36*60e3+1000);const rg=__rb.en().n;r.en={n:2,t:Date.now()+(r.enSkew||0)};__rb.newGame('solo',8);const gated=!__rb.G&&/Out of energy/.test(document.getElementById('msgP').innerText);
  const free=(()=>{r.en.n=0;__rb.newGame('solo',1);return !!__rb.G})();__rb.toMenu();r.en={n:5,t:Date.now()+(r.enSkew||0)-60*60e3};localStorage.setItem('riftdash2',JSON.stringify(Object.assign(JSON.parse(localStorage.getItem('riftdash2')),{rb:r})));return {a,bk,rg,gated,free}});
chk('energy spent',en.a===16,en);chk('energy refund',en.bk===18,en);chk('energy regen',en.rg===13,en);chk('energy gate',en.gated,en);chk('first levels free',en.free,en);
await p.reload();await p.waitForTimeout(800);chk('offline regen',await p.evaluate(()=>__rb.en().n===10),await p.evaluate(()=>__rb.en()));
chk('energy pill',await p.evaluate(()=>/^10\/20$/.test(document.getElementById('enN').textContent)));
// 6. chest: the badge, the reveal, the loot lands
await p.evaluate(()=>{const r=__rb.rb;r.chests={common:0,rare:1,epic:0};__rb.toMenu()});await p.waitForTimeout(200);
chk('chest badge',await p.evaluate(()=>!document.getElementById('chestN').hidden&&document.getElementById('chestN').textContent===String(__rb.LIVE.rewardsBadge())&&__rb.LIVE.rewardsBadge()>=1));
// v5: Rewards opens the rewards hub; its Open button opens the chest
const c0=await p.evaluate(()=>[__rb.rb.bit,__rb.rb.eth]);await p.click('#chestB');await p.waitForTimeout(250);/* v5r12: one button on the drop row: with the free drop ready it reads Claim, so take the drop off first */if(await p.$('#loRew [data-drop]')){await p.evaluate(()=>{const D=__rb.rb.lo.drop;D.n=0;D.t=Date.now();document.querySelector('#loRew [data-loclose]').click()});await p.waitForTimeout(250);await p.click('#chestB');await p.waitForTimeout(250)}await p.click('#loRew [data-open]');await p.waitForTimeout(250);chk('chest layer',await p.evaluate(()=>!document.getElementById('chest').hidden));
await p.click('#chGo');await p.waitForTimeout(1400);const c1=await p.evaluate(()=>({n:document.querySelectorAll('#chGot li').length,bit:__rb.rb.bit,eth:__rb.rb.eth,left:__rb.rb.chests.rare,open:document.getElementById('chest').classList.contains('open')}));
chk('chest opened',c1.n>=3&&c1.bit>=c0[0]+200&&c1.eth===0&&c1.left===0&&c1.open,c1);await p.screenshot({path:'/tmp/rb/r36_chest_t.png'});
await p.click('#chX');await p.waitForTimeout(200);chk('chest closes to the hub',await p.evaluate(()=>!document.getElementById('loRew').hidden&&!document.querySelector('#loRew [data-open]')));
await p.click('#loRew [data-loclose]');await p.waitForTimeout(200);chk('hub closes to menu',await p.evaluate(()=>!document.getElementById('menu').hidden));
// 7. build a module: costs paid, a timer, the drone finishes it
const bd=await p.evaluate(()=>{const r=__rb.rb;r.xp=5000;r.bit=2000;r.eth=20;Object.assign(r.mat,{stone:150,metal:150,ice:150,plat:5,oliv:5});__rb.openBase('foundry');const cr0=r.bit;const okk=__rb.base.upgrade('foundry');const bld=r.base.bld&&Object.assign({},r.base.bld);
  const busy=__rb.base.upgrade('defence');__rb.base.finish();return {okk,bld,paid:cr0-r.bit,lv:r.base.mod.foundry,busy,free:!r.base.bld}});
chk('module build',bd.okk&&bd.bld&&bd.bld.end>bd.bld.at&&bd.paid>0&&bd.lv===1&&bd.free,bd);chk('one drone',!bd.busy,bd);
// 8. player level-up refills energy and gives a chest
const lu=await p.evaluate(()=>{const r=__rb.rb;r.xp=0;r.en.n=3;r.chests={common:0,rare:0,epic:0};__rb.xpGain(70,'test');return {lv:__rb.plvl(),en:__rb.en().n,ch:r.chests.common}});
chk('level up',lu.lv===2&&lu.en>=23&&lu.ch===1,lu);
// 9. tabs locked by player level on a fresh save; the shell fits the phone
const p2=await ctx.newPage();await prep(p2,errs);await p2.goto('http://127.0.0.1:8766/?flat#test');await p2.evaluate(()=>{localStorage.removeItem('riftdash2')});await p2.reload();await p2.waitForTimeout(700);
// v5: no locked icons; a feature's tab is simply not there until it opens (and the bar hides while Play is the only tab)
const lk=await p2.evaluate(()=>({forge:document.getElementById('upB').hidden,base:document.getElementById('baseB').hidden,locks:document.querySelectorAll('#tabbar .lock,#menu .lkd').length,cost:document.getElementById('playS').textContent}));
chk('tabs not there yet',lk.forge&&lk.base&&!lk.locks,lk);chk('first level free',/Free/.test(lk.cost),lk);
const fit=await p2.evaluate(()=>{const o=[];for(const e of document.querySelectorAll('#menu button,#tabbar button')){const r=e.getBoundingClientRect();if(r.width&&(r.right>innerWidth+1||r.left<-1||r.height<44&&r.width<44))o.push(e.id||e.className)}return o});
chk('shell fits iPhone 13',!fit.length,fit);
chk('no page errors',!errs.length,errs);
console.log(ok.length+' ok');if(bad.length)console.log('FAILED',JSON.stringify(bad,null,1));await b.close();console.log(JSON.stringify(bad))})();
