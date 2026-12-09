# Toy rock set (round 3)

A stylised rock set that matches the fleet: chunky facets, bevelled edges, two-tone faces, and the warm key and cool rim light used for the ship portraits. Each kind comes in two states:

- **intact**: `public/models/meteors/toy/<id>.glb` and the sprite `public/art/meteors/toy/<id>.webp`
- **cracked** (the hit state): `public/models/meteors/toy/<id>-cracked.glb` and `public/art/meteors/toy/<id>-cracked.webp`. It is the same rock cut into 4 chunks (2 for pebbles and shards), pushed slightly apart, with glowing seams. The seams are hot orange on plain rocks and the kind's vein colour on glowing classes (ore, volatile, key, glass).

Built by `art-src/meteors/build_toyrocks.py`, Blender only:

```
Blender -b -P art-src/meteors/build_toyrocks.py -- public [kind-id ...]
npx -y @gltf-transform/cli@4 optimize <glb> <glb> --simplify false --compress meshopt
```

## How to use it in the game

- Each GLB is **one mesh**, centred, with radius about 1 (same scale as the `play/` set), 80 to 1,100 triangles, meshopt-compressed.
- Materials are real glTF PBR: body, darker body facets, accent (veins, vents, gem studs), frost, and the emissive crack.
- **COLOR_0** holds each face's own colour (the emission colour on lit faces). The current loader reads only geometry + COLOR_0 under the game's rock material with a per-instance colour. To use this set there, set the instance colour to white, or switch that loader to keep the GLB's materials.
- Swap states on a hit: show `<id>`, then on the hit that cracks it swap in `<id>-cracked` at the same transform (they share centre and scale), then break it as now.
- Ids and colours mirror `ROCKS` / `RCLS` in `index.html`; the script reads the table from `build_meteors.py`, so both sets stay in step.

## Kind mapping

| id | class | shape in the toy set | body | vein / glow |
|---|---|---|---|---|
| `m-pebble` | dust | small lump | `#b8a890` | `#ffd08a` |
| `m-chondrite` | stone | faceted lump | `#9a958c` | `#efe8dc` |
| `m-fusion` | crust | sharp faceted lump | `#5a4c42` | `#1a1512` |
| `m-debris` | debris | canister with lit end caps | `#b0b4bc` | `#e3b95c` |
| `m-iron-small` | iron | bevelled brick | `#7a8088` | `#c9cfd8` |
| `m-ice-pebble` | volatile | faceted lump | `#cfe8f4` | `#ff5d73` |
| `m-carbon` | ore | faceted lump | `#2e2a28` | `#ffc14a` |
| `m-glass` | glass | hex crystal cluster on a rock foot | `#2a3a30` | `#bfffd8` |
| `m-key-stream` | key | sharp faceted lump | `#5a6a70` | `#4fd6c8` |
| `m-dust` | dust | cluster of 3-4 lumps | `#a89880` | `#ffd08a` |
| `m-s-type` | stone | sharp faceted lump | `#a88a68` | `#f0e0c0` |
| `m-l-chondrite` | stone | faceted lump | `#c8c0b0` | `#ffffff` |
| `m-basalt` | basalt | bevelled brick | `#4e4644` | `#a09088` |
| `m-m-type` | iron | bevelled brick | `#6a6e76` | `#c9cfd8` |
| `m-platinum` | ore | bevelled brick | `#7a7a80` | `#f4f0e8` |
| `m-pallasite` | pallasite | faceted lump | `#7a6a5a` | `#b8d84a` |
| `m-mesosiderite` | stonyiron | sharp faceted lump | `#6a625a` | `#d8dce4` |
| `m-c-type` | carbon | cluster of 3-4 lumps | `#3a3634` | `#8a7a6a` |
| `m-volatile-belt` | volatile | sharp faceted lump | `#8a6a5a` | `#ff5d73` |
| `m-key-belt` | key | canister with lit end caps | `#c9a040` | `#4fd6c8` |
| `m-water-ice` | ice | hex crystal cluster on a rock foot | `#cfeaf8` | `#ffffff` |
| `m-methane` | volatile | faceted lump | `#e8a8b8` | `#ff5d73` |
| `m-nitrogen` | ice | faceted lump | `#e4e0f4` | `#ffffff` |
| `m-tholin` | tholin | sharp faceted lump | `#a85a44` | `#ffd0b8` |
| `m-dirty-snow` | comet | cluster of 3-4 lumps | `#8a8a90` | `#e8f4ff` |
| `m-ammonia` | oreice | faceted lump | `#b8d8e0` | `#7fe6da` |
| `m-ice-core` | oreice | hex crystal cluster on a rock foot | `#9fc8ec` | `#c8f0ff` |
| `m-frozen-iron` | iron | bevelled brick | `#5a6878` | `#cfe8ff` |
| `m-crystal-ice` | glass | hex crystal cluster on a rock foot | `#d8f4ff` | `#ffffff` |
| `m-key-ice` | key | canister with lit end caps | `#c8ccd4` | `#4fd6c8` |
| `m-oort` | comet | teardrop | `#8a92a0` | `#dfefff` |
| `m-dark-comet` | crust | teardrop | `#3a363e` | `#8a7aa0` |
| `m-interstellar` | shard | long flat shard | `#8a6a5a` | `#ffb88a` |
| `m-graphite` | carbon | small lump | `#4a4a52` | `#9a9aa8` |
| `m-presolar` | ore | faceted lump | `#4a4458` | `#d8c8ff` |
| `m-diamond` | pallasite | sharp faceted lump | `#3a3a40` | `#e8f8ff` |
| `m-rogue-iron` | iron | bevelled brick | `#4e4a56` | `#c9cfd8` |
| `m-cryovolcanic` | volatile | faceted lump | `#b8c8d8` | `#ff5d73` |
| `m-quasi` | glass | sharp faceted lump | `#3a3048` | `#c8b4ff` |
| `m-key-dark` | key | canister with lit end caps | `#c9a040` | `#4fd6c8` |
| `g-sgra-1` | crust | sharp faceted lump | `#3a2620` | `#ffa030` |
| `g-sgra-2` | glass | hex crystal cluster on a rock foot | `#4a3410` | `#ffe0a0` |
| `g-sgra-3` | iron | bevelled brick | `#3e4048` | `#e8ecff` |
| `g-sgra-4` | pallasite | hex crystal cluster on a rock foot | `#24242e` | `#fff6d8` |
| `g-lmc-1` | dust | cluster of 3-4 lumps | `#7a5a68` | `#ff9ab8` |
| `g-lmc-2` | ice | faceted lump | `#e07898` | `#ff5a90` |
| `g-lmc-3` | volatile | sharp faceted lump | `#2a2224` | `#ff5030` |
| `g-lmc-4` | glass | hex crystal cluster on a rock foot | `#3a2a48` | `#ffb0e0` |
| `g-and-1` | ice | long flat shard | `#4a78e0` | `#c8e4ff` |
| `g-and-2` | iron | bevelled brick | `#5a5248` | `#d8c8a0` |
| `g-and-3` | carbon | faceted lump | `#1a1828` | `#7a5aff` |
| `g-and-4` | key | canister with lit end caps | `#8a8ea0` | `#7ad0ff` |
