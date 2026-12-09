# Models generated in Meshy (2026-12-09)

All were made with image-to-3d (smart topology, textured, PBR) from this repo's own Blender renders, so they keep the same designs with more surface detail. Then: `gltf-transform optimize --compress meshopt --texture-compress webp --texture-size 1024`. Each cost 15 credits.

| model | from | tris | size |
|---|---|---|---|
| `public/models/platform/platform-meshy.glb` | `art/platform/platform-hero.webp` | ~20k | 0.47 MB |
| `public/models/ark/ark-meshy.glb` | `art/ark/ark-hero.webp` | ~30k | 0.56 MB |
| `public/models/ships/{cutter,hauler,interceptor,long,miner}-meshy.glb` | `art/ships/ship-*.webp` | ~25k | 0.42-0.49 MB |
| `public/models/chests/chest-{common,rare,epic,legendary}.glb` | chest icons | ~8k | 0.12-0.14 MB |
| `public/models/meteors/meshy-chondrite.glb` | `art/meteors/m-chondrite.webp` | ~6k | test only: smooth and plain, weaker than the Blender meteors |

Portraits from the 3/4 game camera, transparent: `public/art/ships/ship-*-meshy.webp` (512 px), `public/art/chests/chest-*-meshy.webp` (256 px), `public/art/meteors/meshy-chondrite.webp`.

Meshy units are about 1 across. Ships lie with their long axis on x, nose towards -x; scale and turn them in code. The in-game paddle that grows with upgrades stays on the modular Blender platform.

Currency names: soft currency **Stargold** = `art/icons/cur-stargold.webp` (gold grains in a vial; same picture as `cur-stardust.webp`), premium **Nova** = `art/icons/cur-nova.webp`.
