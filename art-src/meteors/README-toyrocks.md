# Toy rock set (round 5)

A stylised rock set that matches the fleet: chunky facets, bevelled edges, two-tone faces, a warm key light and a rim light in each kind's own colour. Each kind comes in two states.

**The silhouette tells the player how many hits a rock takes** (the `code` in `ROCKS`):

- **1 hit**: a small smooth pebble, or a clump of 2-3 pebbles for rubble kinds. Scaled to radius 0.86, not 1, so it also reads smaller.
- **2 hits**: a chunky stone with a few big flat facets.
- **3 hits**: the same chunky stone, held in two crossed metal bands with rivets.
- **Iron** (can't break) stays a bevelled brick; **beacons** stay probes or canisters; volatile and ore rocks keep their faceted lumps.
- **Crystals** (glass, ice prisms, ore ice) are three fat hex crystals in a fan, sides alternately light and dark, instead of the old tangle of five.

Faceted shapes bevel only their real edges, and the bevel uses a light **edge** material in the kind's rim colour, so the facets have a bright rim in the game too, not only in the sprites.

- **intact**: `public/models/meteors/toy/<id>.glb` and the sprite `public/art/meteors/toy/<id>.webp`
- **cracked** (the hit state): `public/models/meteors/toy/<id>-cracked.glb` and `public/art/meteors/toy/<id>-cracked.webp`. It is the same rock cut into 4 chunks (2 for pebbles and shards), pushed slightly apart, with glowing seams. The seams are hot orange on plain rocks and the kind's vein colour on glowing classes (ore, volatile, key, glass).

Built by `art-src/meteors/build_toyrocks.py`, Blender only:

```
Blender -b -P art-src/meteors/build_toyrocks.py -- public [kind-id ...]
npx -y @gltf-transform/cli@4 optimize <glb> <glb> --simplify false --compress meshopt
```

## How to use it in the game

- Each GLB is **one mesh**, centred, with radius about 1 (same scale as the `play/` set), 100 to 1,900 faces (banded and clump kinds are the largest), 3-47 KB each, meshopt-compressed.
- **COLOR_0** holds each face's own colour (the emission colour on lit faces). The current loader reads only geometry + COLOR_0 under the game's rock material with a per-instance colour. To use this set there, set the instance colour to white, or switch that loader to keep the GLB's materials.
- Swap states on a hit: show `<id>`, then on the hit that cracks it swap in `<id>-cracked` at the same transform (they share centre and scale), then break it as now.
- Ids, codes and colours come from `art-src/meteors/rocks.json`, a copy of `ROCKS` + `GROCKS` in `index.html` (the galaxy kinds now match the game's table). Refresh it when the table changes; `RCLS` still comes from `build_meteors.py`.
- Materials: body, darker body facets, accent, frost, crack, **metal** (bands and rivets) and **edge** (the light bevel rim).

## Kind mapping

| id | code | class | shape in the toy set | body | vein / glow |
|---|---|---|---|---|---|
| `m-pebble` | 1 hit | dust | smooth pebble | `#b8a890` | `#ffd08a` |
| `m-chondrite` | 2 hits | stone | chunky stone, big facets | `#9a958c` | `#efe8dc` |
| `m-fusion` | 3 hits | crust | chunky stone, big facets in 2 crossed metal bands | `#5a4c42` | `#1a1512` |
| `m-debris` | iron | debris | canister with lit end caps | `#b0b4bc` | `#e3b95c` |
| `m-iron-small` | iron | iron | bevelled brick | `#7a8088` | `#c9cfd8` |
| `m-ice-pebble` | volatile | volatile | faceted lump | `#cfe8f4` | `#ff5d73` |
| `m-carbon` | ore | ore | faceted lump | `#2e2a28` | `#ffc14a` |
| `m-glass` | power-up | glass | 3 fat hex crystals in a fan | `#2a3a30` | `#bfffd8` |
| `m-key-stream` | beacon | key | sharp faceted lump | `#5a6a70` | `#4fd6c8` |
| `m-dust` | 1 hit | dust | clump of 3 smooth pebbles | `#a89880` | `#ffd08a` |
| `m-s-type` | 2 hits | stone | chunky stone, big facets | `#a88a68` | `#f0e0c0` |
| `m-l-chondrite` | 2 hits | stone | chunky stone, big facets | `#c8c0b0` | `#ffffff` |
| `m-basalt` | 3 hits | basalt | chunky block in 2 crossed metal bands | `#4e4644` | `#a09088` |
| `m-m-type` | iron | iron | bevelled brick | `#6a6e76` | `#c9cfd8` |
| `m-platinum` | ore | ore | bevelled brick | `#7a7a80` | `#f4f0e8` |
| `m-pallasite` | ore | pallasite | faceted lump | `#7a6a5a` | `#b8d84a` |
| `m-mesosiderite` | 3 hits | stonyiron | chunky stone, big facets in 2 crossed metal bands | `#6a625a` | `#d8dce4` |
| `m-c-type` | 1 hit | carbon | clump of 3 smooth pebbles | `#3a3634` | `#8a7a6a` |
| `m-volatile-belt` | volatile | volatile | sharp faceted lump | `#8a6a5a` | `#ff5d73` |
| `m-key-belt` | beacon | key | canister with lit end caps | `#c9a040` | `#4fd6c8` |
| `m-water-ice` | 1 hit | ice | smooth pebble | `#cfeaf8` | `#ffffff` |
| `m-methane` | volatile | volatile | faceted lump | `#e8a8b8` | `#ff5d73` |
| `m-nitrogen` | 2 hits | ice | chunky stone, big facets | `#e4e0f4` | `#ffffff` |
| `m-tholin` | 3 hits | tholin | chunky stone, big facets in 2 crossed metal bands | `#a85a44` | `#ffd0b8` |
| `m-dirty-snow` | 2 hits | comet | chunky stone, big facets | `#8a8a90` | `#e8f4ff` |
| `m-ammonia` | ore | oreice | faceted lump | `#b8d8e0` | `#7fe6da` |
| `m-ice-core` | ore | oreice | 3 fat hex crystals in a fan | `#9fc8ec` | `#c8f0ff` |
| `m-frozen-iron` | iron | iron | bevelled brick | `#5a6878` | `#cfe8ff` |
| `m-crystal-ice` | power-up | glass | 3 fat hex crystals in a fan | `#d8f4ff` | `#ffffff` |
| `m-key-ice` | beacon | key | canister with lit end caps | `#c8ccd4` | `#4fd6c8` |
| `m-oort` | 2 hits | comet | chunky teardrop | `#8a92a0` | `#dfefff` |
| `m-dark-comet` | 3 hits | crust | chunky teardrop in 2 crossed metal bands | `#3a363e` | `#8a7aa0` |
| `m-interstellar` | 3 hits | shard | long chunky shard in 2 crossed metal bands | `#8a6a5a` | `#ffb88a` |
| `m-graphite` | 1 hit | carbon | smooth pebble | `#4a4a52` | `#9a9aa8` |
| `m-presolar` | ore | ore | faceted lump | `#4a4458` | `#d8c8ff` |
| `m-diamond` | ore | pallasite | sharp faceted lump | `#3a3a40` | `#e8f8ff` |
| `m-rogue-iron` | iron | iron | bevelled brick | `#4e4a56` | `#c9cfd8` |
| `m-cryovolcanic` | volatile | volatile | faceted lump | `#b8c8d8` | `#ff5d73` |
| `m-quasi` | power-up | glass | sharp faceted lump | `#3a3048` | `#c8b4ff` |
| `m-key-dark` | beacon | key | canister with lit end caps | `#c9a040` | `#4fd6c8` |
| `g-sgra-1` | 1 hit | dust | smooth pebble | `#6a5440` | `#ffb45a` |
| `g-sgra-2` | 2 hits | crust | chunky stone, big facets | `#5a3a2a` | `#ff8a3a` |
| `g-sgra-3` | 3 hits | shard | long chunky shard in 2 crossed metal bands | `#7a6a5a` | `#ffd8a0` |
| `g-sgra-4` | ore | ore | sharp faceted lump | `#3a2a22` | `#ffc860` |
| `g-lmc-1` | 1 hit | ice | clump of 3 smooth pebbles | `#d8a8c8` | `#ffd8f0` |
| `g-lmc-2` | 2 hits | glass | 3 fat hex crystals in a fan | `#c86aa0` | `#ffe0f4` |
| `g-lmc-3` | 3 hits | basalt | chunky block in 2 crossed metal bands | `#5a3048` | `#ff7ac0` |
| `g-lmc-4` | ore | oreice | faceted lump | `#8a4a7a` | `#b8f0ff` |
| `g-and-1` | 1 hit | dust | smooth pebble | `#8a86a8` | `#e4e0ff` |
| `g-and-2` | 2 hits | stone | chunky stone, big facets | `#6a6290` | `#c8bcff` |
| `g-and-3` | 3 hits | basalt | chunky stone, big facets in 2 crossed metal bands | `#3e3660` | `#a89cff` |
| `g-and-4` | ore | pallasite | sharp faceted lump | `#2e2a48` | `#e8f8ff` |
