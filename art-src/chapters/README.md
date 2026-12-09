# Chapter dioramas (campaign screen)

One floating island per world, Archero-style: `public/art/chapters/chapter-<world>.webp`, 768 px, transparent.
Ids follow `WORLDS[].st`: stream, belt, ice, dark, centauri, gate, sgra, lmc, andromeda.

Rebuild (Blender 5.3, headless):

    Blender -b -P art-src/chapters/build_chapters.py -- <meteor glb dir> <cosmic glb dir> public/art/chapters [ids]

The meteor dir needs the `m-*` and `g-*` rock GLBs (unoptimised ones load fastest), the cosmic dir the
`public/models/cosmic` GLBs. Layout spec: `art-src/ui/mockup/campaign.html` → `docs/ui/campaign-mockup.png`.
Locked chapters: CSS `filter: grayscale(.7) brightness(.6)`.
