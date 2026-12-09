# Rift Breaker

A story-driven brick-breaker on a real route through space. You are Spark, the pilot AI of the skiff *Long Shot*, flying from Earth to Proxima b at Alpha Centauri, 4.24 light years out, where a signal keeps calling you by name. Every belt of rock on the way has to be broken through: the Perseid stream in Earth orbit, the main asteroid belt, the Kuiper belt's ice, the Oort cloud and the dark between stars, then the approach to Alpha Centauri. Each stage adds its own rule: binary rocks, drifting ice lanes, iron walls opened by old beacons, flares that hide the field. Catch the power-ups that fall (neutron stars, solar flares, moonlets and more) to fill rings and fire superpowers. Reach Proxima b, then fly the deep route. Stargold, blueprints and mined materials are earned in play; Nova are earned in play too and can also be bought in the app. Nothing can be sold or cashed out.

- Five stages of ten levels, each ending in one giant body: a comet fragment, a metal world, a contact binary, a rogue nucleus, the gate warden
- Forty kinds of meteoroid, ten per layer, each with its own look and a compact card the first time you meet it (name and one line; tap it for a real fact, all facts are in Collection)
- The main screen is the flight: the sky behind the skiff changes with the stage you have reached
- A short story between levels, with three twists about who flew this way first
- A daily shower: one shared layout, three tries a day
- Two players on one screen: duel, or clear a field together
- Phone-game shell: top bar (Spark's level, energy, stargold, Nova), the chapter's island with Start, side buttons (missions, daily shower, raids, rewards, duo) and a five-tab bar (Workshop, Map, Play, Base, Collection)
- Energy: 20 max, a story level costs 4 (2 back on a loss, the first three clusters free), +1 every 12 minutes also while closed; missions and level-ups refill it
- Supply chests (common, rare, epic) from bosses, every 10 stars, level-ups and missions, opened in one reveal
- The core speeds up a little with every hit and resets when a core is lost; creeping rows from stage 2; black holes, stars and pulsars bend the core on some levels
- Six ships (skiff, hauler, interceptor, miner, ice cutter, long-range) with stat bars in the Workshop and their own GLB in the field

- v5 live ops (`public/liveops.js`): stargold (the old credits, save key `bit`) and Nova (`rb.q`, rare: 1 per 150 rocks, bosses, level-ups, tasks, tracks, ranks); four daily tasks (local midnight) feeding daily, weekly and monthly reward tracks; a free supply drop every 8 hours; five upgrade directions in the Workshop (hull, thrusters, core, power-ups, salvage; levels 1-30 for stargold and parts from chests, ultra 31-35 for Nova; the old core upgrades are their milestones); a shop (chests, energy, ships, paint, offers, Nova packs at App Store price tiers); survival mode (endless creeping rows, score = time) with weekly ranks and fastest-clear boards per level
- v5 integration: the route now runs Earth, Moon, Mars, the main belt, Jupiter, Saturn, Neptune, the Kuiper belt, a black hole and the colony on Proxima b, one backdrop (`art/route/route-<stop>.webp`) per five story levels (`STOPS` in `index.html`; level numbers are unchanged, so saves keep their place). Home is the bridge render from the cockpit branch with the route outside; play is seen through the Ark's bridge (`art/bridge/bridge-1080x2340.webp`, the field fitted into its window; duo keeps the open field). Launch now plays a live three.js sequence (`cine3d.js`, about 3 s: the textured `ark-meshy.glb` at a 3/4 angle before the stop's backdrop, hangar light, the `platform-meshy.glb` slides out, engines flare, a flash, a push toward the field); "Fly on" to a new stop plays the return (the platform docks under a light sweep, engines spool, warp streaks, the next stop fades in). A tap skips; reduced motion gets a short crossfade; if WebGL or the models fail, `clips/<k>-poster.webp` holds for a moment. The old mp4/webm clips are gone. A clear shows the victory card (title on the ribbon). Story frames from `art/story/` sit behind the cargo scene, the black hole and the arrival; the choice screens have the calm Ark frame. Currency names: stargold and Nova (save keys `bit` and `q` unchanged; old `rb.quasar.*` purchase records move to `rb.nova.*`). Icons from `art/icons/` (currencies, legendary chest, the five upgrade directions, task tracks, ranks, league medals). `PLATFORM` in `index.html` points at `models/platform/platform.glb`: the Blender body replaces the drawn hull in 3D and the procedural wings and pods still grow with the paddle width; `platform-meshy.glb` and `models/ark/ark-meshy.glb` are for the hangar, menus and cards.
- Real-money purchases: none on the web ("Available in the app"). A native wrapper sets `window.RB_IAP = { buy(productId) -> Promise<{ok, id}>, price?(productId), restore?() }`; product ids are in `PRODUCTS` in `liveops.js`
- Economy check: `node tools/econ_sim.mjs` (free player on days 1, 7, 30 and a light spender)

Story and rock list: `docs/story-v3-meteors.md`.

## Code
- `public/index.html` is the whole game (vanilla JS, canvas 2D). Portraits are in `public/art/`.
- `public/field3d.js` draws the play field in 3D (three.js r187): procedural meteoroids, the skiff, cores, ore and the boss. `METEOR_MODELS` in `index.html` maps a rock kind to a GLB to replace its procedural shape.
- New game: a short cold open, a 14 s launch cinematic (`public/intro/`, captions in `intro/captions.json`, replay from Settings), calibration with a one-tap quick start, then level 1. Every level is the next dense cluster on the real route, where the fold drive has to stop; a 1-2 s drive moment between levels shows the distance left to Proxima b.
- Music: one calm loop per stage in `public/music/` (voyage, ice, dark, galaxy, plus the launch cue), loaded per stage and crossfaded with Web Audio. Sound effects stay generative.
- Stage skies: `art/bg/<stage>-<far|mid|near>.webp` (stage = stream, belt, ice, dark, centauri) are used when present; otherwise the sky is drawn procedurally.
- `server.mjs` serves `public/` and injects `window.RIFT_RPC` from `SOLANA_RPC` if set. It also keeps the leaderboards: `GET /api/lb/<board>?id=&week=` and `POST /api/lb/<board>` with `{id, name, s, m:{rocks}}`; boards `surv` (weekly, higher is better), `lvl-<1-50>` and `gal-<1-30>` (fastest clear). Names are checked, writes are limited to 20 a minute per address, and times are sanity-checked (survival 5 s to 2 h, a clear 6 s to 30 min, at most 8 rocks a second). Data is one JSON file in `DATA_DIR` (default `./data`): on Railway, attach a volume and set `DATA_DIR` to its mount path, or the boards reset on every deploy. The game works without the API and shows local bests; `window.RB_API` can point it at another origin.
- Art used by the shell: `art/chapters/` (chapter islands), `art/ships/` and `models/ships/` (ships), `art/cosmic/` and `models/cosmic/` (power-ups, gravity bodies, resources), `art/base/` (isometric station from `base-layout.json`), `data/cosmic.json` (names and real facts).
- Run locally: `npm start`, then open http://localhost:3000. Add `#test` to expose `window.__rb` for headless tests (energy is not enforced there unless `rb.enForce` is set).

## Builds
- Default (App Store, Google Play, Steam, web): the store build. No wallet, no receipts, no wallet skiff, no crypto wording anywhere.
- Web3 build: open with `?web3` or set `window.RIFT_WEB3=true` to show the optional Solana devnet wallet sign-in (a signed message, no transactions), the cosmetic wallet skiff and free receipts after bosses. Save keys (`bit`, `eth`, `sol`) stay as they were; old sol drops move into blueprints (1 for 3).

Environment variables (optional): `PORT`, `DATA_DIR` (leaderboard file), `SOLANA_RPC` (devnet RPC URL; empty uses the public devnet endpoint). No mainnet.

The earlier 3-lane runner "Rift Dash" lives in git history (commit 787dbb6).
