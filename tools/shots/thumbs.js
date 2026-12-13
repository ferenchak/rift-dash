// v5r19: a flat sky behind the rocks (window.__flatSky) and no flashes in the crops
// v5r13: Q='?seq&rock3d' shoots the 3D rocks instead of the sprites (for the side-by-side)
// v5r12: 40 px thumbnails of each rock tier (intact, one hit, two hits) on a dark stop (Mars) and a light one (Saturn):
// node thumbs.js <global node_modules> ; then python3 thumbs.py <OUT> makes the 40 px sheet
const {chromium}=require(process.argv[2]+'/playwright');const fs=require('fs');const L='/tmp/t4/node_modules/three/';
const PORT=process.env.PORT||8766,OUT=process.env.OUT||'/tmp/r12/';const steps=require(__dirname+'/steps.js');
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});
 const ctx=await b.newContext({viewport:{width:390,height:844},deviceScaleFactor:2,isMobile:true,hasTouch:true});const p=await ctx.newPage();
 await p.route(/three@0\.187\.0\//,r=>{const u=r.request().url();r.fulfill({body:fs.readFileSync(L+u.split('three@0.187.0/')[1]),contentType:'application/javascript'})});
 await p.route(/posthog|devnet|fonts\.g/,r=>r.fulfill({status:204}));
 await p.addInitScript(()=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',JSON.stringify({rb:{lvl:30,seen:{boot:1,boot2:1,launch:1,cargo:1,w0_in:1,w0_mid:1,w1_in:1}},mute:true}))}});
 await p.goto('http://127.0.0.1:'+PORT+'/'+(process.env.Q||'?seq')+'#test');await p.waitForTimeout(1500);
 for(const [nm,li] of [['mars',12],['jupiter',22],['saturn',28]]/* v5r19: Saturn 28 (27 is a moving belt with a pulsar, which slid the rocks out of their crops) */){await p.evaluate(li=>{window.__TL=li},li);
  await p.evaluate(()=>{window.__flatSky=1;__rb.endClip();__rb.toMenu();__rb.newGame('solo',window.__TL)});await p.waitForTimeout(1500);await p.evaluate(()=>{const G=__rb.G;if(G&&G.intro)G.intro.t=G.intro.d});
  const boxes=await p.evaluate(()=>{const G=__rb.G,cw=360/(G.cols||9),bw=cw-2,bh=33,o=[],l=__rb.lay;G.bricks.length=0;
   [1,2,3].forEach((t,i)=>[0,1,2].forEach(r=>{if(r>=t&&!(t===1&&r===0))return;const ci=1+i*3,x=ci*cw+1,y=110+r*58,hp=t-r,k={x,y,bx:x,by:y,ci,w:bw,h:bh,hp,max:t,tier:t,k:String(t),flash:0};__rb.rockOf(k,G.L.w);G.bricks.push(k);
    const cx=l.FX+(x+bw/2)*l.SC,cy=l.FY+(y+bh/2)*l.SC,s=cw*1.5*l.SC;o.push({n:'t'+t+'-hit'+r,x:cx-s/2,y:cy-s/2,w:s,h:s})}));
   __rb.want();for(const b of G.balls){b.stuck=null;b.x=180;b.y=560;b.vx=0;b.vy=0}G.paused=false;
   // v5r19: hold the core still under the rocks every frame, so it never breaks a rock before its crop
   const hold=()=>{if(__rb.G!==G)return;for(const b of G.balls){b.x=180;b.y=600;b.vx=0;b.vy=0}requestAnimationFrame(hold)};hold();return o});
  await p.waitForTimeout(3500);
  // v5r13: measure the crops after the wait, from where the rocks are now (the layout can settle during the intro)
  const b2=await p.evaluate(n=>{const G=__rb.G,l=__rb.lay,cw=360/(G.cols||9);return G.bricks.slice(0,n).map(k=>{const cx=l.FX+(k.x+k.w/2)*l.SC,cy=l.FY+(k.y+k.h/2)*l.SC,s=cw*1.5*l.SC;return {x:cx-s/2,y:cy-s/2,w:s,h:s}})},boxes.length);
  b2.forEach((b,i)=>Object.assign(boxes[i],b));
  // v5r19: no hit flash or sparks in the crops (the saturn t2-hit1 crop caught one): clear the effects and let them settle
  await p.evaluate(()=>{const G=__rb.G;for(const k of G.bricks)k.flash=0;if(G.parts)G.parts.length=0;if(G.drops)G.drops.length=0;if(G.bolts)G.bolts.length=0;G.flashT=0});await p.waitForTimeout(400);
  for(const bx of boxes)await p.screenshot({path:OUT+'tier_'+nm+'_'+bx.n+'.png',clip:{x:bx.x,y:bx.y,width:bx.w,height:bx.h}});console.log(nm,boxes.length)}
 await b.close()})();
