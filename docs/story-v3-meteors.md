# Rift Breaker: story v3 draft, "Through the belts" (Earth → Alpha Centauri)

Draft from Ярослав's idea (8 Dec 2026): the player flies a ship out of Earth and breaks a
way through one layer of space rocks after another, on a real route, until the nearest
star system. Rules, level layouts and code stay as they are: every rock below maps onto a
brick type the game already has (see `layouts` in `public/index.html`).

## 1. The pitch

You are Spark, the pilot AI of the breaker skiff *Long Shot*. Earth has picked up a signal
from Proxima Centauri b, the nearest known planet outside the Solar System, 4.24 light
years away. The way out is not empty: every belt of rock between Earth and the stars has to
be cut through. Break rocks, mine what is valuable, keep the core alive, reach the signal.

*Realism note:* real belts are very sparse (in the main belt the average gap between
asteroids is around a million km). In the game the skiff's drive "folds" the empty
distance and drops out only where the rock is dense, so every level is one dense cluster.
That keeps the route true while the fields stay playable.

*Naming note:* the nearest galaxy (Andromeda, 2.5 million light years; or the Canis Major
dwarf, about 25,000) is far beyond any ship. The nearest *star system* is Alpha Centauri,
so the goal is a planet there: Proxima b.

## 2. The route: four layers, ten levels each, a boss every tenth

| World | Levels | Real place | Look of the background | Boss (a single giant body) |
|---|---|---|---|---|
| 1. **The Stream** | L1–10 | Earth orbit and the Perseid meteoroid stream (dust and pebbles left by comet Swift–Tuttle), plus old orbital debris | Blue Earth limb below, the Moon, streaks of burning meteors, a scatter of dead satellites | **Swift–Tuttle fragment**: a dark comet chunk venting gas jets that push the core around |
| 2. **The Belt** | L11–20 | Main asteroid belt, 2.2–3.2 AU, between Mars and Jupiter | Red Mars behind, a far yellow Sun, dusty brown rock fields, Ceres on the horizon | **Psyche-class metal world**: a nickel-iron asteroid that reflects shots and sheds iron plates |
| 3. **The Ice Line** | L21–30 | Kuiper belt, 30–50 AU, past Neptune | Neptune's blue disc, the Sun a bright star, pale icy bodies, a thin blue haze | **Arrokoth-type contact binary**: two frozen lobes spinning together; break the neck to split it |
| 4. **The Long Dark** | L31–40 | Oort cloud (2,000–100,000 AU), then interstellar space | Almost black, the Milky Way band, the Sun just one star, Alpha Centauri A and B growing ahead | **Rogue nucleus**: a huge interstellar comet that comes awake and fires ice shards |
| Finale | after L40 | Alpha Centauri system | Two golden suns (A and B), red Proxima, the planet Proxima b | Arrival scene, Depth mode opens |

Real facts that can go into short level texts: the Perseids peak every August; the main belt
holds over a million rocks larger than 1 km but its total mass is under 3% of the Moon's;
Arrokoth was visited by New Horizons in 2019; the Oort cloud has never been seen directly,
only inferred from long-period comets; Proxima b orbits its star in 11.2 days.

## 3. Forty rocks (ten per world)

Each rock reuses an existing brick code, so the game logic stays the same:
`1/2/3` = breakable, 1–3 hits; `x` = unbreakable; `v` = resource (pays out tokens);
`p` = power-up; `c` = volatile (explodes, hits neighbours); `k` = key (unlocks `x` locks).
The "real basis" column is the real class of meteorite or asteroid the look is based on.

| # | id | Name | Real basis | Code | Drop / behaviour |
|---|---|---|---|---|---|
| **World 1, the Stream** |||||||
| 1 | `m-pebble` | Stream pebble | Perseid meteoroid (cometary dust ball) | 1 | Breaks in one hit, small spark |
| 2 | `m-chondrite` | Grey chondrite | Ordinary chondrite (H type) | 2 | Two hits, round chondrules show in the crack |
| 3 | `m-fusion` | Scorched stone | Chondrite with a black fusion crust | 3 | Three hits, black crust peels off first |
| 4 | `m-debris` | Dead satellite | Orbital debris (not a meteorite) | x | Unbreakable, blocks a lane |
| 5 | `m-iron-small` | Iron pebble | Iron meteorite (IIIAB) | x | Unbreakable, rings when hit |
| 6 | `m-ice-pebble` | Frost pebble | Comet ice fragment | c | Bursts into vapour, hits its neighbours |
| 7 | `m-carbon` | Coal-black stone | Carbonaceous chondrite (CM) | v | Pays out carbon/organics |
| 8 | `m-glass` | Tektite | Impact glass | p | Power-up inside |
| 9 | `m-key-stream` | Beacon rock | Rock with a lost probe beacon on it | k | Opens iron locks |
| 10 | `m-dust` | Dust clump | Rubble pile (like Bennu) | 1 | Breaks into dust, slows the core for a moment |
| **World 2, the Belt** |||||||
| 11 | `m-s-type` | Stony fragment | S-type asteroid (silicate) | 2 | Two hits |
| 12 | `m-l-chondrite` | Pale chondrite | L chondrite | 2 | Two hits |
| 13 | `m-basalt` | Vesta basalt | HED achondrite from Vesta | 3 | Three hits, dark basalt layers |
| 14 | `m-m-type` | Metal slab | M-type asteroid (nickel-iron) | x | Unbreakable |
| 15 | `m-platinum` | Platinum vein | Metal-rich M-type with PGM | v | Rich payout (platinum-group metals) |
| 16 | `m-pallasite` | Pallasite | Stony-iron with olivine crystals | v | Green-gold gems, big payout |
| 17 | `m-mesosiderite` | Mesosiderite | Stony-iron breccia | 3 | Three hits, metal flakes fly |
| 18 | `m-c-type` | Dark C-type | Carbonaceous C-type asteroid | 1 | Breaks easily, soft and dark |
| 19 | `m-volatile-belt` | Hissing rock | Rock with trapped volatiles | c | Explodes |
| 20 | `m-key-belt` | Survey marker | Old mining claim marker | k | Opens iron locks |
| **World 3, the Ice Line** |||||||
| 21 | `m-water-ice` | Water-ice block | Kuiper belt water ice | 1 | Shatters into crystals |
| 22 | `m-methane` | Pink methane ice | Methane ice reddened by radiation (tholins) | c | Flashes and bursts |
| 23 | `m-nitrogen` | Nitrogen frost | Frozen nitrogen (like on Pluto) | 2 | Two hits, sublimes |
| 24 | `m-tholin` | Red tholin crust | Tholin-coated ice body | 3 | Three hits |
| 25 | `m-dirty-snow` | Dirty snowball | Cometary nucleus chunk | 2 | Two hits, dust tail |
| 26 | `m-ammonia` | Ammonia ice | Ammonia-water ice | v | Pays out fuel (water/ammonia) |
| 27 | `m-ice-core` | Deep ice core | Ancient pristine ice | v | Rare payout |
| 28 | `m-frozen-iron` | Frozen iron | Iron body crusted in ice | x | Unbreakable |
| 29 | `m-crystal-ice` | Clear ice prism | Crystalline ice | p | Power-up |
| 30 | `m-key-ice` | Old probe | A lost deep-space probe | k | Opens iron locks |
| **World 4, the Long Dark** |||||||
| 31 | `m-oort` | Oort comet | Long-period comet nucleus | 2 | Two hits |
| 32 | `m-dark-comet` | Dormant comet | Extinct comet, black crust | 3 | Three hits |
| 33 | `m-interstellar` | Interstellar shard | Interstellar object (like ʻOumuamua, elongated) | 3 | Three hits, spins |
| 34 | `m-graphite` | Graphite nodule | Carbon-rich primitive body | 1 | Breaks easily |
| 35 | `m-presolar` | Stardust grain | Presolar grains (older than the Sun) | v | Rarest payout |
| 36 | `m-diamond` | Nanodiamond rock | Meteorite with nanodiamonds | v | Rich payout |
| 37 | `m-rogue-iron` | Rogue iron | Iron from another star | x | Unbreakable |
| 38 | `m-cryovolcanic` | Geyser ice | Ice with pressurised gas | c | Explodes |
| 39 | `m-quasi` | Glowing fragment | Radiation-charged rock | p | Power-up |
| 40 | `m-key-dark` | Pioneer plaque | Old interstellar probe | k | Opens iron locks |

## 4. Making the art

- **Rocks:** generate about 12 base shapes in Meshy (round chondrite, jagged stony
  fragment, rubble pile, metal slab, elongated shard, comet nucleus, ice block, crystal
  prism, debris, probe, pallasite, contact-binary chunk) and make the 40 variants in Blender
  with materials, scale, crust, ice and gem inlays (`art-src/cast/fix_materials.py` already
  bakes colour and glow into the GLB). About 12 × 30 = 360 credits, against about
  40 × 30 = 1,200 to generate every rock separately.
- **Backgrounds:** one wide backdrop per world plus the finale (5 images), each with a
  parallax layer of far rocks. They can be rendered in Blender for free (planets, star
  fields, nebula haze, from Poly Haven HDRIs and textures) or made with an image generator.
- **Bosses:** the five boss models already in `public/models/cast/` can be re-dressed in
  Blender as the four giant bodies above, or four new ones can be generated (about
  120 credits).

## 5. What changes in the game

Only data and art: world names, level texts, colours and the picture for each brick type.
Collision, levels, upgrades and menus stay as they are.

## 6. The main screen is the flight (Ярослав, 8 Dec)

There is no separate "menu world": the main screen always shows the skiff flying, and the
view behind it changes with the stage the player has reached (Earth limb → the Belt with Mars
→ Neptune and the ice → the dark with Alpha Centauri ahead). The level map, the upgrades and
the base open as panels over that moving scene. When a world is cleared, the background
"arrives" at the next one with a short fly-through.

## 7. Rewards and upgrades (run power)

Rocks drop resources, and resources buy upgrades. This extends the four refit slots the game
already has (`rb.part`: hull, thrusters, cradle, shield, three tiers each):

| Upgrade | Effect | Slot today |
|---|---|---|
| Hull | Wider skiff, more hit points | hull |
| Thrusters | Faster skiff, better control | thr |
| Cradle | Core speed and power (faster, harder-hitting core) | cra |
| Shield | Shield line under the skiff, recharges | shd |
| Spare cores | Extra lives at the start of a level | new |
| Drill | Cuts through iron (`x`) once per level | new |

## 8. The base: your home between flights

The base is a station that grows as you go. Everything here is in-game resources only.

- **Hangar:** choose a ship (skiff variants: fast, heavy, wide), fit refits, paint.
- **Depot:** the resources brought back from runs (stone, metal, ice, rare: platinum,
  olivine, diamond, stardust). Resources left in the depot for a while earn a small bonus
  (a "deposit"), so there is a reason to save instead of spending at once.
- **Send to Earth:** ship a cargo of resources home; Earth answers with credits and new
  blueprints. This is the main way to unlock the next station module.
- **Station modules (built with credits):**
  - *Foundry:* makes **alloys** from metal plus rare finds (e.g. nickel-iron + olivine →
    olivine steel). Alloys are needed for higher refit tiers and for armour that survives
    the harder rocks of later worlds.
  - *Mission board:* side missions (escort a probe, mine a pallasite field, recover a lost
    beacon) with fixed rewards.
  - *Raid dock:* harder runs into one dense field on a timer, a big payout or nothing.
  - *Defence ring:* every so often a **meteor shower** hits the base. Alloy armour on the
    station decides how much damage it takes; the player can also fly a short defence
    level to break the incoming rocks.
- **Story beats** live here too: the crew from story v2 (Quill, Bo, Rook, Nyx, Gully) can be
  the base's cartographer, engineer, security chief, scout and trader.

### Built in phase 2 (branch base-v3)

The base opens after the Belt (level 20). Code: `public/base.js`; every number is in its `ECON` table.

- **Salvage:** each plain rock leaves 1 common material 40% of the time (stone, metal or ice by rock class); ore rocks give
  rare finds (Belt: platinum, olivine; Ice Line: stardust from the deep ice core; Long Dark: diamond, stardust); bosses give
  4 to 10 units. A level yields about 10 to 20 units. The hauler adds 25% to common salvage.
- **Storage:** room for 150 / 400 / 1,000 of each common material (40 / 100 / 200 rare). Stone, metal and ice grow
  1 / 1.5 / 2% per real hour ("hydroponics and refinery"), counted up to 24 hours away.
- **Earth uplink:** crate 30 units, 10 min, 1 blueprint; hold 80 units, 30 min, 2 blueprints, +10% credits; freighter
  200 units, 60 min, 4 blueprints, +25%. Credits: stone 1, metal 2, ice 2 per unit. Uplink level 3 flies 25% faster.
- **Modules:** credits and blueprints build and upgrade modules (foundry 80 credits; level 3 of a module 140 to 260
  credits and 2 to 4 blueprints). First visit: 60 credits and a starter crate.
- **Foundry:** six alloys (basalt composite, olivine steel, cryo steel, platinum mesh, diamond plate, stardust glass);
  tier 3 refits need one each, as do the later ships, cores and the defence armour.
- **Meteor shower:** one warning a day, landing 4 hours later. It takes 15% of stone, metal and ice, less 1/6 of that per
  armour point (6 points stop it). Flying the defence level and clearing it stops the loss and pays 25 credits.
- Mission board and raid dock: built in phase 3, below.

### Built in phase 3 (branch phase3-v3)

Numbers are in `ECON` in `public/base.js` (`missions`, `fuel`, `raid`, `gate`, module costs).

- **Mission board** (level 1 comes with the base; level 2: 90 credits, 1 blueprint; level 3: 200 credits, 3 blueprints).
  3 daily missions seeded from the local date (4 at level 2), 1 weekly seeded from the Monday of the week, each asked by a
  crew member with a short line. Kinds: break N stone/metal/ice rocks, catch N ore, clear a level in stage N with a ship
  or core you own, clear without losing a core, send a cargo, make alloys (only once the foundry stands). Daily pay:
  25 to 40 credits, or 18 to 30 of one common material, or 1 blueprint and 10 credits; 8% add 1 rare. Weekly: 90 credits,
  2 blueprints, 40 of one common material and 1 rare. Level 3 adds two swaps a day. Missions that are not claimed by the
  next day are gone, so the board pays at most 4 dailies and 1 weekly.
- **Raid dock** (120 credits and 2 blueprints, then 180/3 and 280/5). Three raids a week from a pool of eight names, each
  three seeded levels on one clock, cores carried through, two modifiers (dense iron, low light, fast cores, drifting
  rows, thick crust, dry field, two cores); tier 2 (dock level 2) has harder rocks, tier 3 (level 3) adds a third
  modifier. An attempt burns a fuel cell (12 ice at the foundry; tank 3/4/6 by dock level; the dock comes with one).
  Par is 4:00; loot (tier 1: 40 credits, 15 metal, 15 stone; tier 2: 60 credits, 25 metal, 15 ice, 1 blueprint;
  tier 3: 90 credits, 30 metal, 20 stone, 2 blueprints) times 0.6 to 1.5 for time, minus 15% per lost core (floor 50%).
  Full loot for the first 2 clears of each raid a week, then 30% without blueprints or rares. Best 3 times per raid
  this week are kept as a personal board. A failed or abandoned raid pays nothing but the salvage already caught.
- **No loops:** nothing in the base turns back into its own input. Fuel is one-way (ice to fuel), the raid that pays
  the most ice (tier 2, 15) needs real play and drops to 5 ice after two clears a week, and mission rewards are capped
  per day and week.
- **Relay gate** (section 12): after level 50 the long-range ship is built in the hangar (6 blueprints, 150 credits,
  40 metal). Flying it to the ring plays the gate scene and opens three chapters of ten seeded levels with a boss:
  *Milky Way core* (`sgra`, a gravity well turns the core towards the black hole when it flies close; boss: the horizon
  knot, which drags the well along), *Large Magellanic Cloud* (`lmc`, pink nebula gas slows the core to 60%; boss: the
  Tarantula heart, which moves the gas), *Andromeda* (`andromeda`, a broken plain rock comes back once in its mirror
  column; boss: the twin warden, which jumps to its own mirror). Rocks: `g-sgra-1..4`, `g-lmc-1..4`, `g-and-1..4`
  (1, 2, 3 hits and an ore rock each; the other codes come from the Long Dark set). Models and icons are used as soon as
  `models/meteors/play/<id>.glb` and `art/meteors/<id>.webp` exist; skies use `art/bg/<gate|sgra|lmc|andromeda>-<layer>.webp`.

## 9. Projectiles (core types)

The core is the "ball". Different cores are bought in the hangar, built in the foundry or
dropped by rare rocks; one is chosen before a flight (the power-ups already in the game,
like fire and laser, become short boosts on top of it).

| Core | Effect | Strong against |
|---|---|---|
| Plasma core (start) | Balanced | Stone |
| Iron slug | Heavy, slow, 2 damage per hit | Metal, armoured rocks |
| Thermal core | Melts and passes through one ice rock | Ice |
| Shatter core | Splits into 3 small cores on the first hit | Dense rubble fields |
| Magnetic core | Pulls metal drops to the skiff | Resource fields |
| Gravity core | Bends towards the nearest rock, hard to lose | Sparse fields |
| Void core (late) | Ignores the "quiet" fields of the dark | Interstellar shards |

## 10. Ships

| Ship | Style | Strength | Weakness |
|---|---|---|---|
| Breaker skiff (start) | Balanced | All-round | None |
| Hauler | Wide, slow | Easy catches, bigger cargo hold | Slow to cross |
| Interceptor | Narrow, fast | Speed, double-tap dash | Hard catches |
| Miner | Medium, with a drill | Breaks iron once per level, more resources | Weaker shield |
| Ice cutter | Heated hull | Ice rocks break faster | Metal hurts more |
| Long-range | Light, big fuel tanks | Unlocks the deep routes and galaxy jumps | Low hull |

## 11. Each rock group has its own powers

| Group | Rocks | Power on the field | Counter |
|---|---|---|---|
| Stream (stone, comet dust) | 1–10 | Fast drift: rocks slide sideways | Thrusters, gravity core |
| Belt (metal, stony-iron) | 11–20 | Armour: many hits, iron walls, bounces sharper | Iron slug, miner, drill |
| Ice line (ices) | 21–30 | Slip: the core speeds up after hitting ice; methane ice bursts | Thermal core, ice cutter |
| Long dark (primitive, interstellar) | 31–40 | Dark: rocks fade out of sight, shards spin | Void core, magnetic core |
| Galaxy fields (later, below) | new | Each galaxy adds one rule (gravity wells, radiation, twin stars) | New cores and ships |

## 12. A journey through galaxies

The first campaign stays true to real space: Earth to Alpha Centauri. At Proxima b the crew
finds an alien relay gate; the long-range ship can jump through it. From there the game
shows a journey through galaxies, one chapter each, with its own backgrounds and rock
groups:

1. **The Milky Way core**: dense old stars, the supermassive black hole Sagittarius A*;
   rocks pulled by gravity wells.
2. **The Large Magellanic Cloud**: a nearby dwarf galaxy, glowing nebulae (Tarantula
   Nebula); radiation storms.
3. **Andromeda (M31)**: the nearest big spiral galaxy, 2.5 million light years; twin-star
   fields and the biggest bosses.

The real facts stay right (names, distances), while the jump gate is the one piece of
fiction that makes the distance possible.

## 13. Order of work (proposal)

1. Main screen as flight scene with stage backgrounds (Blender backdrops, free).
2. 40 rocks: art and brick mapping (needs the credit decision in section 4).
3. Base screen: hangar + depot + send to Earth (the core loop), then foundry and alloys.
4. Missions, raids and base meteor showers.
5. 3D skiff and core layer (Three.js) on top of all of this.
