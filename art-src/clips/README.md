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
