# Story frames and the end card

`build_story.py` (Blender) renders:

| file | what | lay it over |
|---|---|---|
| `public/art/story/ark-depart.webp` | the Ark leaving Earth with the colony cargo, 3/4 front | `route-earth` |
| `public/art/story/ark-pull.webp` | the Ark rolled hard, engines at full burn, escaping | `route-blackhole` |
| `public/art/story/ark-arrive.webp` | from behind and above, going down to the colony world | `route-colony` |
| `public/art/story/ark-decide.webp` | small side view, a calm shot to sit behind choice cards | any stop |
| `public/art/story/endcard.webp` | the platform over a gold sunburst with a blank ribbon | the "asteroids cleared" result screen |

Ark frames are 1080x2340 with a transparent background, made to sit on top of the matching route backdrop (same size). Draw the backdrop, then the Ark frame, then the story text or choice buttons.

The end card is 1080x1080, transparent. The ribbon is blank: the code writes the title on it. `endcard.json` gives the ribbon's box in pixels (`ribbon: {x, y, w, h}`).

```
Blender -b -P art-src/story/build_story.py -- <platform-assembled.glb> <out dir> [ark-depart ark-pull ark-arrive ark-decide endcard]
cwebp -q 88 <out>/ark-depart.png -o public/art/story/ark-depart.webp
```
