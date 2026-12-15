const W=ms=>new Promise(r=>setTimeout(r,ms));
const skipIntro=async p=>{await p.evaluate(()=>{const G=__rb.G;if(G&&G.intro)G.intro.t=G.intro.d});};
const cine=async(p,k,t,li)=>{await p.evaluate(([k,li])=>{__rb.endClip();if(k==='launch'&&__rb.rb.seen)__rb.rb.seen.clip1=0;__rb.playClip(k,()=>{},li==null?undefined:li)},[k,li]);   // v5r18: li = the level just cleared (the return shows its planet)   // v5r9: launch frames show the first launch (from Earth orbit)
await p.waitForFunction(()=>document.getElementById('clipL').classList.contains('run')||document.getElementById('clipL').classList.contains('poster'),null,{timeout:30000});
 await p.evaluate(t=>{const C=__rb.CLIP;if(C){clearTimeout(C.to);if(C.c)C.c.seek(t)}},t);await W(t>1.8?3200:1500)};
// v5r27: story frames show the whole line (the box is sized to it; a half-typed line under slow swiftshader read as an empty band)
const full=async p=>{await p.evaluate(()=>{if(!document.querySelector('.tbox').classList.contains('done'))__rb.nextLine()});await W(300)};
module.exports={
 play12:async p=>{await p.evaluate(()=>{__rb.endClip();__rb.toMenu();__rb.newGame('solo',12)});await W(2500);await skipIntro(p);await W(1500)},
 home:async p=>{await p.evaluate(()=>__rb.toMenu());await W(900)},
 launch:async p=>{await cine(p,'launch',1.7)},
 launch_a:async p=>{await cine(p,'launch',.6)},
 launch_c:async p=>{await cine(p,'launch',2.65)},
 play:async p=>{await p.evaluate(()=>{__rb.endClip();__rb.endTalk();__rb.toMenu();__rb.newGame('solo',23)});await W(1800);await skipIntro(p);await p.evaluate(()=>{const G=__rb.G;for(const b of G.balls){if(b.stuck){b.stuck=null;b.vx=120;b.vy=-300}}});await W(1500)},
 victory:async p=>{await p.evaluate(()=>{__rb.endTalk();__rb.toMenu();__rb.newGame('solo',23)});await W(900);await skipIntro(p);await p.evaluate(()=>{for(const k of __rb.G.bricks)if(k.hp!==Infinity&&k.k!=='B'&&k.hp>0)__rb.hit(k,9);__rb.G.lost=1;   // v5r31: the rocks are really broken (scored by the game), so the card shows the run's own score, not a made-up 12,840   // v5r12: one core lost, so the card shows the missed star as an outline
 __rb.G.loot.bit=86;__rb.G.loot.eth=1;__rb.step(.016)});await p.waitForFunction(()=>document.querySelector('.vcard.open'),null,{timeout:9000}).catch(()=>{});await p.keyboard.press('Shift');await W(2700)},   // v5r19: (a key press keeps the card: the auto-continue stops) from the moment the crate opens, long enough for the haul and the balance chip to finish counting
 ret:async p=>{await p.evaluate(()=>{document.getElementById('msg').hidden=true});await cine(p,'return',1.5,14)},   // v5r18: Mars 5 cleared
 ret_a:async p=>{await p.evaluate(()=>{document.getElementById('msg').hidden=true});await cine(p,'return',.4,9)},   // v5r18: Moon 5 cleared
 ret_c:async p=>{await p.evaluate(()=>{document.getElementById('msg').hidden=true});await cine(p,'return',2.75,19)},   // v5r18: Belt 5 cleared
 story:async p=>{await p.evaluate(()=>{__rb.endClip();__rb.rb.lvl=40;__rb.toMenu();__rb.show(null);__rb.talk('w2_out',()=>{},1)});await W(1500);await full(p)},
 story_hold:async p=>{await p.evaluate(()=>{__rb.endClip();__rb.endTalk();__rb.rb.lvl=12;__rb.toMenu();__rb.show(null);__rb.talk('w1_out',()=>{},1)});await W(1500);await full(p)},
 choice:async p=>{await p.evaluate(()=>{__rb.endTalk();__rb.rb.lvl=23;__rb.toMenu();__rb.rb.voy.at={};__rb.voyEvent(22,()=>{})});await W(1200)},
 tasks:async p=>{await p.evaluate(()=>{document.getElementById('voy').hidden=true;__rb.endTalk();__rb.toMenu();__rb.chestAdd('rare','shot',1);__rb.chestAdd('common','shot',1);__rb.chestAdd('epic','shot',1);__rb.LIVE.rewards()});await W(900)},
 shop:async p=>{await p.evaluate(()=>{__rb.endClip();__rb.endTalk();__rb.toMenu();document.getElementById('loShopS').click()});await W(900)},
 upgrades:async p=>{await p.evaluate(()=>{__rb.endTalk();const lo=__rb.rb.lo;if(lo&&lo.dir&&!lo.dir.hull){Object.assign(lo.dir,{hull:7,thr:3,core:4,pups:1,salv:12})}__rb.rb.bit=1390;__rb.toMenu();__rb.goTab('forge')});await W(900)},   // v5r20: the shared demo balance (1,390), so every price it covers shows as affordable   // v5r8: a save with some levels, so the segments show; v5r9: 200 stargold, so two rows are out of reach (grey, price on the button)
 leaderboard:async p=>{await p.evaluate(()=>{__rb.endClip();__rb.endTalk();document.getElementById('msg').hidden=true;document.getElementById('voy').hidden=true;__rb.toMenu();__rb.rb.lo=__rb.rb.lo||{};__rb.rb.lo.sbest=171.4;__rb.rb.lo.swb={w:__rb.LIVE.test.weekKey(),s:171.4};__rb.LIVE.open('loSurv');__rb.LIVE.renderSurv()});await p.waitForFunction(()=>!document.getElementById('loSurv').hidden&&document.getElementById('clipL').hidden,null,{timeout:8000});await W(1500)},
};
// v5r15: the More drawer left the home in v5r4; its items (sound, effects, controls, the launch replay) live behind the gear, so "more" is that sheet
module.exports.more=async p=>{await p.evaluate(()=>{__rb.endClip();__rb.endTalk&&__rb.endTalk();__rb.toMenu()});await W(500);await p.click('#setB');await p.waitForFunction(()=>!document.getElementById('sets').hidden,null,{timeout:5000});await W(500)};
// v5r7: a close-up of the three hit tiers, each intact (top row) and after one hit (bottom row); crop with tools/shots/crop.py
module.exports.tiers=async p=>{await p.evaluate(()=>{__rb.endClip();__rb.toMenu();__rb.newGame('solo',12)});await W(1500);await skipIntro(p);   // v5r12: on Mars (the darkest stone), with the stop's kinds and 9-column cells
 await p.evaluate(()=>{const G=__rb.G,cw=360/(G.cols||9),bw=cw-2,bh=33;G.bricks.length=0;   // columns: 1-hit, 2-hit, 3-hit; rows: intact, one hit, two hits
  [1,2,3].forEach((t,i)=>[0,1,2].forEach(r=>{if(r>=t&&!(t===1&&r===0))return;const ci=1+i*3,x=ci*cw+1,y=110+r*58,hp=t-r,k={x,y,bx:x,by:y,ci,w:bw,h:bh,hp,max:t,tier:t,k:String(t),flash:0};__rb.rockOf(k,G.L.w);G.bricks.push(k)}));
  __rb.want();for(const b of G.balls){b.stuck=null;b.x=180;b.y=500;b.vx=0;b.vy=0}G.paused=false});await W(3500)};
// v5r12: a mid-rally frame on Mars (the stop whose rocks were all one brown)
module.exports.rally_mars=async p=>{await p.evaluate(()=>{__rb.endClip();__rb.toMenu();__rb.newGame('solo',12)});await W(1800);await skipIntro(p);await W(800);
 await p.evaluate(()=>{const G=__rb.G;for(const b of G.balls){b.stuck=null;b.x=150;b.y=420;b.vx=160;b.vy=-320}});await W(900);
 await p.evaluate(()=>{const G=__rb.G,L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B');const a=L.find(k=>k.max>1)||L[0],b=L.find(k=>k!==a&&k.max===1)||L[1];if(a)__rb.hit(a,1);if(b)__rb.hit(b,9);const c=L.find(k=>k!==a&&k!==b&&k.max>2);if(c)__rb.hit(c,1)});await W(60)};
// v5r7: the serve, before launch (the touch hint on the ship)
module.exports.serve=async p=>{await p.evaluate(()=>{__rb.endClip();__rb.toMenu();__rb.newGame('solo',23)});await W(1800);await skipIntro(p);await W(1200)};
// v5r7: the moment the platform separates (its flare and burn)
module.exports.launch_s=async p=>{await cine(p,'launch',1.5)};
// v5r8: a mid-rally frame: the core in flight, one rock just hit (flash and chips), one just broken (debris, hit-stop, kick)
module.exports.rally=async p=>{await p.evaluate(()=>{__rb.endClip();__rb.toMenu();__rb.newGame('solo',23)});await W(1800);await skipIntro(p);await W(800);
 await p.evaluate(()=>{const G=__rb.G;for(const b of G.balls){b.stuck=null;b.x=150;b.y=360;b.vx=160;b.vy=-320}});await W(900);
 await p.evaluate(()=>{const G=__rb.G,L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B');const a=L.find(k=>k.max>1)||L[0],b=L.find(k=>k!==a&&k.max===1)||L[1];if(a)__rb.hit(a,1);if(b)__rb.hit(b,9);const c=L.find(k=>k!==a&&k!==b&&k.max>1);if(c)__rb.hit(c,1)});await W(60)};
// v5r8: the win toast (stars and the chest line) while a story scene is open: it sits above the planet on a solid panel
module.exports.story_toast=async p=>{await p.evaluate(()=>{__rb.endClip();__rb.endTalk();__rb.rb.lvl=40;__rb.toMenu();__rb.show(null);__rb.talk('w2_out',()=>{},1);
 __rb.toast('70 stars','#ffc84a','A chest is waiting under Tasks.',1)});await W(1500)};   // v5r18: the real toast, queued while the scene is open: the frame shows the dialog alone
// v5r18: the same toast once the scene closes
module.exports.story_toast_after=async p=>{await p.evaluate(()=>{__rb.endClip();__rb.endTalk();__rb.rb.lvl=40;__rb.toMenu();__rb.show(null);__rb.talk('w2_out',()=>{},1);
 __rb.toast('70 stars','#ffc84a','A chest is waiting under Tasks.',1);setTimeout(()=>__rb.endTalk(),300)});await W(1250);await p.evaluate(()=>document.querySelectorAll('#toasts .toast').forEach(t=>t.style.animation='none'))};
// v5r9: a relayed line (Ama's letter, 4 years old): the portrait, the name plate and the relayed tag each with room
module.exports.story_relay=async p=>{await p.evaluate(()=>{__rb.endClip();__rb.endTalk();__rb.rb.lvl=20;__rb.toMenu();__rb.show(null);__rb.talk('w3_out',()=>{},1);__rb.nextLine();__rb.nextLine();__rb.nextLine();__rb.nextLine()});await W(2600);await full(p)};   // v5r18: Earth control's six-hour-old line in the Long Dark (w3_out, third line), not the same frame as story_hold
// v5r15: the story unlock (the Harvest skiff) in the gold reward card, over a story scene
module.exports.story_unlock=async p=>{await p.evaluate(()=>{__rb.endClip();__rb.endTalk();__rb.rb.lvl=20;__rb.rb.skins=(__rb.rb.skins||[]).filter(s=>s!=='ledger');__rb.toMenu();__rb.show(null);__rb.talk('w1_out',()=>{},1)});await W(900);
 // v5r17: the unlock card waits for the scene: it opens only once the dialogue has ended
 await p.evaluate(()=>{__rb.endTalk();});await W(6500)};   // v5r18: the unlock card stays until tapped; the wait lets any card still queued from the frame before go first
// v5r15: the return into Jupiter (the stop whose lower disc the review found soft)
module.exports.ret_jup=async p=>{await p.evaluate(()=>{document.getElementById('msg').hidden=true;__rb.endTalk();__rb.rb.lvl=20});await cine(p,'return',2.75,24)};   // v5r18: Jupiter 5 cleared: Jupiter from start to end   // late in the return, once the old stop has faded (both cuts are Jupiter here)
// v5r18: one return for each stop the player can clear (ret_<stop>, late in the clip), each over the planet just cleared
for(const [k,li] of [['earth',4],['moon',9],['mars',14],['belt',19],['jupiter',24],['saturn',29],['neptune',34],['kuiper',39]])module.exports['ret_'+k]=async p=>{await p.evaluate(()=>{document.getElementById('msg').hidden=true;__rb.endTalk()});await cine(p,'return',2.4,li)};
// v5r20: the docking beat of the return (the skiff rides into the bay, the camera close on it), Earth and Jupiter (two setups)
// v5r21: ret_a is the approach (the skiff nose-first under the belly), ret_dock the clamps taking it, ret_dock_j the pull into the bay
module.exports.ret_dock=async p=>{await p.evaluate(()=>{document.getElementById('msg').hidden=true;__rb.endTalk()});await cine(p,'return',.92,9)};   // v5r21: the clamps have the skiff under the lit bay
module.exports.ret_dock_j=async p=>{await p.evaluate(()=>{document.getElementById('msg').hidden=true;__rb.endTalk()});await cine(p,'return',1.2,24)};   // v5r21: drawn up into the bay
// v5r30: the quick-reward moments, each on Jupiter 4 mid-rally: the combo badge, Overdrive, a crit, a jackpot shower, each new
// power while it is on, and the collect chip as a caught charge lands in it
// v5r32: mid-rally means some score already: two corner rocks are broken by the game first (real points, counted into the pill
// before the moment the frame is about), so no frame shows a fresh 0 under its numbers
const fxStart=async p=>{await p.evaluate(()=>{if(__rb.rb)__rb.rb.vault=100;   /* v5r34: every fx frame starts with the vault full (Kinds safe read 4,000 in one frame and 3,880 in the next) */__rb.endClip();__rb.endTalk&&__rb.endTalk();__rb.toMenu();__rb.newGame('solo',23)});await W(1800);await skipIntro(p);
 await p.evaluate(()=>{const G=__rb.G;const L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&/[123]/.test(k.k)&&!k.jack).sort((a,b)=>a.y-b.y||a.x-b.x);for(const k of [L[0],L[L.length-1]])if(k)__rb.hit(k,9)});await W(1100);
 await p.evaluate(()=>{const G=__rb.G;G.combo=0;G.drops.length=0;for(const b of G.balls){b.stuck=null;b.x=120;b.y=470;b.vx=150;b.vy=-300}G.launched=1});await W(500)};
const rocks=p=>p.evaluate(()=>__rb.G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B'&&k.k!=='c').length);
module.exports.fx_combo=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G,L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B'&&k.k!=='c'&&!k.jack);G.combo=7;G.heat=6;__rb.hit(L[3],1);__rb.hit(L[6],9);__rb.hit(L[7],9)});await W(160)};
module.exports.fx_boost=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G,L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B'&&k.k!=='c'&&!k.jack);G.combo=4;__rb.juice.od();__rb.hit(L[5],9);__rb.hit(L[8],9)});await W(900)};
module.exports.fx_crit=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G,L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B'&&k.k!=='c'&&!k.jack);G.crit=1;__rb.hit(L[7],9)});await W(140)};
module.exports.fx_jackpot=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G;let k=G.bricks.find(k=>k.jack&&k.hp>0);if(!k){k=G.bricks.find(k=>k.hp>0&&k.hp!==Infinity&&/[123]/.test(k.k));k.jack=1}__rb.hit(k,9)});await W(420)};
module.exports.fx_fan=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G;const v=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&/[123]/.test(k.k)).sort((a,b)=>b.y-a.y)[2];const x=v.x+v.w/2,y=v.y+v.h/2;__rb.hit(v,9);G.drops.length=0;__rb.fan([{k:'sol',vy:120},{k:'fire',vy:120},{k:'pup',vy:120},{k:'usd',vy:120},{k:'pup',vy:120}].map(d=>Object.assign(d,{x,y})),x,y)});await W(420)};   // v5r34: a multi-drop bursting out in a fan (two Moons merge into one pill)
module.exports.fx_beam=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G,pd=G.pads[0];pd.x=pd.tx=150;G.drops.push({x:pd.x,y:pd.y-24,k:'beam',vy:120,dir:1})});await W(1100)};
module.exports.fx_hole=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G,pd=G.pads[0];for(const o of G.bricks)o.jack=0;G.drops.push({x:pd.x,y:pd.y-24,k:'hole',vy:120,dir:1});for(const [x,y,k] of [[60,330,'bit'],[300,300,'usd'],[240,380,'gem']])G.drops.push({x,y,k,vy:100,dir:1,...(k==='gem'?{g:1,vx:0}:{})})});await W(700)};
module.exports.fx_nova=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G,L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B'&&k.k!=='c');for(const o of G.bricks)o.jack=0;G.heat=0;const k=L[Math.floor(L.length/2)];__rb.juice.nova(k.x+k.w/2,k.y+k.h/2)});await W(170)};
module.exports.fx_novaarmed=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G,pd=G.pads[0];G.drops.push({x:pd.x,y:pd.y-24,k:'nova',vy:120,dir:1})});await W(700)};
module.exports.fx_collect=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G,pd=G.pads[0];G.meter.bit=2;G.drops.push({x:pd.x,y:pd.y-14,k:'bit',vy:120,dir:1})});await W(560)};
module.exports.fx_capsules=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G;[['beam',120,330],['hole',180,380],['nova',290,350],['multi',120,430],['bit',250,440]].forEach(([k,x,y])=>G.drops.push({x,y,k,vy:4,dir:1}))});await W(400)};
// v5r31: the combo reaching x5 (its light flash and shake), and the gold jackpot rock before it is hit (gold body, shimmer, glow)
module.exports.fx_combo5=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G,L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B'&&k.k!=='c'&&!k.jack);G.combo=11;__rb.hit(L[4],9)});await W(70)};
module.exports.fx_goldrock=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G;if(!G.bricks.some(k=>k.jack&&k.hp>0)){const k=G.bricks.find(k=>k.hp>0&&k.hp!==Infinity&&/[123]/.test(k.k));k.jack=1}});await W(700)};
// v5r31: the numbers on their way into the score pill (the score counts up as each lands)
module.exports.fx_score=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G,L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B'&&k.k!=='c'&&!k.jack);G.combo=5;__rb.hit(L[2],9);__rb.hit(L[9],9)});await p.waitForFunction(()=>(__rb.G.ft||[]).some(f=>f.t>.6),null,{timeout:9000}).catch(()=>{})};
// v5r33: the main-moment hit frames: the game clock is held and stepped in whole 60 Hz frames (game step and draw), so each frame is
// ~60 ms (four frames) after the trigger on every machine: the hit-stop, the flash frame, the ring and the banner's burst plate
module.exports.fx_jackpot_hit=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G;let k=G.bricks.find(k=>k.jack&&k.hp>0);if(!k){k=G.bricks.find(k=>k.hp>0&&k.hp!==Infinity&&/[123]/.test(k.k));k.jack=1}__rb.clock.hold();__rb.hit(k,9);__rb.clock.adv(60)});await W(80)};
module.exports.fx_nova_hit=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G,L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B'&&k.k!=='c');for(const o of G.bricks)o.jack=0;G.heat=0;const k=L[Math.floor(L.length/2)];__rb.clock.hold();__rb.juice.nova(k.x+k.w/2,k.y+k.h/2);__rb.clock.adv(60)});await W(80)};
// v5r36: the jackpot hit on the top-right corner rock (the ring meets the field's edge: it fades there instead of being sliced)
module.exports.fx_jackpot_edge=async p=>{await fxStart(p);await p.evaluate(()=>{const G=__rb.G;for(const o of G.bricks)o.jack=0;const L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&/[123]/.test(k.k)).sort((a,b)=>(a.y-b.y)||(b.x-a.x));const k=L[0];k.jack=1;__rb.clock.hold();__rb.hit(k,9);__rb.clock.adv(60)});await W(80)};
// v5r35: Mars mid-rally with its gold-vein jackpot rock in view (the review could not check the Mars version)
module.exports.rally_mars_jack=async p=>{await p.evaluate(()=>{__rb.endClip();__rb.toMenu();__rb.newGame('solo',12)});await W(1800);await skipIntro(p);await W(800);
 await p.evaluate(()=>{const G=__rb.G;for(const o of G.bricks)o.jack=0;const L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&/[123]/.test(k.k)).sort((a,b)=>a.y-b.y||a.x-b.x);const j=L[Math.floor(L.length/2)];if(j)j.jack=1;for(const b of G.balls){b.stuck=null;b.x=150;b.y=420;b.vx=160;b.vy=-320}});await W(900);
 await p.evaluate(()=>{const G=__rb.G,L=G.bricks.filter(k=>k.hp>0&&k.hp!==Infinity&&k.k!=='B'&&!k.jack);const a=L.find(k=>k.max>1)||L[0];if(a)__rb.hit(a,1)});await W(400)};
// v5r32: every frame starts clean: no reward card (the Harvest skiff unlock, the 70 stars chest card) and nothing queued is left
// over from the step before, so a menu frame shows the menu; a step that is about a card makes its own card after this
const clean=async p=>{await p.evaluate(()=>{if(__rb.clock)__rb.clock.free();__rb.endTalk()});await W(150);await p.evaluate(()=>{if(__rb.clearToasts)__rb.clearToasts()})};   // a scene left open is closed first, so a card it holds (the unlock) is made and cleared here, not over the next frame
for(const k of Object.keys(module.exports)){const f=module.exports[k];module.exports[k]=async p=>{await clean(p);await f(p)}}
