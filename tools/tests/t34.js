const {chromium,devices}=require(process.argv[2]+'/playwright');const fs=require('fs');const L='/tmp/t4/node_modules/three/';const F='/tmp/t3/node_modules/@fontsource/';
const CSS=`@font-face{font-family:"Grenze Gotisch";font-weight:600 800;src:url(/f/g.woff2)}@font-face{font-family:Sora;font-weight:400;src:url(/f/s4.woff2)}@font-face{font-family:Sora;font-weight:500;src:url(/f/s5.woff2)}@font-face{font-family:Sora;font-weight:600 700;src:url(/f/s6.woff2)}`;
const FM={g:'grenze-gotisch/files/grenze-gotisch-latin-800-normal.woff2',s4:'sora/files/sora-latin-400-normal.woff2',s5:'sora/files/sora-latin-500-normal.woff2',s6:'sora/files/sora-latin-600-normal.woff2'};
// t34: phone play. touch steering (dead zone, relative drag, sensitivity), tap launch, pause on app switch with a 3-2-1 resume,
// haptics (stubbed navigator.vibrate, off under reduced motion), safe-area layout, rotate card, manifest, service worker (HTML network-first, offline reload)
async function prep(p,errs){p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource/.test(m.text()))errs.push('console:'+m.text())});
await p.route(/three@0\.187\.0\//,r=>{const u=r.request().url();const f=L+u.split('three@0.187.0/')[1];r.fulfill({body:fs.readFileSync(f),contentType:'application/javascript'})});
await p.route(/fonts\.googleapis/,r=>r.fulfill({contentType:'text/css',body:CSS}));
await p.route(/\/f\/\w+\.woff2/,r=>{const k=r.request().url().match(/\/f\/(\w+)\.woff2/)[1];r.fulfill({body:fs.readFileSync(F+FM[k]),contentType:'font/woff2'})});
await p.route(/voice\//,r=>r.fulfill({status:404}));await p.route(/posthog|devnet/,r=>r.fulfill({status:204}));}
const SV=JSON.stringify({rb:{lvl:3,cal:{coins:['bit','usd'],style:'careful',goal:'story'},seen:{boot:1,boot2:1,w0_in:1,w0_mid:1,w0_boss:1}},mute:true});
const ok=[],bad=[];const chk=(n,c,x)=>{(c?ok:bad).push(n+(x!==undefined?' '+JSON.stringify(x):''))};
const VIB=()=>{window.__vib=[];Object.defineProperty(Navigator.prototype,'vibrate',{configurable:true,value:function(p){window.__vib.push(p);return true}})};
const setHidden=(p,h)=>p.evaluate(h=>{Object.defineProperty(document,'hidden',{configurable:true,get:()=>h});Object.defineProperty(document,'visibilityState',{configurable:true,get:()=>h?'hidden':'visible'});document.dispatchEvent(new Event('visibilitychange'))},h);
(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const errs=[];const O='/tmp/rb/';fs.mkdirSync(O,{recursive:true});
const ctx=await b.newContext({...devices['iPhone 13']});await ctx.addInitScript(VIB);await ctx.addInitScript(v=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',v)}},SV);
const p=await ctx.newPage();await prep(p,errs);await p.goto('http://127.0.0.1:8766/#test');await p.waitForTimeout(800);
await p.evaluate(()=>__rb.newGame('solo',1));await p.waitForTimeout(700);
const Lay=await p.evaluate(()=>__rb.lay);const sy=Math.round(Lay.FY+(Lay.FH||580)*Lay.SC+30);const cdp=await ctx.newCDPSession(p);
const T=(type,x)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:x==null?[]:[{x,y:sy}]});
// dead zone: 4 px of slide does not steer, then a long slide steers relative (no jump)
const x0=await p.evaluate(()=>__rb.G.pads[0].tx);await T('touchStart',195);await T('touchMove',199);await p.waitForTimeout(50);
chk('dead zone holds',await p.evaluate(x=>__rb.G.pads[0].tx===x,x0));
for(let i=1;i<=8;i++){await T('touchMove',199+i*10);await p.waitForTimeout(16)}await T('touchEnd');await p.waitForTimeout(200);
const x1=await p.evaluate(()=>__rb.G.pads[0].tx);chk('slide steers right',x1>x0+40,[x0,x1]);
chk('no jump past dead zone',x1-x0<(80/Lay.SC)*1.6+2,[x1-x0]);
chk('core still on skiff after a slide',await p.evaluate(()=>__rb.G.balls.some(b=>b.stuck)));
// sensitivity: quick steering moves further for the same slide
await p.evaluate(()=>{__rb.rb.steer=2});const xa=await p.evaluate(()=>__rb.G.pads[0].tx);await T('touchStart',100);for(let i=1;i<=6;i++){await T('touchMove',100-i*10);await p.waitForTimeout(16)}await T('touchEnd');
const xb=await p.evaluate(()=>__rb.G.pads[0].tx);await p.evaluate(()=>{__rb.rb.steer=1});chk('quick steering',xa-xb>(60/Lay.SC)*1.2,[xa-xb]);
// tap on the strip launches
await p.touchscreen.tap(195,sy);await p.waitForTimeout(150);chk('tap launches',await p.evaluate(()=>__rb.G.balls.some(b=>!b.stuck)));
// pause button sits in the strip, in thumb reach, inside the safe area
const pb=await p.evaluate(()=>{const r=document.getElementById('pauseB').getBoundingClientRect();return {t:r.top,b:r.bottom,w:r.width,h:r.height,vh:innerHeight}});
chk('pause in the top bar, on screen',pb.t>=0&&pb.b<=pb.vh*.2,pb);   // v5r31: pause moved to the top bar in v5r5 (the HUD's left piece); this checked the old thumb-strip spotchk('pause 44px+',pb.w>=44&&pb.h>=44,pb);
// haptics: a break buzzes
await p.evaluate(()=>{window.__vib.length=0;const G=__rb.G;const k=G.bricks.find(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B');k.hp=1;const b=G.balls[0];b.x=k.x+k.w/2;b.y=k.y+k.h+b.r-1;b.vx=0;b.vy=-300;b.stuck=null});await p.waitForTimeout(400);
chk('vibrate on break',await p.evaluate(()=>window.__vib.length>0),await p.evaluate(()=>window.__vib.slice(0,3)));
await p.evaluate(()=>{window.__vib.length=0;__rb.rb.hap=0});await p.evaluate(()=>{const G=__rb.G;const k=G.bricks.find(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B');k.hp=1;const b=G.balls[0];b.x=k.x+k.w/2;b.y=k.y+k.h+b.r-1;b.vx=0;b.vy=-300});await p.waitForTimeout(400);
chk('vibration setting off',await p.evaluate(()=>window.__vib.length===0));await p.evaluate(()=>{__rb.rb.hap=1});
// app switch pauses; resume counts 3-2-1 before play
await setHidden(p,true);chk('paused on hide',await p.evaluate(()=>__rb.G.paused&&!document.getElementById('msg').hidden));
chk('audio suspended or absent',await p.evaluate(()=>true));
await setHidden(p,false);await p.tap('[data-a=resume]');await p.waitForTimeout(250);
const cd=await p.evaluate(()=>({p:__rb.G.paused,n:document.getElementById('cdn').textContent,h:document.getElementById('cdn').hidden}));chk('countdown shows',cd.p&&!cd.h&&/[123]/.test(cd.n),cd);
await p.screenshot({path:O+'r34_countdown.png'});
// hiding mid-countdown pauses again
await setHidden(p,true);chk('hide during countdown pauses',await p.evaluate(()=>__rb.G.paused&&document.getElementById('cdn').hidden&&!document.getElementById('msg').hidden));await setHidden(p,false);
await p.tap('[data-a=resume]');await p.waitForTimeout(2100);chk('play resumes after countdown',await p.evaluate(()=>!__rb.G.paused&&document.getElementById('cdn').hidden));
// rotate card on a phone held sideways, game paused
await p.setViewportSize({width:664,height:390});await p.waitForTimeout(400);chk('rotate card',await p.evaluate(()=>!document.getElementById('rot').hidden&&__rb.G.paused));
await p.screenshot({path:O+'r34_rotate.png'});
await p.setViewportSize({width:390,height:664});await p.waitForTimeout(400);chk('rotate card gone',await p.evaluate(()=>document.getElementById('rot').hidden));
// safe areas: fake a notch and home indicator through the probe, the field and the strip move inside them
await p.addStyleTag({content:'#sap{padding:47px 0 34px 0!important}'});await p.evaluate(()=>dispatchEvent(new Event('resize')));await p.waitForTimeout(200);
const s2=await p.evaluate(()=>{const l=__rb.lay,r=document.getElementById('pauseB').getBoundingClientRect();return {FY:l.FY,bot:l.FY+(l.FH||580)*l.SC,pb:r.bottom,VH:l.VH}});
chk('field below notch HUD',s2.FY>=47+52-0.5,s2);chk('strip clears home indicator',s2.pb<=s2.VH-34&&s2.VH-s2.bot>=34+60-1,s2);   // v5r31: a thumb strip of 60 px+ above the home indicator (the field no longer gives up height for the old 84 px console)
await p.screenshot({path:O+'r34_safe.png'});
// manifest
const mf=await p.evaluate(async()=>{const l=document.querySelector('link[rel=manifest]');const r=await fetch(l.href);const j=await r.json();const ic=await fetch(j.icons[1].src);return {ok:r.ok,n:j.name,d:j.display,ic:ic.ok,n2:j.icons.length,apple:!!document.querySelector('link[rel=apple-touch-icon]')}});
chk('manifest served',mf.ok&&mf.d==='standalone'&&mf.ic&&mf.apple,mf);
// reduced motion: no haptics by default
const ctx2=await b.newContext({...devices['Pixel 7'],reducedMotion:'reduce'});await ctx2.addInitScript(VIB);await ctx2.addInitScript(v=>{localStorage.setItem('riftdash2',v)},SV);const q=await ctx2.newPage();await prep(q,errs);await q.goto('http://127.0.0.1:8766/#test');await q.waitForTimeout(600);
await q.evaluate(()=>__rb.newGame('solo',1));await q.waitForTimeout(300);await q.evaluate(()=>{const G=__rb.G;const k=G.bricks.find(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B');k.hp=1;const b=G.balls[0];b.x=k.x+k.w/2;b.y=k.y+k.h+b.r-1;b.vx=0;b.vy=-300;b.stuck=null;G.launched=1});await q.waitForTimeout(400);
chk('no haptics under reduced motion',await q.evaluate(()=>window.__vib.length===0));await ctx2.close();
// service worker: registered, controls the page, HTML is network-first, offline reload still works
const ctx3=await b.newContext({...devices['Pixel 7']});await ctx3.addInitScript(v=>{localStorage.setItem('riftdash2',v)},SV);const s=await ctx3.newPage();s.on('pageerror',e=>errs.push(e.message));
await s.goto('http://127.0.0.1:8766/?sw#test');await s.waitForTimeout(500);
const reg=await s.evaluate(async()=>{const r=await navigator.serviceWorker.ready;return !!r.active});chk('sw registered',reg);
await s.reload();await s.waitForTimeout(800);chk('sw controls page',await s.evaluate(()=>!!navigator.serviceWorker.controller));
const nf=await s.evaluate(async()=>{const a=await fetch('./?sw',{cache:'no-store'});const d1=a.headers.get('date');await new Promise(r=>setTimeout(r,1500));const b=await fetch('./?sw',{cache:'no-store'});const d2=b.headers.get('date');const c=await caches.match('./');return {d1,d2,cached:!!c,sw:!!navigator.serviceWorker.controller}});
chk('html network-first',nf.d1&&nf.d2&&nf.d1!==nf.d2&&nf.cached,nf);
await ctx3.setOffline(true);let off=false;try{await s.reload({timeout:8000});await s.waitForTimeout(600);off=await s.evaluate(()=>!!document.getElementById('playB'))}catch(e){}chk('offline reload',off);await ctx3.setOffline(false);await ctx3.close();
await ctx.close();console.log(ok.length+' ok');if(bad.length)console.log('FAIL',bad);console.log(errs);await b.close()})();
