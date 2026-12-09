# Base screen

`build_base.py` (Blender) renders the base as a floating platform seen from one isometric camera:

- `public/art/base/base-platform.webp` (1080x1620, transparent): rock, deck and seven empty build pads.
- `public/art/base/<module>-<1..3>.webp` (512 px, transparent, same pixels per unit): hangar, storage, uplink,
  foundry, defence, missions, raids at levels 1-3.
- `public/art/base/base-layout.json`: each pad's pixel centre on the platform, and each sprite's anchor. Place a
  sprite so its anchor sits on its pad's centre; scale platform and sprites by the same factor. Draw in order of
  pad y (back to front).
- `public/art/base/icon-*.webp`: energy, fuel cell, chests (common, rare, epic).

`mockup/base.html` (screenshot `docs/ui/base-mockup.png`) is the screen as a spec: energy pill with the refill
timer, resource pills, the platform with buildings and a Build button on an empty pad, and an upgrade panel with
costs (a missing cost in red).

    Blender -b -P art-src/base/build_base.py -- public/art/base [platform|icons|<module>]
