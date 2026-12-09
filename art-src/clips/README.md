# Launch and return clips

`build_clips.py` renders two 4-second clips (24 fps, 96 frames) from the Ark model, the platform and the meteor GLBs:

- `public/clips/launch.mp4`: the platform slides out of the Ark's hangar bay, its amber strips light up, the nozzles flare, and the camera swings round to follow it out towards the asteroids and the planet. Play it when the player taps a stage, before the field starts.
- `public/clips/return.mp4`: the platform comes home into the bay, then the Ark's engines flare and it jumps away in a streak. Play it after the "asteroids cleared" end card, to move to the next stop.

720x1280, 4 s, 24 fps. Each clip ships as H.264 (`.mp4`, crf 28, faststart, about 330-430 KB), VP9 (`.webm`, crf 38, about 250-370 KB) and a first-frame poster (`<clip>-poster.webp`).
Use `<video poster=... playsinline muted>` with the webm source first and the mp4 second.

Round 3: the Ark carries the fleet palette (orange trim on the ribs, spine, deck band and engine collars, teal glow strips), and its engines have teal discs with additive cone plumes. The plumes fade along their length and swell as the Ark jumps (the clip keys the `S` node of the `nozzle-plume` and `nozzle-core` materials).

```
Blender -b -P art-src/clips/build_clips.py -- <platform-assembled.glb> <meteor glb dir> <route backdrop webp> <out dir> [launch|return]
ffmpeg -framerate 24 -i <out>/launch/f%04d.png -vf "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,format=yuv420p" -c:v libx264 -crf 28 -preset slow -movflags +faststart public/clips/launch.mp4
ffmpeg -framerate 24 -i <out>/launch/f%04d.png -vf "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,format=yuv420p" -c:v libvpx-vp9 -crf 38 -b:v 0 -row-mt 1 public/clips/launch.webm
cwebp -q 82 -resize 720 1280 <out>/launch/f0001.png -o public/clips/launch-poster.webp
```

`CLIP_FRAMES=1,40,96` renders only those frames, for checking the framing.
The route backdrop can be any `public/art/route/route-<stop>.webp`; the shipped clips use the Earth one.
