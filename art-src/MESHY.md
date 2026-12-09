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

## After the art review (v5, Blender)

The review found the Meshy ships too alike (one hull, different add-ons) and lit flat. `art-src/fleet/build_fleet.py` now makes the game files in Blender:
- `models/ships/{interceptor,hauler,miner,cutter,long}.glb`: each ship has its own silhouette and colours (interceptor white/red swept dart, hauler yellow/grey box truck, miner orange with drills, cutter icy blue with glowing blades, long-range teal spine with dish and antenna). Portraits `art/ships/ship-*.webp` and `-top.webp` with a warm key and cool rim light.
- `models/chests/chest-*.glb`, `art/chests/chest-*.webp`, `art/base/icon-chest-*.webp`: gold trim, glowing star lock, tier colours (common steel blue, rare teal, epic violet, legendary gold). The Meshy chests are kept as `chest-*-meshy.glb`.
- The derelict probe `m-key-ice` (the "Old probe" key rock and the probe in the story): gold-foil bus, dish on a tripod, RTG and magnetometer booms, the stamped plate, frost, a cyan light. `models/meteors/play/m-key-ice.glb` is one mesh with the colours in COLOR_0, as the field expects. Story render: `art/story/probe.webp`.
Preview: `docs/ui/fleet-v5.webp`. The Meshy ship files (`*-meshy.glb`) stay for reference.
