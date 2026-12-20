# The Pipe Says Who? · Native six-screen stage

[Open the offline mixer](../build/opera/stage/build/capture/Pipe-Wall.html) in Chrome and press Play. Click a screen to inspect one guest, then click again for the whole plant. Select Bezels to remove the borders. Solo and mute work on the ten recorded audio channels. [Six displays](../build/opera/stage/build/capture/Pipe-Wall.mp4) · [Seamless picture](../build/opera/stage/build/capture/Pipe-Continuous.mp4).

## Production source

The December 3 source kit for song 49994749-b70b-4972-8c36-e62ab2c917e1 contains both the original treatment and the corrected R02. The receipt selects r02-aligned. Set R02 to the retained 2026-12-03-scada-chiptune-r02-aligned folder containing timeline.json and release-receipt.json. Its treatment.html describes the 23 scenes. The alignment-review.md table reconciles phrase estimates with the canonical lyric draft. The timings are editorial, with the 5 Hz display adding up to about 200 ms of quantization.

The three top screens share short phrases, while the bottom three keep the plant in motion. Each row has a common pipe and river. The character assignments in scene.h interpret the treatment for six screens. In the first chorus the queue climbs through its limit while the console grins GREEN. The field tech taps the switch, the meter audits itself, and a clipboard and spare key take over for the handoff. The vocal captions clear for the monitoring tail. These are fictional controls.

## What runs where

* The ten audio workstations reuse the [MIDI and sampled vocal arrangement](../ten/README.md). Node 24 leads the QNX clock exchange. The [network setup](../wall/README.md) and guest timing are shared with the previous wall.
* The build reads 23 chapter times and reduces 7,965 instrument attacks to one byte of flags per 50 ms score tick. It stores those flags in the program. The animation follows this score locally, independent of the mixer's faders.
* Nodes 26–28 across the top and 29–31 across the bottom run the same Quantum C executable with different tile numbers. Each draws into a hidden 320 × 240 mode 5 page using a 160 × 120 grid of two-pixel squares, a bitmap font and a native assembly rectangle fill. Each guest swaps pages against its own DMA clock. There are no scene images, deltas or movie files on the guest disk.
* The recorder reads the six palette and pixel buffers at each page change and the ten emulated DACs. The host composes and encodes the recording. The separate check.c test runs the same drawing logic against a memory buffer and compares it to each capture. Its pixels never enter the movie.

## Rebuild from the ensemble folder

Prepare the ten-player banks and generated SDK headers as in the ten-player instructions. Keep an isolated development guest logged in on SOCKET. Export QNX_USER and QNX_PASS privately. Use a fresh destination image and stage directory. Keep private media and logs out of version control.

```sh
umask 077
python3 native/cues.py "$R02"
python3 native/build.py "$SOCKET"
python3 native/install.py "$BASE" build/opera/play.img
cc -std=gnu89 -Wno-return-type -Wno-deprecated-non-prototype -Ibuild/opera -I../icon/wrbg-pipe-release/qnx native/check.c -o build/opera/compare
cargo build --release --offline --locked --bin wall
mkdir build/opera/stage
(cd build/opera/stage && ../../../target/release/wall "$ROM" ../play.img)
uv run --offline --with numpy --with scipy --with pillow python wall/export.py --native
uv run --offline --with numpy python wall/verify.py --native
python3 wall/test_wall.py --native
```

The final browser check requires Playwright and Chrome. The two exports use 20 Hz timestamps with held frames during count-in and tail. The earlier film-bank build remains separate in build/wall.

## Emulator take

In the [recorded run](../build/opera/stage/build/capture/receipt.txt) all sixteen workstations completed the performance. All 4,956 guest pages matched the drawing check. The six video tasks reported no late updates. The [clock measurements](../build/opera/stage/build/capture/video-check.json) show a 388 µs start spread and 523 µs maximum observed page spread. During the song, the recorder samples at roughly half-millisecond intervals, so this includes polling uncertainty. The audio tasks recorded polling delays but no buffer underruns. These are emulator results on a shared simulated clock.

Use the mixer's R02 Scenes menu for the archived direction at each cut. The [contact sheet](../build/opera/stage/build/capture/chapters.png) shows the 23 chapters in order, followed by the title question. Recreate it with `uv run --offline --with numpy --with pillow python native/review.py`.
