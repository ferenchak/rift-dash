# Bridge view and route (v4)

The game is seen from the Ark's bridge. Draw order, full-screen:
1. `public/art/route/route-<stop>.webp`: the world outside (1080x2340, cover-fit)
2. the play field (meteors, platform, core), fitted inside `window` from `public/art/bridge/bridge-1080x2340.json`
3. `public/art/bridge/bridge-1080x2340.webp`: the cockpit; its window is fully transparent
4. HUD; the steering strip sits on the `console` rectangle

Route stops, Earth to the colony (one per cluster of 10): `earth, moon, mars, belt, jupiter, saturn, neptune,
kuiper, blackhole, colony`. Preview: `docs/ui/bridge-route.png`.

    Blender -b -P art-src/bridge/build_bridge.py -- <out> [W H]
    Blender -b -P art-src/route/build_route.py -- <out> [stops]
    Blender -b -P art-src/ark/build_ark.py -- <glb out> <art out>      (the mothership, public/models/ark/ark.glb)
