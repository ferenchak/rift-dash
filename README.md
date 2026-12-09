# Rift Breaker

A story-driven brick-breaker on a real route through space. You are Spark, the pilot AI of the skiff *Long Shot*, flying from Earth to Proxima b at Alpha Centauri, 4.24 light years out, where a signal keeps calling you by name. Every belt of rock on the way has to be broken through: the Perseid stream in Earth orbit, the main asteroid belt, the Kuiper belt's ice, the Oort cloud and the dark between stars, then the approach to Alpha Centauri. Each stage adds its own rule: binary rocks, drifting ice lanes, iron walls opened by old beacons, flares that hide the field. Catch the ore that falls to fill rings and fire superpowers. Reach Proxima b, then fly the deep route. Ore is game currency with no cash value.

- Five stages of ten levels, each ending in one giant body: a comet fragment, a metal world, a contact binary, a rogue nucleus, the gate warden
- Forty kinds of meteoroid, ten per layer, each with its own look and a short card the first time you meet it
- The main screen is the flight: the sky behind the skiff changes with the stage you have reached
- A short story between levels, with three twists about who flew this way first
- A daily shower: one shared layout, three tries a day
- Two players on one screen: duel, or clear a field together

Story and rock list: `docs/story-v3-meteors.md`.

## Code
- `public/index.html` is the whole game (vanilla JS, canvas 2D). Portraits are in `public/art/`.
- `public/field3d.js` draws the play field in 3D (three.js r187): procedural meteoroids, the skiff, cores, ore and the boss. `METEOR_MODELS` in `index.html` maps a rock kind to a GLB to replace its procedural shape.
- New game: a short cold open, a 14 s launch cinematic (`public/intro/`, captions in `intro/captions.json`, replay from Settings), calibration with a one-tap quick start, then level 1. Every level is the next dense cluster on the real route, where the fold drive has to stop; a 1-2 s drive moment between levels shows the distance left to Proxima b.
- Music: one calm loop per stage in `public/music/` (voyage, ice, dark, galaxy, plus the launch cue), loaded per stage and crossfaded with Web Audio. Sound effects stay generative.
- Stage skies: `art/bg/<stage>-<far|mid|near>.webp` (stage = stream, belt, ice, dark, centauri) are used when present; otherwise the sky is drawn procedurally.
- `server.mjs` serves `public/` and injects `window.RIFT_RPC` from `SOLANA_RPC` if set.
- Run locally: `npm start`, then open http://localhost:3000. Add `#test` to expose `window.__rb` for headless tests.

## Builds
- Web and Solana dApp Store: wallet sign-in on Solana devnet only (a signed message, no transactions). It unlocks a cosmetic skiff and free "Ledger receipts" after bosses.
- App Store, Google Play and Steam: open with `?store` or set `window.RIFT_STORE=true`. This hides the wallet, the receipts and the wallet skiff, and changes the coin note.

Environment variables (optional): `PORT`, `SOLANA_RPC` (devnet RPC URL; empty uses the public devnet endpoint). No mainnet.

The earlier 3-lane runner "Rift Dash" lives in git history (commit 787dbb6).
