# Launch and return clips

`build_clips.py` renders two 4-second clips (24 fps, 96 frames) from the Ark model, the platform and the meteor GLBs:

- `public/clips/launch.mp4`: the platform slides out of the Ark's hangar bay, its amber strips light up, the nozzles flare, and the camera swings round to follow it out towards the asteroids and the planet. Play it when the player taps a stage, before the field starts.
- `public/clips/return.mp4`: the platform comes home into the bay, then the Ark's engines flare and it jumps away in a streak. Play it after the "asteroids cleared" end card, to move to the next stop.

720x1280, H.264, crf 28, faststart. Both are about 300-420 KB.

```
Blender -b -P art-src/clips/build_clips.py -- <platform-assembled.glb> <meteor glb dir> <route backdrop webp> <out dir> [launch|return]
ffmpeg -framerate 24 -i <out>/launch/f%04d.png -vf "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280,format=yuv420p" -c:v libx264 -crf 28 -movflags +faststart public/clips/launch.mp4
```

`CLIP_FRAMES=1,40,96` renders only those frames, for checking the framing.
The route backdrop can be any `public/art/route/route-<stop>.webp`; the shipped clips use the Earth one.

## v5r2: Meshy Ark re-render

The shipped clips now come from `art-src/v5r2/build_meshy_shots.py` (Meshy Ark `public/models/ark/ark-meshy.glb` and `platform-meshy.glb`, 3/4 framing pulled back, engine trails, a bloom flash on launch, a docking light sweep on return). Decompress the meshopt GLBs first (`gltf-transform` / `node dec.mjs <in> <out>`), then:

```
CW=540 CH=960 SAMPLES=14 python build_meshy_shots.py -- <decoded glb dir> <dir with route-earth-c.webp, route-jupiter-c.webp> <out> launch return story victory
```

The frames render on a transparent film; composite them over the clean route backdrop (Earth for launch, Jupiter for return) with a bloom pass and encode:

```
ffmpeg -loop 1 -i public/art/route/route-earth-c.webp -framerate 24 -i <out>/launch/f%04d.png -filter_complex \
 "[0]scale=540:1170,crop=540:960:0:105,format=rgba,eq=brightness=-0.04[b];[b][1]overlay=shortest=1,format=gbrp,split[a][c];\
  [c]colorlevels=rimin=0.72:gimin=0.72:bimin=0.72,gblur=sigma=14[g];[a][g]blend=all_mode=screen,scale=720:1280:flags=lanczos,format=yuv420p[v]" \
 -map "[v]" -frames:v 96 -c:v libx264 -preset slow -crf 17 -movflags +faststart public/clips/launch.mp4
ffmpeg -i public/clips/launch.mp4 -c:v libvpx-vp9 -b:v 0 -crf 34 -row-mt 1 public/clips/launch.webm
```

The same run writes the story stills (`public/art/story/ark-*.webp`) and the victory ship (`victory-ship.webp`).
