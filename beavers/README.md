# Bionic Beaver Blistering Bluegrass Beats

An original instrumental series rendered on the host Mac. Python synthesizes the band and wordless chirps, generates a MIDI arrangement and drives the pixel stage from the score and per-part levels. No Suno files, guest disk, ICON emulator or QNX tools are required. The title characters are drawn by code. The MIDI omits some synthesized effects.

## Rebuild

Use Python 3.11 on macOS with FFmpeg and FFprobe on PATH, including libx264 and AAC. The stage expects Impact.ttf, DIN Condensed Bold.ttf and Rockwell.ttc under /System/Library/Fonts/Supplemental. Fonts are not bundled. From this folder run the following.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
./render.sh
```

Use a fresh build folder. Running the script again replaces generated files there. Allow several GiB of RAM for synthesis. Leave Python assertions enabled.

| Arrangement | Score | Stage |
|---|---|---|
| Blistering | blister.py | audio and MIDI only |
| Lodge Riot | riot.py | lodge.py |
| Dam Overdrive | dam.py | damstage.py, then paddles.py, then river.py |

The current review copy is **build/Dam-River.mp4**. It keeps the flat swimming tails, moves stars clear of the sign, gives the kits their own space and enlarges the three nameplates. Earlier stage variants are retained for comparison. Use the final revision for review.

## Verification and scope

The last step runs verify.py from build. It decodes both revised movies, checks 3,050 frames at 640 × 360 and 25 fps, compares the AAC payloads, and writes sampled sheets and metrics under build/QA-River. Inspect the headline at 62–67 seconds, the lineup at 90 seconds, the tail silhouette and the false ending at 114 seconds. Frame differences are diagnostics. The script cannot judge shapes or readability.

ORIGINAL.sha256 identifies the original private files. The QA manifests and corresponding metrics and validation records refer to those exact files. The originals and visual inspection sheets stay in the private production folder. Historical approval does not transfer to a rebuild. Both reviews are on hold pending human acceptance.

The archived scripts use single-thread video encoding to reduce variability. Historical multithreaded H.264 output can differ after re-encoding. The original video hash is not a rebuild requirement. Compare the MIDI, FLAC and audio streams independently. The audio synthesis uses a fixed seed. Library versions, fonts and encoders can affect results.
