// Shoots public/art/meteors/toy/*.webp from public/models/meteors/toy/*.glb with shoot_toyrocks.html (three.js, software GL),
// for when Blender can't render on this machine. Needs playwright-core on NODE_PATH and Google Chrome.
// No server needed: the page's requests are answered from the repo (and from node_modules/three, if three is installed
// next to playwright-core; otherwise the CDN).
//   NODE_PATH=<dir>/node_modules node art-src/meteors/shoot_toyrocks.cjs [id ...]
const { chromium } = require("playwright-core"), fs = require("fs"), path = require("path");
const ROOT = path.join(__dirname, "..", ".."), GLB = "public/models/meteors/toy", ART = path.join(ROOT, "public/art/meteors/toy");
(async () => {
  const b = await chromium.launch({ channel: "chrome", headless: true, args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const p = await b.newPage(); p.on("pageerror", e => console.log("ERR", e.message));
  let three = null; try { three = path.dirname(path.dirname(require.resolve("three/package.json"))) + "/three" } catch (e) {}
  const type = f => ({ ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".glb": "model/gltf-binary" })[path.extname(f)] || "application/octet-stream";
  await p.route("http://rocks.local/**", r => { const f = path.join(ROOT, decodeURIComponent(new URL(r.request().url()).pathname)); r.fulfill({ body: fs.readFileSync(f), contentType: type(f) }) });
  if (three) await p.route("https://cdn.jsdelivr.net/npm/three@0.187.0/**", r => { const f = path.join(three, new URL(r.request().url()).pathname.replace("/npm/three@0.187.0", "")); r.fulfill({ body: fs.readFileSync(f), contentType: type(f) }) });
  await p.goto("http://rocks.local/art-src/meteors/shoot_toyrocks.html"); await p.waitForFunction(() => window.ready, null, { timeout: 60000 });
  const want = process.argv.slice(2), files = fs.readdirSync(path.join(ROOT, GLB)).filter(f => f.endsWith(".glb") && (!want.length || want.includes(f.replace(/-cracked2?\.glb$|\.glb$/, ""))));
  for (const f of files) {
    const id = f.replace(/-cracked2?\.glb$|\.glb$/, ""), url = await p.evaluate(([id, f]) => window.shoot(id, f), [id, GLB + "/" + f]);
    fs.writeFileSync(path.join(ART, f.replace(".glb", ".webp")), Buffer.from(url.split(",")[1], "base64"));
  }
  console.log("shot", files.length); await b.close();
})();
