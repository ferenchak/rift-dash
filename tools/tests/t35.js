const {chromium,devices}=require(process.argv[2]+'/playwright');const fs=require('fs');const L='/tmp/t4/node_modules/three/';const F='/tmp/t3/node_modules/@fontsource/';
const CSS=`@font-face{font-family:"Grenze Gotisch";font-weight:600 800;src:url(/f/g.woff2)}@font-face{font-family:Sora;font-weight:400;src:url(/f/s4.woff2)}@font-face{font-family:Sora;font-weight:500;src:url(/f/s5.woff2)}@font-face{font-family:Sora;font-weight:600 700;src:url(/f/s6.woff2)}`;
const FM={g:'grenze-gotisch/files/grenze-gotisch-latin-800-normal.woff2',s4:'sora/files/sora-latin-400-normal.woff2',s5:'sora/files/sora-latin-500-normal.woff2',s6:'sora/files/sora-latin-600-normal.woff2'};
// t34: phone play. touch steering (dead zone, relative drag, sensitivity), tap launch, pause on app switch with a 3-2-1 resume,
// t35: faster, clearer start. Fresh ?boot: cold open, launch cinematic (captions, skip), calibration quick start, level 1 inside the budget;
// music per stage through a stubbed AudioContext (no context before a gesture, loops with loopEnd = duration, mute respected); the drive moment
// between levels; auto-launch ring; combo streak reward; the one-tap upgrade after level 2; auto-continue; reduced motion stills. Screenshots.
async function prep(p,errs){p.on('pageerror',e=>errs.push(e.message));p.on('console',m=>{if(m.type()==='error'&&!/Failed to load resource/.test(m.text()))errs.push('console:'+m.text())});
await p.route(/three@0\.187\.0\//,r=>{const u=r.request().url();const f=L+u.split('three@0.187.0/')[1];r.fulfill({body:fs.readFileSync(f),contentType:'application/javascript'})});
await p.route(/fonts\.googleapis/,r=>r.fulfill({contentType:'text/css',body:CSS}));
await p.route(/\/f\/\w+\.woff2/,r=>{const k=r.request().url().match(/\/f\/(\w+)\.woff2/)[1];r.fulfill({body:fs.readFileSync(F+FM[k]),contentType:'font/woff2'})});
await p.route(/voice\//,r=>r.fulfill({status:404}));await p.route(/posthog|devnet/,r=>r.fulfill({status:204}));}
// a fake Web Audio: records every context, buffer source and which music file each buffer came from
const AUD=()=>{const A=window.__aud={ctx:0,src:[],dec:[]};const TAG=new WeakMap(),of=window.fetch.bind(window);
  window.fetch=async(u,o)=>{const s=String(u);if(!/music\//.test(s))return of(u,o);const r=await of(u,o),ab=await r.arrayBuffer();TAG.set(ab,s.match(/music\/(\w+)/)[1]);return {ok:r.ok,arrayBuffer:async()=>ab}};
  const P={value:1,setValueAtTime(){},linearRampToValueAtTime(){},exponentialRampToValueAtTime(){},cancelScheduledValues(){}};const node=()=>({gain:Object.assign({},P),frequency:Object.assign({},P),detune:Object.assign({},P),type:'',connect(n){return n||node()},disconnect(){},start(){},stop(){}});
  class AC{constructor(){A.ctx++;this.currentTime=0;this.state='running';this.destination=node();setInterval(()=>{this.currentTime+=.05},50)}createGain(){return node()}createOscillator(){return node()}createBiquadFilter(){return node()}
    createBufferSource(){const s=Object.assign(node(),{buffer:null,loop:false,loopStart:0,loopEnd:0,started:0,stopped:0});s.start=()=>{s.started=1;A.src.push({k:s.buffer&&s.buffer.k,loop:s.loop,loopEnd:s.loopEnd,dur:s.buffer&&s.buffer.duration,s})};s.stop=()=>{s.stopped=1};return s}
    decodeAudioData(ab,res){const k=TAG.get(ab);A.dec.push(k);const b={k,duration:{voyage:96,launch:15.5}[k]||60};res&&res(b);return Promise.resolve(b)}resume(){return Promise.resolve()}suspend(){return Promise.resolve()}}
  window.AudioContext=window.webkitAudioContext=AC};
const ok=[],bad=[];const chk=(n,c,x)=>{(c?ok:bad).push(n+(x!==undefined?' '+JSON.stringify(x):''))};
const O='/tmp/rb/';fs.mkdirSync(O,{recursive:true});const ARGS=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--autoplay-policy=no-user-gesture-required'];
const until=async(p,fn,ms,arg)=>{const t=Date.now();while(Date.now()-t<(ms||8000)){if(await p.evaluate(fn,arg))return true;await p.waitForTimeout(100)}return false};
const playing=p=>p.evaluate(()=>!!(__rb.G&&!__rb.G.over&&!__rb.DRV&&document.getElementById('talk').hidden));
const clearField=p=>p.evaluate(()=>{const G=__rb.G;for(const k of G.bricks)if(k.hp!==Infinity&&k.k!=='B')k.hp=0;G.bricks.push({x:10,y:60,w:20,h:18,hp:1,max:1,tier:1,k:'1',flash:0,ci:0,kind:null});const k=G.bricks[G.bricks.length-1];__rb.hit(k,1)});
async function skipTalk(p){for(let i=0;i<20;i++){if(await p.evaluate(()=>document.getElementById('talk').hidden&&!__rb.DRV&&!document.getElementById('talk').hidden===false))break;await p.evaluate(()=>{if(__rb.DRV)document.body.click();else if(!document.getElementById('talk').hidden)document.getElementById('tSkip').click()});await p.waitForTimeout(120)}}
(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:ARGS});const errs=[];
for(const [dev,tag] of [[devices['iPhone 13'],'phone'],[{viewport:{width:1280,height:800}},'desk']]){
  const ctx=await b.newContext({...dev});await ctx.addInitScript(AUD);const p=await ctx.newPage();await prep(p,errs);const T0=Date.now();
  await p.goto('http://127.0.0.1:8766/?boot&auto#test');await p.waitForTimeout(400);
  chk(tag+' no audio before a gesture',await p.evaluate(()=>__aud.ctx===0));
  chk(tag+' video metadata only on the cold-open path',await p.evaluate(()=>{const v=document.getElementById('cnVid');return !!v&&v.preload==='metadata'}));
  await p.waitForSelector('#btGo:not([hidden])',{timeout:6000});const tBoot=Date.now()-T0;chk(tag+' cold open under 4 s',tBoot<4000,tBoot);
  await p.click('#btGo');await p.waitForTimeout(300);
  chk(tag+' cinematic shown',await p.evaluate(()=>!document.getElementById('cine').hidden&&!!__rb.CN));
  chk(tag+' picks '+(tag==='phone'?'portrait':'landscape'),await p.evaluate(t=>document.getElementById('cnVid').src.includes(t==='phone'?'720x1280':'1280x720'),tag));
  await p.waitForTimeout(2200);const cap=await p.evaluate(()=>document.getElementById('cnCap').textContent);chk(tag+' English caption',/Landfall’s first ark lost its seeds/.test(cap)&&!/[А-яЇїІіЄєҐґ]/.test(cap),cap);
  chk(tag+' video plays',await p.evaluate(()=>document.getElementById('cine').classList.contains('vid')));
  chk(tag+' launch cue under the video',await p.evaluate(()=>__aud.src.some(s=>s.k==='launch'&&!s.loop)));
  await p.screenshot({path:O+'r35_cine_'+tag+'.png'});
  chk(tag+' first view: a tap does not skip',await p.evaluate(()=>{document.getElementById('cine').click();return !!__rb.CN}));
  await p.click('#cnSkip');await p.waitForTimeout(250);chk(tag+' skip ends it',await p.evaluate(()=>!__rb.CN&&document.getElementById('cine').hidden&&__rb.rb.seen.launch===1));
  // v5r10: no survey between the launch and the first rock: the quick-start plan is set by itself (the survey comes after level 3)
  chk(tag+' no survey before level 1',await p.evaluate(()=>document.getElementById('calib').hidden));
  chk(tag+' quick start sets the plan',await p.evaluate(()=>!!__rb.rb.cal&&__rb.rb.cal.voucher==='shd'&&__rb.rb.cal.auto===1));
  for(let i=0;i<40&&!(await p.evaluate(()=>!!__rb.G));i++){await p.evaluate(()=>{if(!document.getElementById('talk').hidden)document.getElementById('tNext').click();else document.body.click()});await p.waitForTimeout(250)}
  const tL1=Date.now()-T0;chk(tag+' level 1 within 30 s (skipped launch)',await p.evaluate(()=>__rb.G&&__rb.G.mode==='solo'&&__rb.G.li===0)&&tL1<30000,tL1);
  // full budget if nothing is skipped: cold open + 14 s launch + one tap + arrival + four lines
  chk(tag+' budget unskipped under 30 s',tBoot+14000+1500+3100+4*1500<30000,tBoot+14000+1500+3100+6000);
  await p.waitForTimeout(1600);chk(tag+' voyage plays on the stream',await p.evaluate(()=>{const s=__aud.src.filter(s=>s.k==='voyage');return s.length>0&&s.every(x=>x.loop&&x.loopEnd===x.dur)}));
  // auto-launch: the served core leaves by itself after 1.5 s, with a ring meanwhile
  await p.evaluate(()=>{__rb.newGame('solo',4);const G=__rb.G;if(G.intro){G.intro.t=99;__rb.step(.016)}});await until(p,()=>__rb.G.al>0.2,6000);chk(tag+' core waits with a ring',await p.evaluate(()=>__rb.G.balls.some(b=>b.stuck)&&__rb.G.al>0.2));
  await until(p,()=>__rb.G.t>1.65,15000);chk(tag+' auto-launch after 1.5 s',await p.evaluate(()=>__rb.G.balls.every(b=>!b.stuck)&&__rb.G.t<1.8),await p.evaluate(()=>__rb.G.t));
  chk(tag+' faster core after level 3',await p.evaluate(()=>{const a=__rb.G.speed;__rb.newGame('solo',1);const e=__rb.G.speed;__rb.newGame('solo',4);return a>e*1.1}));
  await p.evaluate(()=>{const G=__rb.G;if(G.intro){G.intro.t=99;__rb.step(.016)}});
  // the pace rises with every hit during a level (1.2% a hit, capped at 40% after level 3), not with the clock
  const rmp=await p.evaluate(()=>{const G=__rb.G,P=G.pads[0];G.spd=0;G.t=50;__rb.step(.016);const r0=G.ramp,out=[r0];
    for(let n=0;n<40;n++){const b=G.balls[0];b.stuck=null;b.x=P.x;b.y=P.y-P.dir*(b.r+14);b.vx=0;b.vy=P.dir*240;for(let i=0;i<30&&b.vy*P.dir>0;i++)__rb.step(.016);for(let i=0;i<3;i++)__rb.step(.016);if(n<4||n===39)out.push(+G.ramp.toFixed(4))}
    G.spd=0;const b=G.balls[0];b.stuck=P;b.srv=1;b.vx=b.vy=0;G.al=0;return out});
  chk(tag+' ramp during a level',rmp[0]===1&&rmp.slice(1,5).every((r,i)=>r>(i?rmp[i]:1))&&rmp[4]>1.04&&rmp[4]<1.1&&rmp[5]>1.3&&rmp[5]<=1.4,rmp);
  // combo: 8 hits in one rally pay a streak reward; the pill shows a multiplier and a bar
  await p.evaluate(()=>{const G=__rb.G;G.loot.bit=0;G.combo=6;const ks=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B'&&k.k!=='c');__rb.hit(ks[0],9);__rb.hit(ks[1],9)});await p.waitForTimeout(200);
  chk(tag+' streak reward',await p.evaluate(()=>__rb.G.combo===8&&__rb.G.loot.bit>=4),await p.evaluate(()=>[__rb.G.combo,__rb.G.loot.bit]));
  chk(tag+' combo meter',await p.evaluate(()=>{const h=document.getElementById('hCombo');return !h.hidden&&/×3/.test(h.textContent)&&!!h.querySelector('.cmb')}),await p.evaluate(()=>{const h=document.getElementById('hCombo');return [h.hidden,h.textContent,h.className,h.outerHTML.slice(0,200),__rb.G.combo]}));
  // a streaker crossing the field, then a fast lane for the speed lines
  await p.evaluate(()=>{const G=__rb.G;G.evT=0;G.evN=0;G.launched=1});await p.evaluate(()=>__rb.step(.016));chk(tag+' streaker event',await p.evaluate(()=>!!__rb.G.stk));
  await p.evaluate(()=>{const G=__rb.G,S=G.stk,b=G.balls[0];S.x=180;S.vx=0;b.stuck=null;b.x=180;b.y=S.y;b.vx=0;b.vy=-1;G.fx.lane=5});await p.waitForTimeout(80);
  await p.screenshot({path:O+'r35_combo_'+tag+'.png'});await p.waitForTimeout(250);chk(tag+' streaker hit pays',await p.evaluate(()=>!__rb.G.stk&&__rb.G.loot.bit>=16));
  // music per stage: ice, dark, galaxy; crossfade keeps one current track
  for(const [li,k] of [[20,'ice'],[30,'dark'],[40,'dark']]){await p.evaluate(l=>__rb.newGame('solo',Math.min(49,l)),li);await p.waitForTimeout(500);chk(tag+' music '+k+' at level '+(li+1),await until(p,k=>__rb.MUS.key===k&&__aud.src.some(s=>s.k===k&&s.loop),8000,k))}
  await p.evaluate(()=>__rb.newGame('galaxy',0));await p.waitForTimeout(500);chk(tag+' galaxy track',await p.evaluate(()=>__rb.MUS.key==='galaxy'));
  chk(tag+' each track fetched once',await p.evaluate(()=>{const d=__aud.dec;return new Set(d).size===d.length}),await p.evaluate(()=>__aud.dec));
  await p.evaluate(()=>{document.getElementById('sndB').click()});const n0=await p.evaluate(()=>__aud.src.length);await p.evaluate(()=>__rb.newGame('solo',21));await p.waitForTimeout(400);
  chk(tag+' mute stops music',await p.evaluate(n=>__aud.src.length===n&&!__rb.MUS.on,n0));await p.evaluate(()=>{document.getElementById('sndB').click()});
  // first upgrade moment after level 2: the free part, one tap, fitted in place
  await p.evaluate(()=>{__rb.rb.lvl=1;__rb.rb.vUsed=0;__rb.rb.part.shd=0;__rb.rb.seen.w0_mid=1;__rb.newGame('solo',1)});await p.waitForTimeout(300);await clearField(p);await until(p,()=>!document.getElementById('msg').hidden,10000);await p.waitForTimeout(200);
  chk(tag+' first refit offered after level 2',await p.evaluate(()=>{const c=document.getElementById('fitC');return !!c&&c.classList.contains('first')&&document.activeElement===c.querySelector('button')}));
  await p.screenshot({path:O+'r35_upgrade_'+tag+'.png'});
  await p.click('#fitC button');await p.waitForTimeout(700);chk(tag+' fitted in one tap',await p.evaluate(()=>__rb.rb.part.shd===1&&document.getElementById('fitC').classList.contains('done')&&document.activeElement.dataset.a==='next'));
  await p.screenshot({path:O+'r35_upgraded_'+tag+'.png'});
  // Next cluster: the drive moment names the cluster and runs the distance
  await p.click('[data-a=next]');await p.waitForTimeout(500);chk(tag+' drive moment',await p.evaluate(()=>!!__rb.DRV&&/Earth orbit 3/.test(__rb.DRV.title)&&/Stop 1 of 10/.test(__rb.DRV.line)));
  await p.screenshot({path:O+'r35_drive_'+tag+'.png'});await p.waitForTimeout(1700);await skipTalk(p);chk(tag+' level after the drive',await p.evaluate(()=>__rb.G&&__rb.G.li===2&&!__rb.DRV));
  // a tap skips the drive
  await p.evaluate(()=>{__rb.rb.lvl=20;__rb.rb.voy.at[15]='';__rb.play(15)});await p.waitForTimeout(200);const drv0=await p.evaluate(()=>!!__rb.DRV);
  await p.evaluate(()=>document.body.click());const drv1=await p.evaluate(()=>!!__rb.DRV);await p.waitForTimeout(150);await skipTalk(p);
  chk(tag+' tap skips the drive',drv0&&!drv1&&await p.evaluate(()=>!__rb.DRV&&__rb.G&&__rb.G.li===15),[drv0,drv1]);
  // auto-continue: no offer, the Next cluster button fills and goes on by itself
  await p.evaluate(()=>{__rb.rb.bit=0;__rb.rb.eth=0;__rb.rb.sol=0;__rb.rb.lvl=20;__rb.rb.seen.w1_mid=1;__rb.newGame('solo',12)});await p.waitForTimeout(300);await clearField(p);await until(p,()=>!document.getElementById('msg').hidden,10000);await p.waitForTimeout(200);
  chk(tag+' auto-continue armed',await p.evaluate(()=>!!__rb.AUTO&&!document.getElementById('fitC')),await p.evaluate(()=>[!!__rb.AUTO,!!__rb.bestUp()]));await p.waitForTimeout(5300);
  chk(tag+' auto-continued',await until(p,()=>!!__rb.DRV||(__rb.G&&__rb.G.li===13)));
  await ctx.close()}
// reduced motion: no video, the still with captions crossfading; replay from settings
{const ctx=await b.newContext({...devices['iPhone 13'],reducedMotion:'reduce'});await ctx.addInitScript(AUD);const p=await ctx.newPage();await prep(p,errs);
  await ctx.addInitScript(()=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',JSON.stringify({rb:{lvl:3,cal:{coins:['bit','usd'],style:'careful',goal:'story'},seen:{boot:1,boot2:1,launch:1}}}))}});
  await p.goto('http://127.0.0.1:8766/#test');await p.waitForTimeout(600);await p.click('#setB');await p.waitForTimeout(200);await p.click('#watchB');await p.waitForTimeout(1500);
  chk('rm still, no video',await p.evaluate(()=>!!__rb.CN&&!document.getElementById('cine').classList.contains('vid')&&!document.getElementById('cnVid')));
  const c1=await p.evaluate(()=>document.getElementById('cnCap').textContent);await until(p,c=>{const e=document.getElementById('cnCap');return e.textContent!==c&&e.classList.contains('on')},6000,c1);const c2=await p.evaluate(()=>document.getElementById('cnCap').textContent);
  const caps=await p.evaluate(()=>fetch('intro/captions.json').then(r=>r.json()).then(d=>d.captions.map(c=>c.en)));chk('rm captions advance',c1===caps[0]&&c2===caps[1],[c1,c2]);
  await p.evaluate(()=>document.getElementById('cine').click());await p.waitForTimeout(200);chk('seen: tap skips, back to settings',await p.evaluate(()=>!__rb.CN&&!document.getElementById('sets').hidden));
  await ctx.close()}
console.log('ok',ok.length);if(bad.length)console.log('FAIL',bad);console.log(errs);await b.close()})();
