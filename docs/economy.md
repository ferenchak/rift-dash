# Rift Dash: Economy Model and Testnet Plan

*Version 0.1, 2026-12-07. A design document, not financial or legal advice. Every parameter is in `econ_sim.py`; change it there and rerun.*

**Fixed decisions:** coins stay off-chain. A fixed-supply token comes only in a later phase, funded by revenue buyback-and-burn into a token/SOL pool. There is no memecoin. We publish odds, and we do not allow wash trading or sybil airdrops. Claude works on devnet/testnet only. Humans (a lawyer, an auditor and multisig signers) own every mainnet step.

---

## 1. Currencies and items

| Asset | Where | Role | Earn | Spend |
|---|---|---|---|---|
| **Coins** | Off-chain (server ledger) | Soft currency | Runs, missions, login | Boosts, basic packs, card upgrades, outfits, characters, maps |
| **Rift hearts** | Off-chain | Scarce currency | Run drops (p = 0.28/run), season pass, purchase | Continues (1), premium packs (10), heart outfits (5) |
| **Cards** | Off-chain inventory; Epic/Legendary claimable as **cNFTs** (Bubblegum v2) | Collection plus small coin bonus (+0.2%/level, capped at +20%) | Run drops (12%/run), packs, dust crafting | Duplicates go to upgrades; surplus becomes dust |
| **Rift dust** | Off-chain | Pity currency | Surplus duplicates | Crafting a chosen card copy |
| **Season pass** | Off-chain, USD $4.99 per 6-week season | Convenience | Purchase | +20% run coins, 25 hearts, 2 premium packs, exclusive outfit |
| **$RIFT** (placeholder) | SPL token, **later phase only** | Ecosystem token shared with Rift Forge | Revenue-capped rewards | See section 5 |

Cards never affect leaderboard score (distance plus pickups), so rankings stay skill-based.

## 2. Faucets and sinks per day

Notation for segment *s*: R = runs/day, c̄ = mean coins/run, M = missions completed (3 are offered, +250 each), L = 50 login, b = card bonus (≤ 0.20), π = pass bonus (0.20 if owned).

**Coin faucet:** `F_s = R·c̄·(1 + b + π)·(1 + 0.4·q_cont) + 250·M + L`

**Coin sink:** `S_s = R·p_boost·100 + n_pack·500 + Σ upgrade_cost + cosmetic_spend`

**Heart faucet:** `H_in = 0.28·R + 25/42·[pass] + purchased/7`. **Heart sink:** `H_out = q_cont·R + 10·n_premium + 5·n_heartOutfit`

| Parameter | Casual | Regular | Whale |
|---|---|---|---|
| Runs/day (R) | 3 | 8 | 15 |
| Coins/run (c̄ ± sd) | 100 ± 25 | 160 ± 35 | 220 ± 40 |
| Missions/day | 1 | 2 | 3 |
| Plays on a given day | 55% | 85% | 95% |
| Boost buy rate | 0.15 | 0.45 | 0.80 |
| Continue use rate | 0.10 | 0.15 | 0.25 |
| Season pass / hearts bought | no / 0 | no / 0 | yes / 65 per week (~$43/mo) |
| Coin reserve kept | 1,500 | 1,200 | 800 |
| Saves for cosmetics before packs | yes | yes | no |

**Balance targets:** (1) from day 28 the coin stock grows **≤ 10%/week** (rolling, days 28–84); (2) sink/faucet **0.9–1.05** after week 2; (3) stock **≤ 12 days of income**, so new content stays reachable; (4) F2P hearts net **≤ +1/day**, so continues stay scarce.

Characters (6k–12k) and maps (4k–10k) are one-time sinks. **Card upgrades and basic packs are the open-ended sinks** that keep whales in balance. **Each season adds 8 coin outfits, 2 heart outfits and a new 40-card set** to refill the catalogue.

### Simulation output (`python3 econ_sim.py`, seed 42, 200 players/segment, medians)

```
segment  day coinStock daysInc wkGrowth faucet/d  sink/d sink% hearts cards maxed
casual    28      3492    10.6    +9.0%      330     286   86%    6.0    10     0
casual    56      3508     9.9    -3.4%      353     371  105%    6.0    28     0
casual    84      3681    10.2    +2.5%      360     338   94%    8.0    37     0
regular   28      4349     2.6    +6.0%     1699    1711  101%    9.0    29     0
regular   56      3734     2.1   -12.5%     1808    1871  104%    8.0    59     0
regular   84      5838     3.2   +10.7%     1846    1782   97%    9.0    67     1
whale     28       999     0.2    +8.3%     5629    5611  100%    4.7    40    19
whale     56       864     0.2    -9.3%     5575    5595  100%    4.3    79    35
whale     84      1065     0.2    +2.0%     5502    5482  100%    4.0    80    64

Rolling coin-stock growth, days 28->84 (target <= +10%/week):
  casual   +0.7%/week   regular  +3.7%/week   whale  +0.8%/week

90-day totals: faucet split | sink split | hearts in/out
casual   F= 31301 (runs 52%, missions 40%, login 8%) | S= 28475 (boost 8%, packs 28%, upgrades 12%, cosmetic 53%) | +43/-35
regular  F=160265 (runs 74%, missions 24%, login 2%) | S=154050 (boost 18%, packs 13%, upgrades 18%, cosmetic 52%) | +172/-165
whale    F=499400 (runs 86%, missions 13%, login 1%) | S=497350 (boost 21%, packs 15%, upgrades 58%, cosmetic 7%) | +1256/-1252

Days to first maxed card (L5): median (share of players reaching it by day 90)
casual   C: -  R: -  E: -  L: -
regular  C: 64 (56%)  R: 55.5 (1%)  E: -  L: -
whale    C: 10 (100%) R: 20 (100%)  E: 46 (30%)  L: - (0%)
```

**Reading:** all segments meet ≤ 10%/week; ±12% single-week swings are save-then-buy outfit cycles. Missions are 40% of casual income (retention lever); upgrades take 58% of whale coins (inflation lever). **Risk:** any uncapped faucet (e.g. a double-coin event) pushes the regular segment over 10%/week first; watch it in telemetry.

## 3. Card economy

**Seasonal set:** 40 cards (20 Common, 12 Rare, 6 Epic, 2 Legendary), with 5 levels per card.

| Level step | 1→2 | 2→3 | 3→4 | 4→5 | Total |
|---|---|---|---|---|---|
| Duplicates needed | 1 | 1 | 2 | 3 | 8 copies incl. first |
| Coins (× rarity mult C1/R2/E4/L8) | 100 | 250 | 600 | 1,500 | 2,450 × mult |

**Published odds (per card slot):**

| Source | Price | Cards | Common | Rare | Epic | Legendary | Guarantees |
|---|---|---|---|---|---|---|---|
| Run drop | free, 12%/run | 1 | 72% | 22% | 5.5% | 0.5% | none |
| Basic pack | 500 coins | 3 | 72% | 22% | 5.5% | 0.5% | none |
| Premium pack | 10 hearts (≈ $1.54–1.98) | 5 | 50% | 33% | 14% | 3% | ≥1 Rare+; Legendary pity at 40 packs |

**Dust:** surplus duplicates turn into dust (C 5, R 20, E 80, L 400). Crafting one chosen copy costs C 60, R 240, E 960, L 4,800, which is 12× the dust value. This puts a ceiling on bad luck without making packs pointless.

**Expected packs to max one *specific* card** (8 copies ÷ copies per pack, before dust):

| Rarity | Basic packs | Premium packs | Upgrade coins |
|---|---|---|---|
| Common | 74 | 64 | 2,450 |
| Rare | 145 | 58 | 4,900 |
| Epic | 291 | 69 | 9,800 |
| Legendary | 1,067 | 107 | 19,600 |

**Design intent:** an F2P regular player maxes a Common in about 2 months. A whale maxes Commons and Rares within one season and an Epic around day 46. Maxing a Legendary is a goal that spans several seasons. Because cards give only up to +20% coins and never affect score, this is collection, not pay-to-win.

**Odds transparency:** the odds table ships in-game and as `/odds.json`. Packs use commit-reveal. At season start the server publishes `H = sha256(serverSeed)`. Each pack result is `HMAC(serverSeed, wallet‖packId‖clientNonce)`. The seed is revealed at season end so anyone can audit. **The lawyer must review paid premium packs** (loot-box rules in BE/NL and elsewhere), with geo-fallback to direct card purchase.

## 4. Revenue model (small launch)

**Assumptions:** DAU/MAU 20%; payer conversion 2.5% of MAU; ARPPU $10/month (pass $4.99 per 6 weeks, heart bundles $0.99/5, $4.99/30, $9.99/65, premium packs); blended store/payment fees 8% (dApp Store 0%, Google Play 15%, web card ~3–5%); no ads at launch.

| MAU | DAU | Payers | Gross $/mo | ARPDAU | Net $/mo | Prize pool (10%) | Buyback (25%, token phase only) |
|---|---|---|---|---|---|---|---|
| 1,000 | 200 | 25 | 250 | $0.042 | 230 | 23 | 58 |
| 10,000 | 2,000 | 250 | 2,500 | $0.042 | 2,300 | 230 | 575 |
| 50,000 | 10,000 | 1,250 | 12,500 | $0.042 | 11,500 | 1,150 | 2,875 |

**Net revenue split:** before the token, 85% operations, 10% seasonal prize pools, 5% security/audit reserve. In the token phase, 60% operations, 25% buyback, 10% prize pools, 5% audit reserve.

Prize pools are skill-based, free to enter and region-gated after the lawyer signs off. Before the token exists, nothing is promised to future holders.

## 5. Token phase (later; requires lawyer, auditor and multisig)

**Supply:** 1,000,000,000 $RIFT, fixed. The mint authority is revoked at TGE. There is no inflation, and supply only falls through burns.

| Allocation | % | Unlock |
|---|---|---|
| Player and community rewards reserve | 25 | Released only under the cap below |
| Ecosystem treasury (multisig) | 20 | 48-month linear |
| Rift Forge shared universe | 10 | 36-month linear |
| Team | 15 | 12-month cliff + 36-month linear |
| Early backers (if any) | 10 | 12-month cliff + 24-month linear |
| Liquidity (token/SOL pool) | 8 | LP locked 24 months |
| Sybil-resistant airdrop (verified players of both games) | 7 | At TGE, with claim checks |
| Launch sale (only if the lawyer approves) | 5 | Per the legal structure |

**Buybacks:** in each weekly epoch *t*, the multisig buys `B_t = α·NetRev_t / P̄_t` tokens on the open market, with α = 0.25. Purchases follow a published TWAP schedule through the public token/SOL pool, and transaction links are posted. There is no market making for volume and no self-trading.

**Reward cap, the core inequality:** total token rewards paid in epoch *t* from any source, including the reserve, must satisfy

```
W_t ≤ β · B_t,   with β = 0.5  (β < 1)
burn_t = B_t − W_t ≥ (1 − β)·B_t
ΔSupply_game,t = W_t − B_t ≤ −(1 − β)·B_t ≤ 0
In USD: W_t·P_t ≤ α·β·NetRev_t
```

So token rewards can never exceed the revenue-funded buybacks. The game's net effect on circulating supply is deflationary in every epoch, apart from vesting unlocks, which are disclosed separately. The rewards contract enforces this. If `W_t` would exceed `β·B_t`, payouts are scaled down pro rata.

**Sanity check at 50k MAU:** NetRev $11,500/mo gives a $2,875/mo buyback. At P = $0.001 that is 2.875M tokens: 1.44M to rewards, 1.44M burned (17.3M/yr, ~1.7% of supply). Reward value is α·β·NetRev = **$1,437/mo across 10k DAU, about $0.14 per DAU per month**, a small loyalty bonus. Rift Dash must never be marketed as play-to-earn.

## 6. On-chain architecture

**Sign-In With Solana:** the client uses the Wallet Standard `signIn` feature, which Mobile Wallet Adapter supports on Seeker. Guest play is allowed, and linking a wallet is optional. Example message:

```
riftdash.example wants you to sign in with your Solana account:
<base58 pubkey>

Sign in to Rift Dash. No transaction, no fee.

URI: https://riftdash.example/login
Version: 1
Chain ID: devnet
Nonce: <server, single-use, 128-bit>
Issued At: 2026-12-07T10:00:00Z
Expiration Time: 2026-12-07T10:10:00Z
```

The server checks the ed25519 signature, the domain/URI, and that the nonce is unused and unexpired. It then issues a 24-hour httpOnly session cookie.

**Run verification (server replay):**
1. `POST /run/start` returns a signed ticket `{runId, seed, map, character, configVersion, exp}`. Only one ticket can be active per account.
2. The client runs a **deterministic simulation**: a fixed 60 Hz timestep, a seeded PRNG (mulberry32) and no use of `Math.random` in gameplay. It records `[(tick, action)]`.
3. `POST /run/finish {ticket, inputs, claimed}` makes the server replay the same JS sim module headlessly in Node. **Rewards come only from the replay result, never from the client's claimed values.**
4. **Rejected:** expired or reused tickets, wall-clock time below ticks/60 − 2s, more than 15 inputs/s, score/s above the physics ceiling, or any replay mismatch.

**Rate limits:** 40 runs/hour; rewards taper after 60 runs/day (50%, then 0% after 120); per-IP and per-device buckets; suspects are shadow-banned to a separate leaderboard.

**Seasonal leaderboard on MagicBlock Ephemeral Rollups:**
1. Anchor program `rift_leaderboard`: a `Season` PDA plus a `PlayerBest` PDA per wallet, delegated to an ER validator at season start.
2. After a replay passes, the server's **referee key** sends `submit_verified_run(season, player, score, runHash)` to the ER (sub-second, gasless). `runHash = sha256(seed‖inputs)` lets anyone re-verify from archived inputs.
3. State commits to Solana periodically; at season end accounts are undelegated and the top-100 snapshot is finalised for prize claims.

**Cards as cNFTs:** cards live off-chain by default. A player can **claim** an Epic, Legendary or any L5 card; it is minted with **Bubblegum v2** into an MPL-Core collection (royalties enforced there). A 16,384-leaf tree costs about 0.34 SOL, roughly 0.00002 SOL per card. Claimed cards are tracked through the DAS API and their off-chain copy is locked. Season-current cards can be **soulbound** (PermanentFreezeDelegate) until season end to discourage RMT farming.

**Stays server-side:** accounts, the coin/heart double-entry ledger, purchases, pack RNG, missions, replay/anti-cheat and analytics.

**Goes on-chain:** wallet identity, the verified leaderboard, claimed cards and, later, the token.

## 7. Testnets, devnets and programs to join now (checked 2026-12-07)

| Network / program | Status (Dec 2026) | What we do there | Rewards | Effort | Call |
|---|---|---|---|---|---|
| **Solana devnet** | Live. Alpenglow activation on testnet/devnet was reported in Sep 2026 (headline only, **unconfirmed**). The public RPC airdrop now returns HTTP 410; use faucet.solana.com or provider faucets. | Leaderboard program, Bubblegum tree, SIWS | None | Low | **Join** |
| **MagicBlock ER devnet** | Live: `devnet-as/us/eu/tee.magicblock.app`. Validator v1.0 shipped 6 Oct 2026. Mainnet fees are 0.003 SOL/session and 0.001 SOL/commit. | Delegate leaderboard PDAs, referee submits | Monthly weekend **Solana Blitz** hackathons ($1k pool in v6; future editions **unconfirmed**) | Medium | **Join** |
| **Solana Mobile dApp Store / Seeker** | Live production store with **0% platform fee** and 1,561 apps by June 2026. Requires KYC/KYB, a signed arm64 APK and 3–4 business-day review. Builder Grants are open (amounts **unconfirmed**). | Prepare the TWA APK and publisher profile (a human does KYC); submit at beta | Grants, featuring in Seeker Season | Medium | **Join (prepare now, submit at beta)** |
| **Colosseum** | Frontier (Apr–May 2026) and Crypto World's Fair (14 Sep–12 Oct 2026) are over. The 2027 schedule is **unconfirmed**. | Keep a project profile and devnet demo ready | Accelerator $250k pre-seed (Frontier terms) | Low now | **Watch** (prepare the submission) |
| **Fogo** | Mainnet launched 15 Jan 2026. It was **halted 29 Aug 2026** after 400M FOGO were stolen and restarted 2 Sep. It is SVM-compatible and offers Fogo Sessions (gasless). A current testnet RPC and builder program are **unconfirmed**. | Later: port the leaderboard program unchanged; try Sessions | None found | Low | **Watch** |
| **Sonic SVM (HyperGrid)** | A gaming SVM. The token was delisted from KuCoin 14 Aug and relisted 29 Oct 2026. No current builder program was found. | Nothing now | **Unconfirmed** | Medium | **Skip for now** |
| **Eclipse** | SVM L2 on Ethereum mainnet (since 2024). No gaming incentive was found for 2026. | Nothing | None found | Medium | **Skip** |
| **Zink (Star Atlas SVM L1)** | A "December mainnet" was announced; the year and testnet are **unconfirmed**. | Nothing | XP airdrop for its own players | n/a | **Watch** |
| **Base** | Base Batches ($100k) and the Ecosystem Fund exist. Builder Grant details were not found in the current docs. Base is later-phase by owner decision. | Nothing until the Solana MVP is live | Grants (amount **unconfirmed**) | Medium | **Skip until later** |

**Policy:** Rift Dash does not farm testnet points or airdrops with multiple wallets. One team wallet is used per network.

Sources:
- [MagicBlock RPC endpoints](https://docs.magicblock.gg/pages/ephemeral-rollups-ers/api-reference/rpc/introduction)
- [MagicBlock v1.0](https://solanacompass.com/news/magicblock-releases-validator-v10-for-ephemeral-rollups-on-solana-with-new-session-and-commit-fees)
- [Solana Blitz](https://egamers.io/solana-blitz-v7-kicks-off-monday-as-magicblock-hands-builders-five-app-ideas/)
- [Devnet faucets](https://solana.com/developers/guides/getstarted/solana-token-airdrop-and-faucets)
- [Alpenglow testing](https://www.coindesk.com/tech/2026/05/11/the-biggest-consensus-overhaul-in-solana-history-is-officially-live-for-testing)
- [Alpenglow devnet (headline)](https://www.crowdfundinsider.com/2026/09/313498-solana-sol-update-anza-turns-on-alpenglow-testnet-and-devnet-switch-to-100-150ms-finality/)
- [dApp Store submission](https://docs.solanamobile.com/dapp-store/submit-new-app)
- [dApp Store 1,561 apps / 0% fee](https://solanacompass.com/news/solana-mobile-dapp-store-surpasses-1561-apps-as-catalog-more-than-doubles-in-three-months)
- [Solana Mobile grants](https://solanamobile.com/blog/builder-grants-are-live-the-dapp-store-crosses-700-apps-and-seeker-season-2-keeps-shipping)
- [Colosseum 2026 hackathons](https://blog.colosseum.com/2026-hackathons-updraft-course-offline-signer-cli/)
- [Frontier](https://blog.colosseum.com/announcing-the-solana-frontier-hackathon/)
- [Crypto World's Fair](https://blog.colosseum.com/expanding-the-arena/)
- [Fogo mainnet](https://www.theblock.co/news/business/2026-01-15-fogo-launches-high-speed-blockchain-mainnet-7-million-binance-token-sale-385663)
- [Fogo halt](https://www.theblock.co/news/defi/2026-08-29-layer-1-blockchain-fogo-halts-mainnet-after-attacker-receives-400-million-fogo-tokens-413064)
- [Fogo restart](https://crypto.news/fogo-mainnet-back-online-after-recovery-of-237-million-stolen-tokens/)
- [Fogo docs](https://docs.fogo.io/user-guides/building-on-fogo.html)
- [Sonic SVM](https://www.kucoin.com/blog/what-is-sonic-svm-hypergrid-token-utility)
- [Eclipse](https://blockworks.co/news/eclipse-svm-ethereum-mainnet)
- [Zink](https://blockworks.co/news/svm-layer-1-star-atlas-launch)
- [Base funding](https://docs.base.org/get-started/get-funded)
- [Bubblegum v2](https://metaplex.com/docs/smart-contracts/bubblegum-v2)

## 8. Two-week devnet plan (7–20 Dec 2026, no mainnet)

| Day | Build / deploy | Done when |
|---|---|---|
| 1–2 | Extract a deterministic `sim.js` (fixed step, mulberry32, no `Math.random`). Add an input recorder and a Node replay harness. | 100 recorded runs replay bit-exact in CI |
| 3 | Backend: run tickets, `/run/finish` replay, double-entry coin/heart ledger, rate limits, and `econ_params.json` shared with `econ_sim.py` | Rewards granted only from replay |
| 4 | SIWS login (Wallet Standard + MWA), guest accounts, wallet linking | Nonce replay rejected |
| 5–7 | Anchor `rift_leaderboard`: test on a local ER validator, deploy to **devnet**, delegate PDAs to `devnet-eu.magicblock.app`, referee submit, commit, undelegate | Season dry-run with 3 test wallets |
| 8–9 | Bubblegum v2 tree (depth 14) plus an MPL-Core collection on devnet; claim-card flow; DAS reads | Claimed Epic shows in a devnet wallet, with the off-chain copy locked |
| 10 | Odds page, `/odds.json`, commit-reveal pack seeds, pity counter, analytics events (faucet/sink per user/day) | Audit script reproduces pack results |
| 11 | Android TWA (Bubblewrap), MWA sign-in on an emulator or Seeker. A human creates the publisher profile and completes KYC. | Signed release APK builds |
| 12 | Closed playtest (20–50 testers, devnet); compare live faucet/sink against the sim | Gap from the sim < 20% |
| 13 | Submit: a Solana Blitz entry if one is running; a Solana Mobile Builder Grant application (demo video, devnet program IDs); refresh the Colosseum profile | Applications sent |
| 14 | Retro and retune parameters. Prepare an auditor brief (programs, referee key model) and a lawyer brief (premium packs, prize pools, token). | Briefs handed to the humans |

**Key handling:** only devnet keypairs are generated, and the referee key is devnet-only and kept in a server secret store. No mainnet deploys, mainnet keys or real funds are involved. Mainnet program upgrade authority, the treasury and any TGE go to a human multisig after the audit.
