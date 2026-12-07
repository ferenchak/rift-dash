# Rift Dash

An original 3-lane browser runner in the Riftforge world: five heroes, four rift worlds linked by portals, English voice lines, Solana devnet wallet sign-in.

- `public/` is the game (a single `index.html`; all 3D is built in code). Three.js r128 loads from cdnjs/jsdelivr.
- `server.mjs` serves `public/`, proxies `/voice/*` to the voice archive, and injects `window.RIFT_RPC` from `SOLANA_RPC` if set.
- `docs/` holds the narrative and economy notes.

Run locally: `npm start`, then open http://localhost:3000.

Environment variables (optional): `PORT`, `VOICE_ORIGIN`, `SOLANA_RPC` (devnet RPC URL; leave empty to use the public devnet endpoint).

Wallet features are devnet only. No mainnet transactions.
