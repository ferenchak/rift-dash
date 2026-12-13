const {chromium}=require(process.argv[2]+'/playwright');
(async()=>{const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--use-gl=angle','--use-angle=swiftshader','--autoplay-policy=no-user-gesture-required']});
const p=await b.newPage({viewport:{width:390,height:844},deviceScaleFactor:2,isMobile:true,hasTouch:true});const errs=[];p.on('pageerror',e=>errs.push(e.message));
await p.route(/posthog|devnet|fonts\.googleapis|three@/,r=>r.fulfill({status:204}));
await p.addInitScript(()=>{if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('riftdash2',JSON.stringify({rb:{lvl:3,seen:{boot:1,boot2:1}},mute:true}))}});
await p.goto('http://127.0.0.1:8766/?intro#test');await p.waitForTimeout(1500);
await p.evaluate(()=>document.getElementById('watchB').click());const t0=Date.now();
for(const t of [2,6,10,13]){await p.waitForTimeout(t*1000-(Date.now()-t0));const s=await p.evaluate(()=>{const c=document.getElementById('cnCap'),v=document.getElementById('cnVid');return {cap:c.textContent,on:c.classList.contains('on'),vid:document.getElementById('cine').classList.contains('vid'),vt:v&&v.currentTime}});console.log(t,JSON.stringify(s));await p.screenshot({path:'/tmp/r13/c/cap'+t+'.png'})}
console.log(errs);await b.close()})();
