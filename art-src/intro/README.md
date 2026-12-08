# Launch cinematic and music

## Intro (`public/intro/`)
14 s at 24 fps, four beats: the signal from Proxima b, the engines light, the fold drive, the drop-out in
front of the first rock field. The game shows the captions from `public/intro/captions.json` (English and
Ukrainian, with times) and plays `public/music/launch.m4a` with it, so the video has no sound and no text.

    Blender -b -P art-src/intro/build_intro.py -- <skiff.glb> <meteor_glb_dir> <frames_dir> 1280 720
    Blender -b -P art-src/intro/build_intro.py -- <skiff.glb> <meteor_glb_dir> <frames_dir> 720 1280
    ffmpeg -framerate 24 -i <frames_dir>/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 25 -preset slow \
           -movflags +faststart public/intro/launch-1280x720.mp4

`<skiff.glb>`: art-v2-cast `public/models/cast/skiff.glb`. `<meteor_glb_dir>`: build_meteors.py output before
gltf-transform. `INTRO_FRAMES=40,200` renders only those frames, for a quick look.

## Music (`public/music/`)
`art-src/music/make_music.py` synthesises everything with numpy (no samples, no licences):

| file | for | length |
|---|---|---|
| voyage.m4a | Earth orbit, the Belt | 96 s loop, D lydian, 76 bpm arpeggio |
| ice.m4a | the Ice Line | 112 s loop, high and glassy |
| dark.m4a | the Long Dark, Alpha Centauri | 128 s loop, low and sparse |
| galaxy.m4a | after the gate | 96 s loop, wide and golden |
| launch.m4a | the intro | 15.5 s, beats at 0, 3.5, 7, 10.5 s |

Loops are seamless (the reverb tail is folded onto the start). AAC adds encoder padding, so for a gapless loop
decode with WebAudio and set `loopStart = 0`, `loopEnd = <length above>` on the AudioBufferSourceNode.

    python3 art-src/music/make_music.py /tmp/music          # any Python with numpy, e.g. Blender's
    ffmpeg -i /tmp/music/voyage.wav -c:a aac -b:a 80k public/music/voyage.m4a
