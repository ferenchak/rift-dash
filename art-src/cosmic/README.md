# Cosmic objects (replace the crypto coins)

`build_cosmic.py` builds, from Blender primitives, every object in `public/data/cosmic.json`:

- **Pickups** (`public/models/cosmic/<id>.glb`, icons in `public/art/cosmic/<id>.webp`), one for each old coin:
  bit → neutron, eth → spectro, sol → flare, pup → moonlets, usd → magneto, cat → beacon, rug → slag.
  Same format as `coin-*.glb`: one mesh, one material, the colour (with AO and glow painted in) in `map`,
  so field3d.js can load them with its coin loader.
- **Gravity bodies**: blackhole, star-sun, star-red (Proxima is a red dwarf), star-blue, pulsar.
- **Resource icons** `res-<material>.webp` for the 7 materials.

    Blender -b -P art-src/cosmic/build_cosmic.py -- /tmp/cosmic/glb public/art/cosmic [ids]
    npx -y @gltf-transform/cli@4 optimize /tmp/cosmic/glb/<id>.glb public/models/cosmic/<id>.glb \
        --simplify false --texture-size 512 --texture-compress webp --compress meshopt

`cosmic.json` also has English and Ukrainian names and one real-science fact for every pickup, body,
resource and all 52 rocks (rock facts in English for now).
