#!/usr/bin/env python3
"""Rift Dash economy simulation: 90 days, 3 player segments (stdlib only).

Models off-chain coins, rift hearts and collectible cards with the
parameters documented in economy.md. Every number lives in the PARAMS
and SEGMENTS dicts below; change them there and rerun:

    python3 econ_sim.py            # default seed, 200 players per segment
    python3 econ_sim.py --seed 7 --players 500

The output is per-segment medians (or means where noted) across simulated players.
"""
import argparse
import random
import statistics

# ---------------------------------------------------------------- parameters
PARAMS = {
    "days": 90,
    "season_len": 42,               # 6-week seasons -> season 2 starts on day 42
    "mission_reward": 250,          # coins per completed daily mission (3 offered)
    "login_bonus": 50,              # coins per day played
    "heart_drop_p": 0.28,           # per run (~1 heart per 3.6 runs)
    "card_drop_p": 0.12,            # per run, one card from the basic table
    "boost_cost": 100,              # pre-run power-up (coins)
    "continue_bonus": 0.40,         # a continue adds +40% coins to that run
    "pack_basic_cost": 500,         # coins, 3 cards
    "pack_basic_cards": 3,
    "pack_premium_hearts": 10,      # hearts, 5 cards, >=1 Rare+
    "pack_premium_cards": 5,
    "odds_basic":   {"C": 0.72, "R": 0.22, "E": 0.055, "L": 0.005},
    "odds_premium": {"C": 0.50, "R": 0.33, "E": 0.14,  "L": 0.03},
    "legendary_pity": 40,           # premium packs without a Legendary -> next has one
    "set_size": {"C": 20, "R": 12, "E": 6, "L": 2},   # new 40-card set per season
    "dupes_per_level": [1, 1, 2, 3],                  # copies to go L1->2, 2->3, 3->4, 4->5
    "upgrade_coins": [100, 250, 600, 1500],           # x rarity multiplier
    "rarity_mult": {"C": 1, "R": 2, "E": 4, "L": 8},
    "dust_per_dupe": {"C": 5, "R": 20, "E": 80, "L": 400},  # surplus copy -> dust
    "craft_cost": {"C": 60, "R": 240, "E": 960, "L": 4800},  # dust -> 1 chosen copy
    "coin_bonus_per_card_level": 0.002,  # +0.2% run coins per card level, capped
    "coin_bonus_cap": 0.20,
    # per-season catalogue (coins unless noted)
    "outfits_coin": [1500, 2000, 2500, 3000, 3500, 4000, 4500, 5000],
    "outfits_heart": [5, 5],
    "characters": [6000, 8000, 10000, 12000],   # season 1 only (5 chars, 1 free)
    "maps": [4000, 7000, 10000],                # season 1 only (4 maps, 1 free)
}

SEGMENTS = {
    #            runs/day  coins/run   missions  play prob  boost p  continue want  pass  hearts bought/wk  coin reserve  packs/day max
    "casual":  dict(runs=3,  coin_mu=100, coin_sd=25, missions=1.0, play_p=0.55, boost_p=0.15,
                    cont_p=0.10, season_pass=False, hearts_week=0,  reserve=1500, max_packs=1,
                    premium_hearts_min=25, cosmetic_p=0.35, save_goal=True),
    "regular": dict(runs=8,  coin_mu=160, coin_sd=35, missions=2.0, play_p=0.85, boost_p=0.45,
                    cont_p=0.15, season_pass=False, hearts_week=0,  reserve=1200, max_packs=2,
                    premium_hearts_min=15, cosmetic_p=0.60, save_goal=True),
    "whale":   dict(runs=15, coin_mu=220, coin_sd=40, missions=3.0, play_p=0.95, boost_p=0.80,
                    cont_p=0.25, season_pass=True,  hearts_week=65, reserve=800, max_packs=4,
                    premium_hearts_min=10, cosmetic_p=0.90, save_goal=False),
}
PASS = {"coin_bonus": 0.20, "hearts_per_day": 25 / 42, "premium_packs_at_start": 2}
RARITIES = ["C", "R", "E", "L"]
MAX_LEVEL = 5


class Player:
    def __init__(self, seg, rng):
        self.s, self.rng = seg, rng
        self.coins = 0
        self.hearts = 0
        self.dust = 0
        self.cards = {}            # (season, rarity, idx) -> [level, spare copies]
        self.pity = 0
        self.catalog = []          # list of (kind, cost) still unowned
        self.f = {"runs": 0, "missions": 0, "login": 0}            # coin faucets (cumulative)
        self.k = {"boost": 0, "packs": 0, "upgrades": 0, "cosmetic": 0}  # coin sinks
        self.hf = {"drops": 0, "pass": 0, "bought": 0}
        self.hk = {"continue": 0, "premium": 0, "outfit": 0}
        self.first_max = {r: None for r in RARITIES}

    # ---- cards
    def coin_bonus(self):
        lv = sum(c[0] for c in self.cards.values())
        b = min(PARAMS["coin_bonus_cap"], lv * PARAMS["coin_bonus_per_card_level"])
        return b + (PASS["coin_bonus"] if self.s["season_pass"] else 0)

    def roll_card(self, season, odds):
        r = self.rng.random()
        acc = 0
        for rar in RARITIES:
            acc += odds[rar]
            if r < acc:
                break
        return (season, rar, self.rng.randrange(PARAMS["set_size"][rar]))

    def add_card(self, key):
        if key not in self.cards:
            self.cards[key] = [1, 0]
            return
        lvl, spare = self.cards[key]
        need_total = sum(PARAMS["dupes_per_level"][lvl - 1:])
        if spare < need_total:
            self.cards[key][1] += 1
        else:  # surplus copy of a card that already has every copy it needs
            self.dust += PARAMS["dust_per_dupe"][key[1]]

    def open_pack(self, season, premium):
        n = PARAMS["pack_premium_cards" if premium else "pack_basic_cards"]
        odds = PARAMS["odds_premium" if premium else "odds_basic"]
        keys = [self.roll_card(season, odds) for _ in range(n)]
        if premium:
            if all(k[1] == "C" for k in keys):          # guarantee >=1 Rare+
                keys[-1] = (season, "R", self.rng.randrange(PARAMS["set_size"]["R"]))
            if any(k[1] == "L" for k in keys):
                self.pity = 0
            else:
                self.pity += 1
                if self.pity >= PARAMS["legendary_pity"]:
                    keys[-1] = (season, "L", self.rng.randrange(PARAMS["set_size"]["L"]))
                    self.pity = 0
        for k in keys:
            self.add_card(k)

    def upgrade_and_craft(self, day):
        # craft: spend dust on the owned card (highest rarity first) closest to its next level
        while True:
            best = None
            for key, (lvl, spare) in self.cards.items():
                if lvl >= MAX_LEVEL:
                    continue
                need = PARAMS["dupes_per_level"][lvl - 1] - spare
                cost = PARAMS["craft_cost"][key[1]]
                if need > 0 and self.dust >= cost:
                    score = (RARITIES.index(key[1]), -need)
                    if best is None or score > best[0]:
                        best = (score, key, cost)
            if best is None:
                break
            self.dust -= best[2]
            self.cards[best[1]][1] += 1
        # upgrade: cheapest available level-up first while above reserve
        while True:
            opts = []
            for key, (lvl, spare) in self.cards.items():
                if lvl >= MAX_LEVEL or spare < PARAMS["dupes_per_level"][lvl - 1]:
                    continue
                cost = PARAMS["upgrade_coins"][lvl - 1] * PARAMS["rarity_mult"][key[1]]
                opts.append((cost, key))
            if not opts:
                break
            cost, key = min(opts)
            if self.coins - cost < self.s["reserve"] * 0.5:
                break
            self.coins -= cost
            self.k["upgrades"] += cost
            c = self.cards[key]
            c[1] -= PARAMS["dupes_per_level"][c[0] - 1]
            c[0] += 1
            if c[0] == MAX_LEVEL and self.first_max[key[1]] is None:
                self.first_max[key[1]] = day

    # ---- one day
    def day(self, d):
        s, rng, P = self.s, self.rng, PARAMS
        season = d // P["season_len"]
        if d % P["season_len"] == 0:                       # season start: new catalogue
            self.catalog += [("coin", c) for c in P["outfits_coin"]]
            self.catalog += [("heart", h) for h in P["outfits_heart"]]
            if season == 0:
                self.catalog += [("coin", c) for c in P["characters"] + P["maps"]]
            if s["season_pass"]:
                for _ in range(PASS["premium_packs_at_start"]):
                    self.open_pack(season, True)
        if s["season_pass"]:
            self.hearts += PASS["hearts_per_day"]
            self.hf["pass"] += PASS["hearts_per_day"]
        if s["hearts_week"] and d % 7 == 0:
            self.hearts += s["hearts_week"]
            self.hf["bought"] += s["hearts_week"]
        if rng.random() > s["play_p"]:
            return
        self.coins += P["login_bonus"]
        self.f["login"] += P["login_bonus"]
        m = int(s["missions"]) + (1 if rng.random() < s["missions"] % 1 else 0)
        self.coins += m * P["mission_reward"]
        self.f["missions"] += m * P["mission_reward"]
        for _ in range(s["runs"]):
            if rng.random() < s["boost_p"] and self.coins >= P["boost_cost"]:
                self.coins -= P["boost_cost"]
                self.k["boost"] += P["boost_cost"]
            c = max(20.0, rng.gauss(s["coin_mu"], s["coin_sd"])) * (1 + self.coin_bonus())
            if rng.random() < s["cont_p"] and self.hearts >= 1:
                self.hearts -= 1
                self.hk["continue"] += 1
                c *= 1 + P["continue_bonus"]
            self.coins += int(c)
            self.f["runs"] += int(c)
            if rng.random() < P["heart_drop_p"]:
                self.hearts += 1
                self.hf["drops"] += 1
            if rng.random() < P["card_drop_p"]:
                self.add_card(self.roll_card(season, P["odds_basic"]))
        # end of day spending
        while self.hearts >= s["premium_hearts_min"]:
            self.hearts -= P["pack_premium_hearts"]
            self.hk["premium"] += P["pack_premium_hearts"]
            self.open_pack(season, True)
        self.upgrade_and_craft(d)
        if self.catalog and rng.random() < s["cosmetic_p"]:
            self.catalog.sort(key=lambda x: x[1])
            for i, (kind, cost) in enumerate(self.catalog):
                if kind == "coin" and self.coins - cost >= s["reserve"]:
                    self.coins -= cost
                    self.k["cosmetic"] += cost
                    self.catalog.pop(i)
                    break
                if kind == "heart" and self.hearts - cost >= 3:
                    self.hearts -= cost
                    self.hk["outfit"] += cost
                    self.catalog.pop(i)
                    break
        goal = 0
        if s["save_goal"]:  # saving towards the cheapest unowned coin cosmetic
            goal = min((c for kind, c in self.catalog if kind == "coin"), default=0)
        for _ in range(s["max_packs"]):
            if self.coins - P["pack_basic_cost"] >= s["reserve"] + goal:
                self.coins -= P["pack_basic_cost"]
                self.k["packs"] += P["pack_basic_cost"]
                self.open_pack(season, False)
        self.upgrade_and_craft(d)


def snapshot(p):
    return dict(coins=p.coins, hearts=p.hearts, faucet=sum(p.f.values()), sink=sum(p.k.values()),
                f=dict(p.f), k=dict(p.k), hf=sum(p.hf.values()), hk=sum(p.hk.values()),
                cards=len(p.cards), lv=sum(c[0] for c in p.cards.values()),
                maxed=sum(1 for c in p.cards.values() if c[0] == MAX_LEVEL))


def run(seed, n_players):
    checkpoints = [7, 14, 28, 42, 56, 70, 84, 90]
    results = {}
    for si, (name, seg) in enumerate(SEGMENTS.items()):
        snaps = {c: [] for c in checkpoints}
        firsts = {r: [] for r in RARITIES}
        for i in range(n_players):
            p = Player(seg, random.Random(seed * 100003 + si * 7919 + i))
            for d in range(PARAMS["days"]):
                p.day(d)
                if d + 1 in snaps:
                    snaps[d + 1].append(snapshot(p))
            for r in RARITIES:
                firsts[r].append(p.first_max[r])
        results[name] = (snaps, firsts)
    return results


def med(xs):
    return statistics.median(xs) if xs else 0


def report(results):
    print("Rift Dash economy sim | medians per segment | coins & hearts off-chain\n")
    print(f"{'segment':8} {'day':>3} {'coinStock':>9} {'daysInc':>7} {'wkGrowth':>8} {'faucet/d':>8} {'sink/d':>7} "
          f"{'sink%':>5} {'hearts':>6} {'cards':>5} {'maxed':>5}")
    for name, (snaps, _) in results.items():
        prev_day, prev = 0, None
        for day in sorted(snaps):
            rows = snaps[day]
            stock = med([r["coins"] for r in rows])
            span = day - prev_day
            fa = (med([r["faucet"] for r in rows]) - (med([r["faucet"] for r in prev]) if prev else 0)) / span
            si = (med([r["sink"] for r in rows]) - (med([r["sink"] for r in prev]) if prev else 0)) / span
            growth = ""
            if prev:
                pst = med([r["coins"] for r in prev])
                weekly = (stock - pst) / max(pst, 1) * 7 / span * 100
                growth = f"{weekly:+.1f}%"
            print(f"{name:8} {day:>3} {stock:>9.0f} {stock / fa if fa else 0:>7.1f} {growth:>8} {fa:>8.0f} {si:>7.0f} "
                  f"{(si / fa * 100 if fa else 0):>4.0f}% {med([r['hearts'] for r in rows]):>6.1f} "
                  f"{med([r['cards'] for r in rows]):>5.0f} {med([r['maxed'] for r in rows]):>5.0f}")
            prev_day, prev = day, rows
        print()
    print("Rolling coin-stock growth, days 28->84 (target <= +10%/week):")
    for name, (snaps, _) in results.items():
        a, b = med([r["coins"] for r in snaps[28]]), med([r["coins"] for r in snaps[84]])
        print(f"  {name:8} {((b / max(a, 1)) ** (1 / 8) - 1) * 100:+.1f}%/week (stock {a:.0f} -> {b:.0f})")
    print("\n90-day totals (median coins): faucet split | sink split | hearts in/out")
    for name, (snaps, _) in results.items():
        rows = snaps[90]
        f = {k: med([r["f"][k] for r in rows]) for k in rows[0]["f"]}
        k = {kk: med([r["k"][kk] for r in rows]) for kk in rows[0]["k"]}
        ft, kt = sum(f.values()), sum(k.values())
        print(f"{name:8} F={ft:>7.0f} (" + ", ".join(f"{a} {v / ft * 100:.0f}%" for a, v in f.items()) +
              f") | S={kt:>7.0f} (" + ", ".join(f"{a} {v / max(kt, 1) * 100:.0f}%" for a, v in k.items()) +
              f") | hearts +{med([r['hf'] for r in rows]):.0f}/-{med([r['hk'] for r in rows]):.0f}")
    print("\nDays to first maxed card (L5) by rarity: median of players who got there, share reached")
    for name, (_, firsts) in results.items():
        parts = []
        for r in RARITIES:
            got = [x for x in firsts[r] if x is not None]
            share = len(got) / len(firsts[r]) * 100
            parts.append(f"{r}: {med(got) + 1 if got else '-':>4} ({share:3.0f}%)")
        print(f"{name:8} " + "  ".join(parts))


def analytic():
    P = PARAMS
    copies = 1 + sum(P["dupes_per_level"])
    coins = sum(P["upgrade_coins"])
    print(f"\nAnalytic: copies to max one card = {copies}; coins = {coins} x rarity mult")
    print(f"{'rar':3} {'basic packs':>11} {'premium packs':>13} {'upg coins':>9}")
    for r in RARITIES:
        eb = P["pack_basic_cards"] * P["odds_basic"][r] / P["set_size"][r]
        ep = P["pack_premium_cards"] * P["odds_premium"][r] / P["set_size"][r]
        print(f"{r:3} {copies / eb:>11.0f} {copies / ep:>13.0f} {coins * P['rarity_mult'][r]:>9}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--players", type=int, default=200)
    a = ap.parse_args()
    report(run(a.seed, a.players))
    analytic()
