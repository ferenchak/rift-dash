# Rift Breaker

A story-driven brick-breaker set in the far-future Reach, five worlds around one tired star. You play Spark, a pilot AI restored from backup, with one skiff and one core, sent to clear the crystal choking the Chain of light relays, and to find out why the Rift is signed with its own key. Each world adds its own rule: twin crystals, moving belts, locked vaults, a fog that hides the field. Catch falling coins to fill rings and fire superpowers. Finish the story, then descend into the Rift depths. Coins are story currency with no cash value.

- Five worlds, each with its own rule and a boss at the end
- A short story between levels, with three twists about who tore the Chain
- Coin rings that fire superpowers, and combos when two fill together
- A daily vault: one shared layout, three tries a day
- Two players on one screen: duel, or clear a vault together

## Code
- `public/index.html` is the whole game (vanilla JS, canvas 2D). Portraits are in `public/art/`.
- `server.mjs` serves `public/` and injects `window.RIFT_RPC` from `SOLANA_RPC` if set.
- Run locally: `npm start`, then open http://localhost:3000. Add `#test` to expose `window.__rb` for headless tests.

## Builds
- Web and Solana dApp Store: wallet sign-in on Solana devnet only (a signed message, no transactions). It unlocks a cosmetic skiff and free "Ledger receipts" after bosses.
- App Store, Google Play and Steam: open with `?store` or set `window.RIFT_STORE=true`. This hides the wallet, the receipts and the wallet skiff, and changes the coin note.

Environment variables (optional): `PORT`, `SOLANA_RPC` (devnet RPC URL; empty uses the public devnet endpoint). No mainnet.

The earlier 3-lane runner "Rift Dash" lives in git history (commit 787dbb6).
