# Rift Dash

An original 3-lane browser runner in the Riftforge world: five heroes, four rift worlds linked by portals, English voice lines, Solana devnet wallet sign-in.

- `public/` is the game (a single `index.html`; all 3D is built in code). three.js r187 loads from jsdelivr through an import map.
- `server.mjs` serves `public/`, proxies `/voice/*` to the voice archive, and injects `window.RIFT_RPC` from `SOLANA_RPC` if set.
- `docs/` holds the narrative and economy notes.

Run locally: `npm start`, then open http://localhost:3000.

Environment variables (optional): `PORT`, `VOICE_ORIGIN`, `SOLANA_RPC` (devnet RPC URL; leave empty to use the public devnet endpoint).

Wallet features are devnet only. No mainnet transactions.

## Hero models
`public/models/heroes/<id>.glb`: Meshy text-to-3D, rigged by Meshy with its running clip, then compressed with glTF-Transform (webp textures 1024, meshopt). Sources' previews are in `art-src/`. The game mounts each model inside the hero's code-built rig and falls back to the code-built figure if a model fails to load.
Meshy models made on a paid plan; credit Meshy in the game's credits before release if the plan requires it.
