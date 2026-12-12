# Toy rock set (round 10)

**One rock family.** Every kind is the same rough, chunky rock with big flat facets; it gets more armour with every hit it can take, so the tier reads at about 45 px:

- **1 hit**: the bare rock (radius 0.9, a little smaller).
- **2 hits**: the same rock with two crossed metal bands bolted on.
- **3 hits**: the same rock with the bands and three chunky glowing crystals.
- Special codes put their own mark on the bare rock: **iron** three bands, **volatile** small glowing vents, **ore** ore crystals, **power-up** one big glowing crystal, **beacon** a band and a beacon crystal. Dead satellites and probes (`debris` shape) stay man-made canisters.

The body stays rock: the kind's colour only tints it. The kind's own colour is the **accent**: the bands are tinted with it, and the crystals and cracks glow in it. A grey or white accent can't glow, so its crystals glow icy blue and its cracks ember orange; pale tints are pushed to a full colour.

## Crack stages

Each hit after the first shows a crack stage: the rock is split by one plane, then by two, and the chunks are pushed apart so the glowing seams (the kind's accent colour, emissive) show.

| file | what | made for |
|---|---|---|
| `<id>.glb` / `.webp` | intact | every kind |
| `<id>-cracked.glb` / `.webp` | 2 chunks, small gap | every kind (the game uses it for rocks with more than 1 hit) |
| `<id>-cracked2.glb` / `.webp` | 4 chunks, wider gap | **3-hit kinds only** (new) |

In the game: a 2-hit rock shows `<id>`, then `<id>-cracked`. A 3-hit rock shows `<id>`, then `<id>-cracked`, then `<id>-cracked2`. All states share centre and scale, so the swap is at the same transform.

## Files and build

- `public/models/meteors/toy/<id>[-cracked|-cracked2].glb`: one mesh, centred, radius about 1, meshopt-compressed, 3-56 KB.
- `public/art/meteors/toy/<id>[-cracked|-cracked2].webp`: 256 px sprites, transparent.
- Materials: body, darker body facets, accent, frost, crack (emissive), metal (bands, bolts), edge (the light bevel rim on facets), gem (emissive crystals). COLOR_0 holds each face's own colour (emission colour on lit faces). If the loader tints rocks with an instance colour, set it to white, or the bands and glows go grey.

```
Blender -b -P art-src/meteors/build_toyrocks.py -- public [kind-id ...]
npx -y @gltf-transform/cli@4 optimize <glb> <glb> --simplify false --compress meshopt --palette false
```

Sprites: Blender renders them in the same run. When Blender can't render on this machine (Metal error), run the build with `NO_SPRITES=1` and shoot the sprites from the GLBs in headless Chrome with three.js, in the same light rig: `NODE_PATH=<dir with playwright-core and three>/node_modules node art-src/meteors/shoot_toyrocks.cjs [id ...]` (page: `shoot_toyrocks.html`). The round 10 sprites were shot this way.

Ids, codes and colours come from `art-src/meteors/rocks.json`, a copy of `ROCKS` + `GROCKS` in `index.html`; refresh it when the table changes. `RCLS` still comes from `build_meteors.py`.

## Kind mapping

| id | code | shape | crack files | body | vein / accent |
|---|---|---|---|---|---|
| `m-pebble` | 1 hit | bare rock | `-cracked` | `#b8a890` | `#ffd08a` |
| `m-chondrite` | 2 hits | rock + 2 bolted bands | `-cracked` | `#9a958c` | `#efe8dc` |
| `m-fusion` | 3 hits | rock + 2 bands + 3 glowing crystals | `-cracked`, `-cracked2` | `#5a4c42` | `#1a1512` |
| `m-debris` | iron | canister / probe (man-made) | `-cracked` | `#b0b4bc` | `#e3b95c` |
| `m-iron-small` | iron | rock in 3 bands (can't break) | `-cracked` | `#7a8088` | `#c9cfd8` |
| `m-ice-pebble` | volatile | rock + 3 small glowing vents | `-cracked` | `#cfe8f4` | `#ff5d73` |
| `m-carbon` | ore | rock + 3 ore crystals | `-cracked` | `#2e2a28` | `#ffc14a` |
| `m-glass` | power-up | rock + 1 big glowing crystal | `-cracked` | `#2a3a30` | `#bfffd8` |
| `m-key-stream` | beacon | rock + 1 band + beacon crystal | `-cracked` | `#5a6a70` | `#4fd6c8` |
| `m-dust` | 1 hit | bare rock | `-cracked` | `#a89880` | `#ffd08a` |
| `m-s-type` | 2 hits | rock + 2 bolted bands | `-cracked` | `#a88a68` | `#f0e0c0` |
| `m-l-chondrite` | 2 hits | rock + 2 bolted bands | `-cracked` | `#c8c0b0` | `#ffffff` |
| `m-basalt` | 3 hits | rock + 2 bands + 3 glowing crystals | `-cracked`, `-cracked2` | `#4e4644` | `#a09088` |
| `m-m-type` | iron | rock in 3 bands (can't break) | `-cracked` | `#6a6e76` | `#c9cfd8` |
| `m-platinum` | ore | rock + 3 ore crystals | `-cracked` | `#7a7a80` | `#f4f0e8` |
| `m-pallasite` | ore | rock + 3 ore crystals | `-cracked` | `#7a6a5a` | `#b8d84a` |
| `m-mesosiderite` | 3 hits | rock + 2 bands + 3 glowing crystals | `-cracked`, `-cracked2` | `#6a625a` | `#d8dce4` |
| `m-c-type` | 1 hit | bare rock | `-cracked` | `#3a3634` | `#8a7a6a` |
| `m-volatile-belt` | volatile | rock + 3 small glowing vents | `-cracked` | `#8a6a5a` | `#ff5d73` |
| `m-key-belt` | beacon | canister / probe (man-made) | `-cracked` | `#c9a040` | `#4fd6c8` |
| `m-water-ice` | 1 hit | bare rock | `-cracked` | `#cfeaf8` | `#ffffff` |
| `m-methane` | volatile | rock + 3 small glowing vents | `-cracked` | `#e8a8b8` | `#ff5d73` |
| `m-nitrogen` | 2 hits | rock + 2 bolted bands | `-cracked` | `#e4e0f4` | `#ffffff` |
| `m-tholin` | 3 hits | rock + 2 bands + 3 glowing crystals | `-cracked`, `-cracked2` | `#a85a44` | `#ffd0b8` |
| `m-dirty-snow` | 2 hits | rock + 2 bolted bands | `-cracked` | `#8a8a90` | `#e8f4ff` |
| `m-ammonia` | ore | rock + 3 ore crystals | `-cracked` | `#b8d8e0` | `#7fe6da` |
| `m-ice-core` | ore | rock + 3 ore crystals | `-cracked` | `#9fc8ec` | `#c8f0ff` |
| `m-frozen-iron` | iron | rock in 3 bands (can't break) | `-cracked` | `#5a6878` | `#cfe8ff` |
| `m-crystal-ice` | power-up | rock + 1 big glowing crystal | `-cracked` | `#d8f4ff` | `#ffffff` |
| `m-key-ice` | beacon | canister / probe (man-made) | `-cracked` | `#c8ccd4` | `#4fd6c8` |
| `m-oort` | 2 hits | rock + 2 bolted bands | `-cracked` | `#8a92a0` | `#dfefff` |
| `m-dark-comet` | 3 hits | rock + 2 bands + 3 glowing crystals | `-cracked`, `-cracked2` | `#3a363e` | `#8a7aa0` |
| `m-interstellar` | 3 hits | rock + 2 bands + 3 glowing crystals | `-cracked`, `-cracked2` | `#8a6a5a` | `#ffb88a` |
| `m-graphite` | 1 hit | bare rock | `-cracked` | `#4a4a52` | `#9a9aa8` |
| `m-presolar` | ore | rock + 3 ore crystals | `-cracked` | `#4a4458` | `#d8c8ff` |
| `m-diamond` | ore | rock + 3 ore crystals | `-cracked` | `#3a3a40` | `#e8f8ff` |
| `m-rogue-iron` | iron | rock in 3 bands (can't break) | `-cracked` | `#4e4a56` | `#c9cfd8` |
| `m-cryovolcanic` | volatile | rock + 3 small glowing vents | `-cracked` | `#b8c8d8` | `#ff5d73` |
| `m-quasi` | power-up | rock + 1 big glowing crystal | `-cracked` | `#3a3048` | `#c8b4ff` |
| `m-key-dark` | beacon | canister / probe (man-made) | `-cracked` | `#c9a040` | `#4fd6c8` |
| `g-sgra-1` | 1 hit | bare rock | `-cracked` | `#6a5440` | `#ffb45a` |
| `g-sgra-2` | 2 hits | rock + 2 bolted bands | `-cracked` | `#5a3a2a` | `#ff8a3a` |
| `g-sgra-3` | 3 hits | rock + 2 bands + 3 glowing crystals | `-cracked`, `-cracked2` | `#7a6a5a` | `#ffd8a0` |
| `g-sgra-4` | ore | rock + 3 ore crystals | `-cracked` | `#3a2a22` | `#ffc860` |
| `g-lmc-1` | 1 hit | bare rock | `-cracked` | `#d8a8c8` | `#ffd8f0` |
| `g-lmc-2` | 2 hits | rock + 2 bolted bands | `-cracked` | `#c86aa0` | `#ffe0f4` |
| `g-lmc-3` | 3 hits | rock + 2 bands + 3 glowing crystals | `-cracked`, `-cracked2` | `#5a3048` | `#ff7ac0` |
| `g-lmc-4` | ore | rock + 3 ore crystals | `-cracked` | `#8a4a7a` | `#b8f0ff` |
| `g-and-1` | 1 hit | bare rock | `-cracked` | `#8a86a8` | `#e4e0ff` |
| `g-and-2` | 2 hits | rock + 2 bolted bands | `-cracked` | `#6a6290` | `#c8bcff` |
| `g-and-3` | 3 hits | rock + 2 bands + 3 glowing crystals | `-cracked`, `-cracked2` | `#3e3660` | `#a89cff` |
| `g-and-4` | ore | rock + 3 ore crystals | `-cracked` | `#2e2a48` | `#e8f8ff` |
