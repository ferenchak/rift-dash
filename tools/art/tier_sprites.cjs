// v5r8: bake the 3D tier rocks (field3d.js) into the 2D sprites used by the fallback field, the home window and the rock cards.
// node tools/art/tier_sprites.cjs $(npm root -g)   (needs the static server on 8766 and three in /tmp/t4, like tools/shots)
const {chromium}=require(process.argv[2]+'/playwright');const fs=require('fs');const L='/tmp/t4/node_modules/three/';
const OUT=__dirname+'/../../public/art/meteors/tier/';fs.mkdirSync(OUT,{recursive:true});
(async()=>{const b=await chromium.launch({args:['--use-gl=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage({viewport:{width:900,height:1400},deviceScaleFactor:1});
 await p.route(/three@0\.187\.0\//,r=>{const u=r.request().url();r.fulfill({body:fs.readFileSync(L+u.split('three@0.187.0/')[1]),contentType:'application/javascript'})});
 await p.route(/fonts\.googleapis|posthog|devnet|voice\//,r=>r.fulfill({status:204}));
 await p.addInitScript(()=>localStorage.setItem('riftdash2',JSON.stringify({rb:{lvl:3,seen:{boot:1,boot2:1,launch:1}},mute:true})));
 await p.goto('http://127.0.0.1:8766/?seq#test');await p.waitForTimeout(1200);
 await p.evaluate(()=>{__rb.endClip();__rb.newGame('solo',2)});await p.waitForFunction(()=>window.__r3,null,{timeout:30000});await p.waitForTimeout(1500);
 await p.evaluate(()=>{__rb.toMenu()});await p.waitForTimeout(500);
 const V=[['1',1,1,1],['2',2,2,2],['2',2,1,2],['3',3,3,3],['3',3,2,3],['3',3,1,3],['v',2,2,2],['v',1,1,1],['v',3,3,3],['p',1,1,1],['p',2,2,2],['p',3,3,3],['c',1,1,1],['c',2,2,2],['c',3,3,3]];
 for(const [k,max,hp,t] of V){
  const url=await p.evaluate(([k,max,hp])=>{const R3=window.__r3,c=document.getElementById('gl');R3.scene.traverse(o=>{if(o.material&&(o.material.isShadowMaterial||o.material.side===1))o.material.visible=false});   // v5r9: no outline shell in the sprites (no sticker edge)
   const br={x:120,y:200,bx:120,by:200,ci:0,w:120,h:108,hp,max,tier:max,k,flash:0,seed:4};const G={bricks:[br],balls:[],pads:[],drops:[],boss:null,fx:{},surge:0};
   const o={dt:.016,RM:true,crys:()=>['#fff','#fff','#fff'],padW:()=>60,skin:{id:'a',body:['#888','#444'],top:'#fff'},skin2:{id:'b',body:['#888','#444'],top:'#fff'},part:{},light:['#ffd6a8',1.6,'#4fd6c8',1.5],rimK:0,rimC:'#4fd6c8'};
   for(let i=0;i<3;i++)R3.render(G,o);const W=c.width,H=c.height,t=document.createElement('canvas');t.width=W;t.height=H;const g=t.getContext('2d');g.drawImage(c,0,0);
   const d=g.getImageData(0,0,W,H).data;let x0=W,y0=H,x1=0,y1=0;for(let y=0;y<H;y++)for(let x=0;x<W;x++)if(d[(y*W+x)*4+3]>8){if(x<x0)x0=x;if(x>x1)x1=x;if(y<y0)y0=y;if(y>y1)y1=y}
   const pad=6,cw=x1-x0+1+2*pad,ch=y1-y0+1+2*pad,s=Math.min(1,240/cw),o2=document.createElement('canvas');o2.width=Math.round(cw*s);o2.height=Math.round(ch*s);o2.getContext('2d').drawImage(t,x0-pad,y0-pad,cw,ch,0,0,o2.width,o2.height);
   return o2.toDataURL('image/webp',.9)},[k,max,hp]);
  const n=(k===String(max)?'tier-'+t:'tier-'+t+'-'+k)+(max-hp?'-hit'+(max-hp):'');fs.writeFileSync(OUT+n+'.webp',Buffer.from(url.split(',')[1],'base64'));console.log(n)}
 await b.close()})();
