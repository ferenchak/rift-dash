# Breaker platform (v4)

The paddle, modelled in detail and split into parts because its width changes in play.
`public/models/platform/platform.glb` has four nodes, all in field3d.js units (+y forward, +z up):

| node | what | placement |
|---|---|---|
| `body` | centre deck, cockpit canopy, ram bar with amber striking strip, hazard chevrons, vents, lights | at the paddle centre; spans x -11..11, y -19..0 |
| `wing-seg` | one deck segment, 4 units long | tile along each wing from x 0; mirror with scale.x = -1 for the left wing |
| `wing-tip` | end cap with fin and nav light | after the last segment |
| `pod` | slim engine nacelle, nozzle at -y | on top of the wing near its tip: (tip - 1, -3, 5.8) in wing space |

For a wing of length L: `floor(L/4)` segments, then the tip at `x = floor(L/4)*4` (scale the last segment's x
by the remainder if needed). `platform-assembled.glb` is a 3-segment preview of the whole craft.
Emissive materials: `amber` (striking strip, pulse it on hit), `nozzle` (engine), `cyan`/`red` (lights).
Renders: `public/art/platform/platform-hero.webp`, `-rear`, `-top`.

    Blender -b -P art-src/platform/build_platform.py -- <glb out> <art out>

## Meshy version (`public/models/platform/platform-meshy.glb`)

Generated in Meshy (image-to-3d, smart topology, about 20k triangles, 1k webp PBR textures, meshopt) from `public/art/platform/platform-hero.webp`, so it follows this design with more surface detail (panel lines, bolts, painted strips).
It is one solid model with no modular wing parts: use it where the platform is shown whole (hangar, menus, launch clip, end card). The in-game paddle that changes width stays on the modular Blender parts above.
Size about 0.39 x 0.95 x 0.23 (Meshy units, nose along its long axis): scale it to the paddle in code. Compare: `docs/ui/meshy-platform-vs-blender.webp` (left Blender, right Meshy).
