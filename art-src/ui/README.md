# Mobile-game UI art

`build_ui_icons.py` (Blender) renders, from the game's own models:

- `public/art/ui/ui-*.webp` (256 px, transparent): menu icons: story/flight, daily, map, workshop, duo, relics, base, settings, power-ups.
- `public/art/ui/cur-*.webp`: currency icons: credits, blueprints, stars.
- `public/art/ui/app-icon-1024.png`: App Store icon (square, opaque; iOS rounds the corners). The PWA icons in
  `public/icons/` are made from it.

    Blender -b -P art-src/ui/build_ui_icons.py -- <skiff.glb> <meteor_glb_dir> <cosmic_glb_dir> public/art/ui [ids]

`mockup/menu.html` is a layout spec for the main menu in a mobile-game style (open it from the repo, it uses the
art in `public/`); `docs/ui/menu-mockup.png` is its screenshot at 390x844:
top bar with avatar, level and currency pills; title and level path; big icon buttons on the sides with badges
and timers; one big PLAY button; a bottom tab bar (Workshop, Star map, Flight, Base, Power-ups) with locked tabs greyed.
