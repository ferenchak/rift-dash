const {chromium}=require(process.argv[2]+'/playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();const req=[];p.on('request',r=>req.push(r.url()));
await p.route(/posthog|devnet|fonts\.g|three@/,r=>r.fulfill({status:204}));
await p.addInitScript(()=>localStorage.setItem('riftdash2',JSON.stringify({rb:{lvl:3,seen:{boot:1,boot2:1,launch:1}},mute:true})));
await p.goto('http://127.0.0.1:8766/#test');await p.waitForTimeout(2500);
const txt=await p.evaluate(()=>document.body.innerText+' '+[...document.querySelectorAll('[aria-label],[title]')].map(e=>(e.getAttribute('aria-label')||'')+' '+(e.getAttribute('title')||'')).join(' '));
const sw=require('fs').readFileSync('/home/user/rift-dash/public/sw.js','utf8').match(/SHELL = \[[^\]]*\]/)[0];
console.log(JSON.stringify({web3Fetched:req.some(u=>/web3\.js/.test(u)),cryptoWords:(txt.match(/solana|wallet|devnet|receipt|crypto|nft|blockchain|web3/gi)||[]),swPrecachesWeb3:/web3/.test(sw),rpcInPage:/RIFT_RPC/.test(await p.content())}));
await p.goto('http://127.0.0.1:8766/?web3#test');await p.waitForTimeout(1500);console.log('web3 build loads it:',req.some(u=>/web3\.js/.test(u)));await b.close()})();
