# Street chunks: sources and credits

All textures and models below are CC0 from Poly Haven (https://polyhaven.com/license), fetched with `fetch_polyhaven.py`.
Build one world: `WORLD=<name> blender -b --python build_world.py` (expects `rift-dash/`, `polyhaven/`, `polyhaven_models/` next to it).

| World | Platforms | Ballast | Rails | Sleepers | Parapets | Extra |
|---|---|---|---|---|---|---|
| emberlight | cobblestone_floor_03 | gravel_stones | rusty_metal_02 | weathered_planks | medieval_blocks_02 | velour_velvet (banners) |
| shardfall | granite_tile_02 | rocky_gravel | metal_plate_02 | brushed_concrete | castle_brick_02_white | marble_01 (canopy ribs), velour_velvet |
| undergear | red_brick_floor | gravel_floor_03 | rusty_metal_05 | rusty_metal_sheet | medieval_red_brick | dark_brick_wall (walls, vault), green_metal_rust (pipes) |
| hollow | slate_floor_02 | dark_rock | rusty_metal_03 | dark_wooden_planks | castle_wall_slates | castle_brick_07 (ruins), dark_rock (floating rocks) |

Models: wooden_crate_01, wooden_crate_02, barrel_03, wine_barrel_01, painted_wooden_bench, wooden_lantern_01, hanging_industrial_lamp, industrial_storage_cart.
Buildings, lamps, crystals and forge machines are the game's own Meshy props.

## Loading in three.js
GLBs use Draco geometry compression and WebP textures: the GLTFLoader needs `setDRACOLoader` (decoder path e.g. `https://cdn.jsdelivr.net/npm/three@0.187.0/examples/jsm/libs/draco/gltf/`).
Scene extras: `lightmap` (sidecar WebP, sRGB, `flipY=false`, `channel=1`), `lightmapIntensity` (use `* Math.PI` as `lightMapIntensity`), `fogColor`, `fogNear`, `fogFar`, `length` (32 m, chunks tile end to end along -Z).
