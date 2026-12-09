# The Ark

`build_ark.py` (Blender) builds the colony ark: `public/models/ark/ark.glb` and renders `public/art/ark/ark-*.webp`. `BAY` is the hangar mouth the platform launches from.

`public/models/ark/ark-meshy.glb`: the same ship regenerated in Meshy (image-to-3d from `ark-hero.webp`, smart topology, about 30k triangles, 1k webp PBR textures, meshopt), with more surface detail. About 0.96 x 0.35 x 0.29 in Meshy units, long axis along x; scale it in code. Compare: `docs/ui/meshy-ark-vs-blender.webp`.
